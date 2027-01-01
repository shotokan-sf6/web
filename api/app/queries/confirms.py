"""Hit confirms (T-313, 2026-12-31; docs/analysis-methods.md, "Hit confirms").

windows(char): how long each button of a character gives to see the hit, from the snapshot's confirm_windows (schema 1.16): one
entry per button that cancels, one per link. Our own numbers only: measured in the captures, or calculated from our measured frames.

player(pid): how often a player follows up when the button hit and when it was blocked, per character, from the counters
hc_* pooled over the player's games captured since SINCE (the registry's confirm_* metrics: app/metrics.py value(), their 25 + 25 floor). Cancels and
Drive Rush cancels are two shares side by side, light strings and links also a gap in points; never one combined score."""
from collections import defaultdict
from .. import metrics as M
from ..cache import cached, register
from ..db import rows

MIN_WINDOW = 15      # frames: under this a window can't be confirmed reliably (tools shotokan/confirm.py MIN_WINDOW)
NEED = 25            # hits, and blocks, before a number is shown; the registry's min_n goes first
SINCE = "2026-12-04"   # captured from this day on (played may be earlier): those captures mark every punish counter, the numbers use only them

# (key, shape): 'shares' = on hit and on block side by side, 'gap' = also hit minus block
KINDS = (("cancel", "shares"), ("drc", "shares"), ("drc2mk", "shares"), ("light", "gap"), ("link", "gap"))
SHORT = f"can't be confirmed reliably: under {MIN_WINDOW} frames"
TWO_MK = "can't be confirmed reliably: a crouching medium kick that cancels never counts, whatever its number"
TWICE_NONE = "no window: it hits more than once, so the time to see it depends on which hits connect"
TWICE = "yes, but it hits more than once, so players' numbers leave it out"
MISSING = {"active frames": "how many frames it stays active", "hitstop": "how long the game freezes when it hits"}


def _order(button):
    """Standing, crouching, then the other directions; light to heavy; punch before kick (the tools' button_order)."""
    d, s = "526341".find(button[0]), "LMH".find(button[1:2])
    return (d if d >= 0 else 9, s if s >= 0 else 9, button[2:3] == "K", button)


def _table():
    return bool(rows("select 1 as x from sqlite_master where type='table' and name='confirm_windows'"))


def cancel_note(button, window, confirmable, why):
    """Can this cancel be confirmed, in words for the page: (state, text). States: yes, short, 2mk, twice, none."""
    why = why or ""
    if window is None:
        if "more than once" in why:
            return "none", TWICE_NONE
        miss = [MISSING.get(x.strip(), x.strip()) for x in why.replace("no window:", "").split(",") if x.strip()]
        return "none", f"no window: we haven't measured {' or '.join(miss)} yet" if miss else "no window: not measured yet"
    if button == "2MK":
        return "2mk", TWO_MK
    if window < MIN_WINDOW or not confirmable:
        return "short", SHORT
    return ("twice", TWICE) if "more than once" in why else ("yes", "yes")


def windows(char):
    """{patch, min_window, cancels: [...], links: [...]} for a character, the newest patch; None without any (an older snapshot too)."""
    if not char or not _table():
        return None
    rs = rows("select * from confirm_windows where char=:c and patch=(select max(patch) from confirm_windows where char=:c)", c=char)
    if not rs:
        return None
    cancels, links = [], []
    for r in rs:
        if r["kind"] == "cancel":
            state, text = cancel_note(r["button"], r["confirm_window"], r["confirmable"], r["why"])
            cancels.append(dict(button=r["button"], window=r["confirm_window"], source=r["source"], n=r["n"], confirmable=state in ("yes", "twice"), state=state, note=text))
        else:
            ok = bool(r["confirmable"])
            links.append(dict(button=r["button"], to=r["follow_up"], window=r["confirm_window"], observation=r["observation_window"], press=r["press_window"],
                              confirmable=ok, note="yes" if ok else SHORT))
    cancels.sort(key=lambda x: _order(x["button"]))
    links.sort(key=lambda x: (_order(x["button"]), -x["window"], _order(x["to"])))
    return dict(patch=rs[0]["patch"], min_window=MIN_WINDOW, cancels=cancels, links=links)


@cached
def _has_buttons():
    """{character: the kinds anyone has had a chance for on it}. A character whose 2MK doesn't cancel, or whose links all start from
    buttons that are plus on block, has no such number; without this it would read 'not enough yet' for good."""
    marks = ", ".join(f"'hc_{k}_{s}_n'" for k, _ in KINDS for s in ("hit", "blk"))
    if rows("select 1 as x from sqlite_master where type='table' and name='stat_game_values'"):   # a whole-table read: the compact tables (T-237), not the view
        q = f"""select distinct g.character as character, m.metric as metric from stat_metrics m join stat_game_values v on v.metric = m.id
                join stat_games g on g.id = v.gp where m.metric in ({marks}) and v.value > 0"""
    elif _per_game():
        q = f"select distinct character, metric from game_stats where metric in ({marks}) and value > 0"
    else:
        q = f"""select distinct ps.character as character, s.metric as metric from set_stats s
                join player_set ps on ps.set_key = s.set_key and ps.player_id = s.player_id where s.metric in ({marks}) and s.value > 0"""
    out = defaultdict(set)
    for r in rows(q):
        out[r["character"]].add(r["metric"].split("_")[1])
    return dict(out)


def _per_game():
    return bool(rows("select 1 as x from sqlite_master where type in ('table', 'view') and name='game_stats'"))


def _counters(pid, keys):
    """[{character, metric, value, games}] of the player's hc_* counters: per game, so a character switch inside a set splits. A
    snapshot without game_stats (the demo) has them per set, under the set's character."""
    marks = ",".join(f":m{i}" for i in range(len(keys)))
    p = {f"m{i}": k for i, k in enumerate(keys)}
    if _per_game():
        return rows(f"select character, metric, sum(value) as value, count(*) as games from game_stats where player_id=:pid and metric in ({marks}) "
                    "group by character, metric", pid=pid, **p)
    return rows(f"""select ps.character as character, s.metric as metric, sum(s.value) as value, sum(coalesce(ps.games_won, 0) + coalesce(ps.games_lost, 0)) as games
                    from set_stats s join player_set ps on ps.set_key = s.set_key and ps.player_id = s.player_id
                    where s.player_id=:pid and s.metric in ({marks}) group by ps.character, s.metric""", pid=pid, **p)


def _shown():
    """{kind: its metric definitions} the snapshot has and shows; {} from before the site part (they were internal)."""
    hide, out = M.internal(), {}
    for k, shape in KINDS:
        ds = {s: M.get(f"confirm_{k}_{s}") for s in ("hit_pct", "block_pct", *(("gap",) if shape == "gap" else ()))}
        if all(d and d["key"] not in hide for d in ds.values()):
            out[k] = ds
    return out


def player(pid):
    """[{character, games, numbers: [{key, shape, need, enough, hit: {n, made, pct}, block: {n, made, pct}, gap}]}], most games first; made =
    how many of the n the follow-up came out after; pct and gap (whole numbers) are None until there are enough hits and blocks. A kind the character has no button for is left out."""
    shown = _shown()
    if not shown:
        return []
    keys = sorted({c for ds in shown.values() for d in ds.values() for c in M.counters(d["key"])})
    tot, games = defaultdict(lambda: defaultdict(float)), defaultdict(int)
    for r in _counters(pid, keys):
        if r["character"]:
            tot[r["character"]][r["metric"]] += r["value"] or 0
            games[r["character"]] = max(games[r["character"]], r["games"])
    has = _has_buttons()
    out = []
    for ch in sorted(tot, key=lambda c: (-games[c], c)):
        nums = []
        for k, shape in KINDS:
            if k not in shown or k not in has.get(ch, ()):
                continue
            ds, t = shown[k], tot[ch]
            v = lambda s: None if s not in ds else M.value(ds[s], t)
            whole = lambda x: None if x is None else round(x)
            side = lambda s: dict(n=int(t[ds[s]["den"]]), made=int(t[ds[s]["num"]]), pct=whole(v(s)))
            nums.append(dict(key=k, shape=shape, need=ds["hit_pct"].get("min_n") or NEED, enough=v("hit_pct") is not None and v("block_pct") is not None,
                             hit=side("hit_pct"), block=side("block_pct"), gap=whole(v("gap"))))
        out.append(dict(character=ch, games=games[ch], numbers=nums))
    return out


register("hit confirm buttons", _has_buttons, order=5)   # warmed after startup and after each publish (app/cache.py): over a second to read
