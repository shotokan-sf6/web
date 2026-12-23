"""Stats by MR and What winners do (2026-12-17): the API took 17-27 s per call on the live snapshot and the pages timed out.
mr_bands() and traits() are now cached per snapshot (app/cache.py), warmed in the background after startup and after each
publish, and read only the set_stats counters they use. These tests pin: the output is the same as before the change,
results are cached per snapshot, the warmer fills the cache at startup and again when the snapshot changes, and
overlapping calls compute once."""
import importlib.util, os, sqlite3, threading, time
import pytest

HERE = os.path.dirname(__file__)


def _load(name):
    spec = importlib.util.spec_from_file_location(f"ref_{name}", os.path.join(HERE, "reference", f"{name}.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _wait(cond, timeout=30):
    end = time.time() + timeout
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.05)
    return False


def _swap_to_copy(monkeypatch, tmp_path, snap_id):
    """Point the API at a copy of the current snapshot with another snapshot id (what a publish does)."""
    from app import settings
    dst = tmp_path / f"{snap_id}.db"
    src = sqlite3.connect(f"file:{settings.DB_PATH}?mode=ro", uri=True)
    out = sqlite3.connect(dst)
    src.backup(out)
    out.execute("update snapshot_meta set value = ? where key = 'snapshot_id'", (snap_id,))
    out.commit(); out.close(); src.close()
    monkeypatch.setattr(settings, "DB_PATH", str(dst))


def _warm_names(snap):
    from app import cache
    names = cache.cached_names(snap)
    want = ["mr_bands('all', 'ranked')", "mr_bands('all', 'all')", "mr_bands('others', 'ranked')", "mr_bands('others', 'all')",
            "traits('all',)", "traits('others',)", "traits('me',)"]
    return all(any(n.endswith(w) for n in names) for w in want)


def test_output_shape_and_demo_rows(client):
    """Every view and context answers (T-181 replaced the "identical to the pre-change code" check: the band values are pooled
    now, tests/test_t181_registry.py pins them)."""
    from app.queries import mr_bands as B, traits as T
    for view in ("all", "others"):
        for ctx in ("ranked", "other", "all"):
            assert B.mr_bands(view, ctx)["pooled"] is True, (view, ctx)
    for view in ("all", "others", "me"):
        assert T.traits(view)["rows"] is not None, view
    d = B.mr_bands("all", "all")
    assert any(r["bands"][b] for r in d["metrics"] for b in r["bands"]), "demo data should fill the MR band table"
    assert any(r["bands"][b] for r in d["lenses"] for b in r["bands"]), "demo data should fill the damage lenses"
    assert T.traits("all")["rows"], "demo data should give traits rows"


def test_snapshot_checks_do_not_scale_with_rows(client, monkeypatch):
    """The slow part before the fix: mr_bands looked a metric up in the registry once per metric and player-set, and every
    lookup re-checked the snapshot file (db.engine: realpath + stat), ~300k times on the live data. Now the checks are
    per query, not per row."""
    from app import db
    from app.queries import mr_bands as B, traits as T
    n, me, real = {"k": 0}, threading.get_ident(), db._key

    def counting(p):   # this thread only: the background warmer checks the snapshot too
        if threading.get_ident() == me:
            n["k"] += 1
        return real(p)
    monkeypatch.setattr(db, "_key", counting)
    getattr(B.mr_bands, "__wrapped__", B.mr_bands)("all", "all")
    getattr(T.traits, "__wrapped__", T.traits)("all")
    assert n["k"] < 500, n   # ~150: per query and per metric label; the old code made ~4,700 on the demo data, ~300k live


def test_cached_per_snapshot(client, monkeypatch, tmp_path):
    from app import db, cache
    from app.queries import mr_bands as B, traits as T
    first = B.mr_bands("all", "ranked")
    assert B.mr_bands("all", "ranked") is first   # same snapshot: the stored result
    tr = T.traits("others")
    assert T.traits("others") is tr
    old = db.meta()["id"]
    _swap_to_copy(monkeypatch, tmp_path, "test-swap-cache")
    assert db.meta()["id"] == "test-swap-cache"
    again = B.mr_bands("all", "ranked")
    assert again is not first and again == first   # a new snapshot computes again (same data here, so the same output)
    assert T.traits("others") is not tr
    assert not cache.cached_names(old), "results of the older snapshot are dropped"


def test_warmed_after_startup(client):
    """The client fixture runs the app's lifespan, which starts the warmer (SHOTOKAN_WARM_INTERVAL=0.2 in conftest)."""
    from app import db, cache
    snap = db.meta()["id"]
    assert _wait(lambda: cache.state["warmed"] == snap and _warm_names(snap)), (cache.state, cache.cached_names(snap))
    assert set(cache.state["times"]) >= {"mr_bands all ranked", "mr_bands all all", "traits all", "traits others", "traits me"}
    r = client.get("/api/v1/analysis/mr-bands?context=ranked")
    assert r.status_code == 200 and r.json()["snapshot"]["id"] == snap


def test_rewarmed_after_publish(client, monkeypatch, tmp_path):
    """A snapshot swap is picked up by the warmer without any request: the first visitor finds the results ready."""
    from app import cache
    _swap_to_copy(monkeypatch, tmp_path, "test-swap-warm")
    assert _wait(lambda: cache.state["warmed"] == "test-swap-warm" and _warm_names("test-swap-warm")), cache.state


def test_overlapping_calls_compute_once(client):
    from app import cache
    calls = []

    @cache.cached
    def slow(x):
        calls.append(x); time.sleep(0.3)
        return {"x": x}

    out = []
    ts = [threading.Thread(target=lambda: out.append(slow(7))) for _ in range(4)]
    for t in ts: t.start()
    for t in ts: t.join()
    assert calls == [7] and len(out) == 4 and all(o is out[0] for o in out)


def test_warmer_off_with_zero_interval(client):
    from app import cache
    assert cache.start_warmer(0) is None
