"""Per-snapshot result cache, and a warmer that fills the slow pages' results in the background (2026-12-17).

The published data can't change under a snapshot id, so a result keyed on (snapshot id, function, arguments) stays good
until the next publish. `cached` computes each key once even when several requests ask for it at the same time: the
others wait for the first instead of starting the same work again (MR bands took 20+ s per call before 2026-12-17).
Results of an older snapshot are dropped when a newer one's result is stored; past MAX entries the least recently used
goes. Cached results are shared: callers must not change them.

`register(name, fn)` adds a common variant (e.g. the MR bands page's default) to the warm list; `start_warmer()` (run
from the app's lifespan, once per worker) calls them in a daemon thread at startup and then every SHOTOKAN_WARM_INTERVAL
seconds (default 10; 0 turns the warmer off). A variant still cached is a lookup; after a publish (db.meta()'s snapshot id
changes) or an eviction it is computed again, so the first visitor after a publish doesn't wait.

T-237: the variants of one warm run share their big reads (`shared`), and the workers warm one after the other (`_turn`), so
one CPU stays free for visitors while the other prepares the pages."""
import contextlib, functools, logging, os, tempfile, threading, time
from collections import OrderedDict
from . import db

log = logging.getLogger("shotokan.cache")
MAX = 256
_CACHE = OrderedDict()   # (snapshot id, module, function, args, kwargs) -> result
_LOCK = threading.Lock()
_KEY_LOCKS = {}          # key -> lock held while that key is computed
_WARM = []               # [(order, name, fn)], warmed lowest order first
_RUN = threading.local()  # .reads: the big reads of the warm run on this thread, dropped when it ends
state = {"warmed": None, "times": {}, "runs": 0}   # snapshot id last warmed, seconds per variant, warm runs so far


def _snap():
    return db.meta().get("id")


def cached(fn):
    """Remember fn's results per snapshot. Arguments must be hashable; calls with the same arguments spelled differently
    (positional vs keyword) are separate keys."""
    @functools.wraps(fn)
    def wrap(*a, **k):
        snap = _snap()
        key = (snap, fn.__module__, fn.__qualname__, a, tuple(sorted(k.items())))
        with _LOCK:
            if key in _CACHE:
                _CACHE.move_to_end(key)
                return _CACHE[key]
            kl = _KEY_LOCKS.setdefault(key, threading.Lock())
        with kl:
            with _LOCK:
                if key in _CACHE:   # computed by another thread while this one waited
                    _CACHE.move_to_end(key)
                    return _CACHE[key]
            try:
                val = fn(*a, **k)
            except BaseException:
                with _LOCK:
                    _KEY_LOCKS.pop(key, None)
                raise
            if _snap() != snap:   # a publish landed while computing: hand the result back, don't keep it
                with _LOCK:
                    _KEY_LOCKS.pop(key, None)
                return val
            with _LOCK:
                for old in [x for x in _CACHE if x[0] != snap]:
                    del _CACHE[old]
                _CACHE[key] = val
                while len(_CACHE) > MAX:
                    _CACHE.popitem(last=False)
                _KEY_LOCKS.pop(key, None)
        return val
    return wrap


def cached_names(snap=None):
    """'module.function' of every result held for a snapshot (default: the current one)."""
    snap = _snap() if snap is None else snap
    with _LOCK:
        return [f"{k[1]}.{k[2]}{k[3]}" for k in _CACHE if k[0] == snap]


def register(name, fn, order=50):
    """Add a variant to the warm list: fn() is called (and so cached) after startup and after each publish. Lower order
    goes first (the most visited pages' defaults)."""
    _WARM.append((order, name, fn))
    _WARM.sort(key=lambda x: x[0])


def shared(key, read):
    """read()'s result, kept for the rest of the warm run on this thread; outside a warm run, just read(). For rows several
    variants need and that are too big to keep: they are dropped when the run ends."""
    reads = getattr(_RUN, "reads", None)
    if reads is None:
        return read()
    key = (_snap(), key)
    if key not in reads:
        reads[key] = read()
    return reads[key]


@contextlib.contextmanager
def _turn():
    """Hold the warm lock shared by this server's workers (a file lock, freed when a worker dies). Without file locks
    (Windows, local runs) there is nothing to wait for."""
    try:
        import fcntl
    except ImportError:
        yield
        return
    with open(os.path.join(tempfile.gettempdir(), "shotokan-warm.lock"), "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


def warm():
    """Compute every registered variant for the current snapshot; returns {name: seconds} (cache hits take ~0)."""
    _RUN.reads = {}
    try:
        return _warm()
    finally:
        _RUN.reads = None


def _warm():
    times = {}
    for _o, name, fn in list(_WARM):
        t = time.perf_counter()
        try:
            fn()
        except db.SnapshotError:
            raise
        except Exception:
            log.exception("warm %s failed", name)
            continue
        times[name] = round(time.perf_counter() - t, 2)
    return times


def _loop(interval, stop):
    while not stop.is_set():
        try:
            # every tick: a variant still in the cache is a lookup (~0 s); one that is missing (a new snapshot, or pushed out
            # of the cache) is computed again
            with _turn():
                snap = _snap()
                t = time.perf_counter()
                times = warm()
            if snap != state["warmed"] or any(v >= 0.01 for v in times.values()):
                state.update(warmed=snap, times=times, runs=state["runs"] + 1)
                log.info("warmed snapshot %s in %.1f s: %s", snap, time.perf_counter() - t, times)
        except db.SnapshotError:
            pass   # no snapshot yet: try again next tick
        except Exception:
            log.exception("warmer")
        stop.wait(interval)


def start_warmer(interval=None):
    """Start the warm thread; returns the Event that stops it, or None when the warmer is off."""
    if interval is None:
        interval = float(os.environ.get("SHOTOKAN_WARM_INTERVAL", "10") or 0)
    if interval <= 0:
        return None
    stop = threading.Event()
    threading.Thread(target=_loop, args=(interval, stop), name="shotokan-warm", daemon=True).start()
    return stop
