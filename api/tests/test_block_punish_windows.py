"""block_punishes windows (T-106, 2026-12-18): stand-still and with-movement counts from the tools' punish_windows reach columns,
the registry's rule (wiki-disagrees windows out, an unpunished window out only when its reach is 'no'); a snapshot without the
columns counts every row. Synthetic rows, no snapshot."""
import pytest


@pytest.fixture
def ST(client):   # the session client sets the snapshot env first (importing app before it would bind the wrong database)
    from app.queries import stats
    return stats

ROW = dict(set_key="S1", game_no=1, round=1, round_timer=80, defender_id=1, attacker_id=2, attacker_char="Ryu", defender_char="Cammy",
           move="3HP", adv=-20, distance=4.0, range="mid", action=None, check_note="ok", adv_used=-20, adv_band="11", punish_starter=None,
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
    m = ST.block_punishes(1, [{"set_key": "S1"}])["mid"]
    assert (m["windows"], m["windows_with_movement"], m["windows_all"], m["punished"]) == (3, 4, 6, 1)
    assert m["punished_pct"] == 33.3 and m["punished_pct_with_movement"] == 25.0


def test_old_snapshot_counts_every_row(monkeypatch, ST):
    monkeypatch.setattr(ST, "rows", _rows(False))
    out = ST.block_punishes(1, [{"set_key": "S1"}])
    assert out["mid"]["windows"] == 6 and "windows_with_movement" not in out["mid"] and "predates" in out["windows_rule"]
