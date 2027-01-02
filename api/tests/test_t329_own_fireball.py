"""T-329 (2027-01-01): the MCP's anti_airs splits the jumps at the player's own fireball by the time left, one fireball and a trap apart, and counts a jumper the
fireball hit apart from the anti-airs. Hand-made rows only."""
import pytest


def _row(result, sit=None, left=None, free=1, me=1, hit=0):
    return dict(jumper_id=2 if me == 1 else 1, defender_id=me, direction="forward", jump_attack="j.HK", result=result, defender_free=free, anti_air_with=None, opened=None, pressed=None, distance=2.0,
                answer=None, context="neutral", context_gap=None, context_side=None, cancel_from=None, jump_type="jump", fireball_situation=sit, fireball_left=left, fireball_hit=hit if sit or hit else None)


@pytest.fixture
def airs(client, monkeypatch):
    from app.queries import stats as ST

    def run(data, new=True):
        def fake(sql, **p):
            if "fireball" in sql:
                if not new: raise RuntimeError("no such column: fireball_hit")
                return [r for r in data if r["defender_id"] == 1 and r["fireball_hit"] is not None]
            return [dict(r) for r in data] if "jumper_id" in sql else []
        monkeypatch.setattr(ST, "rows", fake)
        return ST.anti_airs(1, [{"set_key": "SET"}])
    return run


def test_a_jumper_the_fireball_hit_is_on_neither_side_of_the_rate(airs):
    r = airs([_row("anti-air")] * 2 + [_row("hit")] * 2 + [_row("fireball", "neutral", 9, free=0, hit=1)] * 4 + [_row("fireball", free=0, me=2, hit=1)])
    d = r["as_defender"]; assert (d["jump_ins"], d["free"], d["anti_air_pct"], d["at_their_own_fireball"]["stopped_by_the_fireball_itself"]) == (8, 4, 50.0, 4)
    assert r["as_jumper"]["stopped_by_a_fireball"] == 1 and d["at_their_own_fireball"]["one_fireball"]["jump_ins"] == 0   # nobody had to answer those


def test_one_fireball_and_a_trap_have_their_own_floors(airs):
    data = [_row("hit", "neutral", -3, free=0)] * 2 + [_row("hit", "neutral", 7)] * 2 + [_row("anti-air", "neutral", 8)] * 10
    b = airs(data + [_row("anti-air", "trap", 8)] * 19 + [_row("hit", "other", 8)] * 5)["as_defender"]["at_their_own_fireball"]
    z = b["one_fireball"]["by_time_left"]; assert [(z[w]["jump_ins"], z[w]["share_pct"]) for w in z] == [(2, 14.3), (2, 14.3), (10, 71.4)]
    assert z["8 frames or more"]["anti_air_pct"] == 100.0 and z["1-7 frames"]["anti_air_pct"] is None and "anti_air_pct" not in z["no time"] and "inhuman reaction time" in z["no time"]["note"]
    t = b["fireball_trap"]; assert t["jump_ins"] == 19 and t["by_time_left"]["8 frames or more"]["share_pct"] is None
    t = airs([_row("anti-air", "trap", 8)] * 20)["as_defender"]["at_their_own_fireball"]["fireball_trap"]["by_time_left"]["8 frames or more"]; assert (t["share_pct"], t["anti_air_pct"]) == (100.0, 100.0)


def test_an_older_snapshot_has_no_block(airs):
    d = airs([_row("anti-air")] * 3, new=False)["as_defender"]; assert "at_their_own_fireball" not in d and d["anti_air_pct"] == 100.0


def test_the_words_blame_nobody(airs):
    b = airs([_row("hit", "neutral", 3)])["as_defender"]["at_their_own_fireball"]; assert not any(w in str(b).lower() for w in ("didn't", "nothing", "tried", "failed"))
