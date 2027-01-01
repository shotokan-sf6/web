"""T-313 (2026-12-31): hit confirm windows on the character page and hit confirm numbers on the player page.

The kind 'gap' and the 25 + 25 floor in app/metrics.py and the pooled MCP stats, the windows table (what ships, what must not, the
words for a button without a window) and the numbers per character. Demo snapshot and hand-made counters only."""
import os
import sqlite3
import sys

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FULL = dict(hc_link_hit_n=40, hc_link_hit_c=30, hc_link_blk_n=25, hc_link_blk_c=5)


def _con():
    from app import settings
    return sqlite3.connect(f"file:{settings.DB_PATH}?mode=ro", uri=True)


# ---- the registry's rule

def test_gap_is_one_rate_minus_the_other_pooled(client):
    from app import metrics as M
    assert M.value("confirm_link_gap", FULL) == pytest.approx(75 - 20)     # 30 / 40 - 5 / 25, not the hit rate alone
    more = {k: FULL[k] + v for k, v in dict(hc_link_hit_n=60, hc_link_hit_c=0, hc_link_blk_n=75, hc_link_blk_c=5).items()}
    assert M.value("confirm_link_gap", more) == pytest.approx(30 - 10)     # pooled over sets, never a mean of each set's gap (27.5 - ...)
    assert set(M.counters("confirm_link_gap")) == set(FULL)


@pytest.mark.parametrize("side", ["hit", "blk"])
def test_no_number_under_25_on_either_side(client, side):
    from app import metrics as M
    t = dict(FULL, **{f"hc_link_{side}_n": 24, f"hc_link_{side}_c": 4})
    for k in ("confirm_link_gap", "confirm_link_hit_pct", "confirm_link_block_pct"):
        assert M.value(k, FULL) is not None and M.value(k, t) is None, k     # the hit share needs the blocks too
    assert M.value("throws", dict(throws=3, rounds=2)) == 1.5     # a metric without a floor is untouched


def test_pooled_stats_know_the_gap(client):
    """The MCP's player stats: before, a gap was left out and a share came without its floor."""
    from collections import Counter
    from app.queries import stats as ST
    m = ST._metrics(Counter(FULL), Counter(), 10, 5)
    assert m["confirm_link_gap"] == 55.0 and m["confirm_link_hit_pct"] == 75.0 and m["hc_link_blk_n_n"] == 25
    m = ST._metrics(Counter(dict(FULL, hc_link_blk_n=24)), Counter(), 10, 5)
    assert m["confirm_link_gap"] is None and m["confirm_link_hit_pct"] is None
    assert not {"confirm_cancel_late_pct", "confirm_drc_low_drive_pct"} & set(m)   # internal: not shown


def test_metrics_page_names_the_kind(client):
    ms = [m for g in client.get("/api/v1/manual/metrics").json()["data"]["groups"] for m in g["metrics"]]
    g = next(m for m in ms if m["key"] == "confirm_light_gap")
    assert g["scaling"] == "percentage points, pooled" and g["den2"] == "hc_light_blk_n" and g["min_n"] == 25


# ---- what ships

def test_snapshot_holds_only_the_window_used(client):
    con = _con()
    cols = [r[1] for r in con.execute("pragma table_info(confirm_windows)")]
    assert {"confirm_window", "observation_window", "press_window", "source"} <= set(cols)
    assert not {"measured_window", "formula_window", "basis", "block_adv"} & set(cols)
    assert not any(v == 77 or v == "demo basis" for r in con.execute("select * from confirm_windows") for v in r)
    assert not con.execute("select 1 from sqlite_master where name in ('confirm_obs', 'confirm_chances')").fetchone()


def test_validate_refuses_what_must_not_ship(tmp_path, client):
    from app import settings
    sys.path.insert(0, os.path.join(ROOT, "publish"))
    import publish as P
    db = tmp_path / "bad.db"
    out = sqlite3.connect(db); _con().backup(out)
    assert P.validate(str(db)) == []
    out.execute("alter table confirm_windows add column formula_window INTEGER"); out.execute("create table confirm_chances (set_key TEXT)"); out.commit(); out.close()
    errs = " ".join(P.validate(str(db)))
    assert "confirm_windows.formula_window" in errs and "confirm_chances" in errs


# ---- the windows

def test_windows_in_words(client):
    from app.queries import confirms as C
    w = C.windows("Cammy")
    c = {x["button"]: x for x in w["cancels"]}
    assert [x["button"] for x in w["cancels"]] == ["5LP", "5MP", "5HK", "2MK"]      # standing first, light to heavy
    assert (c["5MP"]["window"], c["5MP"]["source"], c["5MP"]["confirmable"], c["5MP"]["note"]) == (18, "calculated", True, "yes")
    assert c["5LP"]["state"] == "short" and c["5LP"]["note"].startswith("can't be confirmed reliably") and not c["5LP"]["confirmable"]
    assert c["2MK"]["window"] == 16 and c["2MK"]["note"].startswith("can't be confirmed reliably")     # over 15f and still not
    assert c["5HK"]["state"] == "twice" and c["5HK"]["confirmable"]
    assert [(x["to"], x["window"], x["observation"], x["press"], x["confirmable"]) for x in w["links"]] == [("2LP", 19, 31, 6, True), ("5MK", 14, 26, 5, False)]
    j = {x["button"]: x for x in C.windows("Juri")["cancels"]}
    assert j["4HK"]["window"] is None and j["4HK"]["note"].startswith("no window: it hits more than once")
    assert j["6HP"]["note"] == "no window: we haven't measured how many frames it stays active yet"
    assert C.windows("Nobody") is None


def test_moves_page_carries_the_windows(client, monkeypatch):
    from app.queries import confirms as C, stats as ST
    page = getattr(ST.moves_page, "__wrapped__", ST.moves_page)
    assert page("tester")["hit_confirm"] is None                          # no window for this character: no section
    monkeypatch.setattr(C, "_table", lambda: False)
    assert C.windows("Cammy") is None          # a snapshot from before the table


# ---- the player's numbers

def test_player_numbers_per_character(client):
    r = client.get("/api/v1/players/1/hit-confirms").json()
    assert r["since"] == "2026-12-04"
    c, = r["data"]
    assert c["character"] == "Cammy"
    n = {x["key"]: x for x in c["numbers"]}
    assert list(n) == ["cancel", "drc", "drc2mk", "light", "link"]
    assert n["cancel"]["shape"] == "shares" and n["cancel"]["gap"] is None and n["cancel"]["enough"]     # two shares, never a gap
    assert (n["cancel"]["hit"]["pct"], n["cancel"]["block"]["pct"]) == (25, 0) and n["cancel"]["hit"]["n"] == 4 * c["games"]
    assert n["link"]["gap"] == 50 and (n["link"]["hit"]["pct"], n["link"]["block"]["pct"]) == (75, 25)
    assert not n["light"]["enough"] and n["light"]["gap"] is None and n["light"]["hit"]["pct"] is None     # plenty of hits, no blocks
    assert n["light"]["hit"]["n"] > 25 and n["light"]["block"]["n"] == 0 and n["light"]["need"] == 25
    assert set(c) == {"character", "games", "numbers"}     # no combined score
    assert client.get("/api/v1/players/999/hit-confirms").status_code == 404


def test_a_character_without_the_button_has_no_number_for_it(client):
    """Nobody on Juri has had a 2MK cancel or a link in the demo, so neither shows as 'not enough yet'."""
    pid = next(r[0] for r in _con().execute("select player_id from players where name = 'Pokemaster'"))
    c, = client.get(f"/api/v1/players/{pid}/hit-confirms").json()["data"]
    assert c["character"] == "Juri" and [x["key"] for x in c["numbers"]] == ["cancel", "drc", "light"]


def test_a_switch_inside_a_set_counts_per_character(client, monkeypatch):
    """game_stats has the character of each game; most games first."""
    from app.queries import confirms as C
    got = [dict(character=ch, metric=k, value=v, games=g) for ch, g, t in (("Ken", 3, dict(FULL, hc_link_blk_n=10)), ("Ryu", 8, FULL)) for k, v in t.items()]
    monkeypatch.setattr(C, "_counters", lambda pid, keys: got)
    monkeypatch.setattr(C, "_has_buttons", lambda: {"Ryu": {"link", "cancel"}, "Ken": {"link"}})
    out = C.player(1)
    link = [next(x for x in c["numbers"] if x["key"] == "link") for c in out]
    assert [[x["key"] for x in c["numbers"]] for c in out] == [["cancel", "link"], ["link"]]
    assert [c["character"] for c in out] == ["Ryu", "Ken"] and [x["gap"] for x in link] == [55, None] and link[1]["block"]["n"] == 10


def test_a_small_share_keeps_its_count(client, monkeypatch):
    """3 of 622 rounds to 0%: the count comes along, so the page writes '<1%' and not '0%'; the gap is taken before rounding."""
    from app.queries import confirms as C
    t = dict(hc_link_hit_n=622, hc_link_hit_c=3, hc_link_blk_n=2838, hc_link_blk_c=0)
    monkeypatch.setattr(C, "_counters", lambda pid, keys: [dict(character="Ryu", metric=k, value=v, games=9) for k, v in t.items()])
    monkeypatch.setattr(C, "_has_buttons", lambda: {"Ryu": {"link"}})
    n, = C.player(1)[0]["numbers"]
    assert n["hit"] == dict(n=622, made=3, pct=0) and n["block"] == dict(n=2838, made=0, pct=0) and n["gap"] == 0


def test_hidden_while_the_metrics_are_internal(client, monkeypatch):
    """A snapshot from before the site part flags every confirm metric internal: the page gets no numbers."""
    from app import metrics as M
    from app.queries import confirms as C
    monkeypatch.setattr(M, "internal", lambda: {k for k in M.defs() if k.startswith("confirm_")})
    assert C.player(1) == []


# ---- the other places that pool registry metrics (none lists a confirm metric today)

def test_the_floor_holds_where_else_metrics_are_pooled(client):
    """The MR bands cell, the traits page's weighted pool and the snapshot's per-character values all know min_n and den2."""
    from app import metrics as M
    from app.queries import mr_bands as B, traits as T
    sys.path.insert(0, os.path.join(ROOT, "publish"))
    from derive import player_character as PC
    under, hit, gap = dict(FULL, hc_link_blk_n=24), M.get("confirm_link_hit_pct"), M.get("confirm_link_gap")
    cell = lambda d, *cs: B._cell(d, [(i, (f"s{i}", i)) for i in range(len(cs))], {(f"s{i}", i): c for i, c in enumerate(cs)})
    assert cell(hit, under) is None and cell(hit, FULL)["value"] == 75 and cell(gap, FULL)["value"] == 55
    two = cell(hit, under, FULL)
    assert two["value"] == 75 and two["_players"] == [75]          # the player under the floor is in the pool, not in the median
    assert T._pool(hit, [(under, 1.0)]) is None and T._pool(hit, [(FULL, 1.0)]) == 0.75
    assert T._pool(hit, [(under, 4.0)]) is None and T._pool(hit, [(FULL, 0.5)]) == 0.75     # the floor counts hits and blocks, not weights
    assert PC.metric_value(hit, under) is None and PC.metric_value(hit, FULL) == 75 and PC.metric_value(gap, FULL) is None


def test_no_gap_on_the_pages_that_cannot_show_points(client):
    """The traits page and the per-character tiles have no unit for percentage points."""
    from app import metrics as M
    from app.queries import traits as T
    sys.path.insert(0, os.path.join(ROOT, "publish"))
    from derive import player_character as PC
    kinds = {k: (M.get(k) or {}).get("kind") for k in [x[0] for x in T._keys()] + list(PC.PR)}
    assert "gap" not in kinds.values() and any(kinds.values())
