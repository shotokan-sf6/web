"""T-321 (2026-12-31): the MCP's anti_airs says what the player did about the jumps they were free for. Hand-made rows only."""
import pytest


def _rows(*xs):
    return [dict(answer=a, aa_special=s, context=c, after_whiff=w, defender_free=1, frames_left=None, dp_input=None) for a, s, c, w, n in xs for _ in range(n)]


@pytest.fixture
def answers(client, monkeypatch):
    from app.queries import stats as ST

    def run(rows):
        def fake(sql, **p):
            if rows is None: raise RuntimeError("no such column: answer")
            if "set_stats" in sql: return [{"n": 20}]   # jumps a late one can be read for (T-326)
            return rows
        monkeypatch.setattr(ST, "rows", fake)
        return ST._answers(1, "(:k0)", {"k0": "SET"})
    return run


def test_the_split_and_the_situations(answers):
    r = answers(_rows(("stopped", 1, "neutral", None, 6), ("stopped early", 0, "neutral", None, 2), ("misinput", 1, "neutral", "defender", 4), ("none", 0, "neutral", "defender", 8), ("none", 0, "own_pressure", None, 3)))
    assert r["jump_ins"] == 23 and r["ready_pct"] == round(1200 / 23, 1)
    assert (r["counts"]["misinput"], r["counts"]["not_ready"]) == (4, 11) and sum(r["counts"].values()) == 23
    assert (r["stopped_when_a_button_was_pressed_pct"], r["anti_air_special_attempts"], r["misinput_pct_of_attempts"]) == (60.0, 10, 40.0)   # a button already out isn't one they pressed
    by = r["not_ready_by_situation"]
    assert by["after the player's own whiffed normal"] == {"jump_ins": 12, "not_ready": 8, "not_ready_pct": 66.7}
    assert by["in the jumper's pressure"]["not_ready_pct"] is None        # 3 jumps: too few
    assert by["in neutral, no whiff before"]["jump_ins"] == 8


def test_the_misses_say_not_ready_by_the_same_rule():
    from app.queries import stats as ST
    free = [dict(result="blocked", distance=1.0, pressed=None, answer=a) for a in ("none", "no move", "moved", None)]
    b = ST._aa_block(free)   # "no move" and "moved" had no attack either, but they were ready; the row without an answer goes by the attack
    assert b["missed_not_ready_pct"] == 50.0 and not any("nothing" in k for k in b)
    assert ST._aa_block([dict(result="hit", distance=1.0, pressed=p) for p in (None, "5HP")])["missed_not_ready_pct"] == 50.0   # an older snapshot


def test_an_older_snapshot_has_no_block(answers):
    assert answers(None) is None and answers([]) is None


def test_the_words_never_say_a_player_did_not_try(answers):
    r = answers(_rows(("none", 0, "neutral", None, 30)))
    names = " ".join([*r["counts"], *r["not_ready_by_situation"]]).lower()
    assert "nothing" not in names and "try" not in names
