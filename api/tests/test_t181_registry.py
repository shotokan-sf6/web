"""T-181 (2026-12-22, grill Q3-Q6): the MR bands page, winning traits, the player page's Summary and the MCP pooled
stats read the metrics registry (Rule 3).

Each test would have failed on the old code: mr_bands averaged per-set values per band, traits averaged per-set rates, the
Summary was per game with hand num / den, stats._registry dropped `per` and rounded ratios to integers, and the MCP kept its own
INTERNAL list. Demo snapshot only (publish/demo/make_demo.py: synthetic players).
"""
import sqlite3
from collections import defaultdict

import pytest


def _con():
    from app import settings
    c = sqlite3.connect(f"file:{settings.DB_PATH}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    return c


def test_mr_bands_pool_num_over_den(client):
    from app.queries import mr_bands as B
    d = getattr(B.mr_bands, "__wrapped__", B.mr_bands)("all", "all")
    con = _con()
    band = {(r["set_key"], r["player_id"]): r["band"] for r in con.execute("select set_key, player_id, band from player_set")}
    tot = defaultdict(lambda: defaultdict(float)); per = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))
    for r in con.execute("select set_key, player_id, metric, value from set_stats where metric in ('throws', 'rounds', 'after_block_hold', 'after_block_n')"):
        b = band.get((r["set_key"], r["player_id"]))
        if b: tot[b][r["metric"]] += r["value"]; per[b][r["player_id"]][r["metric"]] += r["value"]
    rows = {r["key"]: r for r in d["metrics"]}
    checked = 0
    for b, t in tot.items():
        c = rows["throws"]["bands"].get(b)
        if c is None: continue
        assert c["value"] == pytest.approx(round(t["throws"] / t["rounds"], 2))          # sum(num) / sum(rounds), not a mean of sets
        assert c["mean"] == c["value"] and c["players"] == len(per[b])
        pv = sorted(p["throws"] / p["rounds"] for p in per[b].values() if p["rounds"])
        assert c["median"] == pytest.approx(round((pv[(len(pv) - 1) // 2] + pv[len(pv) // 2]) / 2, 2))   # median of players' pooled values
        h = rows["after_block_hold"]["bands"][b]
        assert h["value"] == pytest.approx(round(100 * t["after_block_hold"] / t["after_block_n"], 2))
        checked += 1
    assert checked and d["pooled"] is True


def test_mr_bands_economy_rows_come_from_counters(client):
    """press_share and lost_round_full_super are registry rates over the stored economy counters (no page formula)."""
    from app import metrics as M
    from app.queries import mr_bands as B
    assert M.get("press_share")["kind"] == "rate" and M.get("press_share")["den"] == "set_decision_presses"
    d = getattr(B.mr_bands, "__wrapped__", B.mr_bands)("all", "all")
    rows = {r["key"]: r for r in d["metrics"]}
    assert any(rows["press_share"]["bands"].values()) and any(rows["drive_spent_pr"]["bands"].values())


def test_traits_pooled_per_side(client):
    from app.queries import traits as T
    out = getattr(T.traits, "__wrapped__", T.traits)("all")
    P = T._pairs()
    th = next(r for r in out["rows"] if r["metric"] == "throws")
    w = sum(p["weight"] * p["W"].get("throws", 0) for p in P) / sum(p["weight"] * p["W"]["rounds"] for p in P)
    assert th["winner"] == pytest.approx(round(w, 3)) and th["unit"] == "per round"
    keys = {r["metric"] for r in out["rows"]}
    assert "wake_up_attack_pct" in keys and not {"wake_up_attack", "cf_counter_hits", "jump_ins_anti_aired"} & keys   # registry keys, not counters


def test_stats_honour_per_and_ratio_precision(monkeypatch, client):
    from collections import Counter
    from app.queries import stats as ST
    monkeypatch.setattr(ST, "_registry", lambda: [("taken_x", [], "count", "taken_x", None, "game"), ("secs_per", [], "ratio", "secs", "n", None),
                                                  ("throws", [], "count", "throws", None, None)])
    m = ST._metrics(Counter(taken_x=900, secs=7, n=3, throws=6), Counter(), 6, 3)
    assert m["taken_x"] == 300.0          # per game (3 games), not per round (6)
    assert m["secs_per"] == 2.33          # 2 decimals, was round() -> 2
    assert m["throws"] == 1.0


def test_internal_from_metric_defs(client):
    from app import metrics as M
    from app.queries import stats as ST
    assert not hasattr(ST, "INTERNAL")
    assert {"mid_punish_pct", "lights_thrown", "carry_flags"} <= M.internal() == ST.internal()
    assert "throws" not in M.internal()


def test_key_metrics_all_in_registry(client):
    from app import metrics as M
    from app.queries import stats as ST
    assert all(M.get(k) for k in ST.KEY_METRICS), [k for k in ST.KEY_METRICS if not M.get(k)]
    assert "damage_dealt_per_game" not in ST.KEY_METRICS


def test_player_summary_per_round(client):
    """The Summary (per_game_json, built at publish) and the live endpoint are per round from the registry and agree."""
    p = client.get("/api/v1/players/1").json()["data"]
    pg = p["per_game"]
    assert pg["per"] == "round" and pg["rounds"] > 0
    con = _con()
    keys = [r["set_key"] for r in con.execute("select set_key from player_set where player_id = 1")]
    q = ",".join("?" * len(keys))
    t = dict(con.execute(f"select metric, sum(value) from set_stats where player_id = 1 and set_key in ({q}) and metric in ('throws', 'rounds') group by metric", keys).fetchall())
    assert pg["throws"] == pytest.approx(round(t["throws"] / t["rounds"], 2))
    live = client.get("/api/v1/players/1/per-game").json()["data"]
    assert live["per"] == "round" and live["throws"] == pg["throws"]
