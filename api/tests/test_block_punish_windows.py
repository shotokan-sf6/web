"""block_punishes windows (T-106, 2026-12-18): stand-still and with-movement counts from the tools' punish_windows reach columns,
the registry's rule (wiki-disagrees windows out, an unpunished window out only when its reach is 'no'); a snapshot without the
columns counts every row. T-158 (2026-12-20): readers see one figure, block punishes (close range); ranged (mid) windows stay
internal and are not returned. Synthetic rows, no snapshot."""
import pytest


@pytest.fixture
def ST(client):   # the session client sets the snapshot env first (importing app before it would bind the wrong database)
    from app.queries import stats
    return stats

ROW = dict(set_key="S1", game_no=1, round=1, round_timer=80, defender_id=1, attacker_id=2, attacker_char="Ryu", defender_char="Cammy",
           move="3HP", adv=-20, distance=2.0, range="close", action=None, check_note="ok", adv_used=-20, adv_band="11", punish_starter=None,
           punish_damage=None, used_damage=None, best_starter=None, best_route=None, best_damage=None, best_meterless_starter=None,
           best_meterless_damage=None, damage_gap=None, starter_verdict=None, verdict_note=None)


def _rows(with_reach):
    def f(sql, **kw):
        if "reach_still" in sql and not with_reach: raise RuntimeError("no such column: w.reach_still")
        out = []
        for res, still, moving, note in (("held / walked", "no", "yes", "ok"),       # reachable only after moving in
                                         ("held / walked", "no", "no", "ok"),        # out of reach either way
                                         ("held / walked", "yes", "yes", "ok"),
                                         ("punished", "yes", "yes", "ok"),
                                         ("held / walked", "unknown", "unknown", "ok"),
                                         ("held / walked", "yes", "yes", "wiki disagrees (wiki -2)")):
            r = dict(ROW, result=res, check_note=note)
            if with_reach: r.update(reach_still=still, reach_moving=moving)
            out.append(r)
        return out
    return f


def test_stand_still_and_with_movement(monkeypatch, ST):
    monkeypatch.setattr(ST, "rows", _rows(True))
    m = ST.block_punishes(1, [{"set_key": "S1"}])["block_punishes"]
    assert (m["windows"], m["windows_with_movement"], m["windows_all"], m["punished"]) == (3, 4, 6, 1)
    assert m["punished_pct"] == 33.3 and m["punished_pct_with_movement"] == 25.0


def test_old_snapshot_counts_every_row(monkeypatch, ST):
    monkeypatch.setattr(ST, "rows", _rows(False))
    out = ST.block_punishes(1, [{"set_key": "S1"}])
    assert out["block_punishes"]["windows"] == 6 and "windows_with_movement" not in out["block_punishes"] and "predates" in out["windows_rule"]


def test_ranged_windows_stay_internal(monkeypatch, ST):
    """T-158: mid-range windows are never returned or added to block punishes; the old output had a "mid" figure."""
    base = _rows(True)
    monkeypatch.setattr(ST, "rows", lambda sql, **kw: base(sql, **kw) + [dict(r, range="mid") for r in base(sql, **kw)])
    out = ST.block_punishes(1, [{"set_key": "S1"}])
    assert "mid" not in out and "close" not in out and "missed_close" not in out
    assert out["block_punishes"]["windows_all"] == 6          # the close rows only
    assert all(x["range"] == "close" for x in out["missed_block_punishes"])
    assert "mid_punish" not in out["windows_rule"]


def test_mid_metrics_left_out_of_pooled_outputs(monkeypatch, ST):
    """T-158: the registry keeps mid_punish_pct and its counters; the pooled metrics the pages and the MCP show leave them out."""
    from collections import Counter
    assert {"mid_punish_pct", "mid_punish_mv_pct", "punish_windows_mid", "punish_windows_mid_mv"} <= ST.internal()   # metric_defs.internal (T-181)
    monkeypatch.setattr(ST, "_registry", lambda: [("close_punish_pct", ["punish_close"], "rate", "punishes_landed_close", "punish_windows_close"),
                                                  ("mid_punish_pct", [], "rate", "punishes_landed_mid", "punish_windows_mid"),
                                                  ("punish_windows_mid", [], "base", "punish_windows_mid", None)])
    s = Counter(punishes_landed_close=2, punish_windows_close=4, punishes_landed_mid=0, punish_windows_mid=9)
    m = ST._metrics(s, Counter(), 3, 1)
    assert m["close_punish_pct"] == 50.0 and m["punish_close"] == 50.0
    assert "mid_punish_pct" not in m and "punish_windows_mid_n" not in m


def test_t159_t160_metrics_left_out_of_pooled_outputs(monkeypatch, ST):
    """T-159 / T-160 (2026-12-20): the attacker's unsafe moves at range and the lights thrown stay internal (the old lists let them through)."""
    from collections import Counter
    from app.queries import sets as SE
    assert {"unsafe_blocked", "unsafe_at_range", "unsafe_at_range_pct", "unsafe_at_range_punished_pct", "lights_thrown"} <= ST.internal()
    assert {"unsafe_blocked", "unsafe_at_range", "unsafe_at_range_punished", "lights_thrown"} <= SE.INTERNAL_COUNTERS
    monkeypatch.setattr(ST, "_registry", lambda: [("unsafe_at_range_pct", [], "rate", "unsafe_at_range", "unsafe_blocked"),
                                                  ("lights_thrown", [], "count", "lights_thrown", None),
                                                  ("throws", [], "count", "throws", None)])
    m = ST._metrics(Counter(unsafe_at_range=3, unsafe_blocked=6, lights_thrown=4, throws=6), Counter(), 3, 1)
    assert m["throws"] == 2.0
    assert not {"unsafe_at_range_pct", "unsafe_blocked_n", "lights_thrown", "lights_thrown_n"} & set(m)


def test_t157_carry_flags_left_out_of_pooled_outputs(monkeypatch, ST):
    """T-157 (2026-12-21): the corner carry flags stay internal (registry INTERNAL; the old lists let them through)."""
    from collections import Counter
    from app.queries import sets as SE
    assert {"carry_flags", "carry_rounds"} <= ST.internal()
    assert {"carry_flags", "carry_rounds"} <= SE.INTERNAL_COUNTERS
    monkeypatch.setattr(ST, "_registry", lambda: [("carry_rounds", [], "base", "carry_rounds", None),
                                                  ("carry_flags", [], "count", "carry_flags", "carry_rounds"),
                                                  ("throws", [], "count", "throws", None)])
    m = ST._metrics(Counter(carry_flags=2, carry_rounds=6, throws=6), Counter(), 3, 1)
    assert m["throws"] == 2.0
    assert not {"carry_flags", "carry_flags_n", "carry_rounds_n"} & set(m)
