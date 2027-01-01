"""T-326 (2027-01-01): the MCP's anti_airs tells a late anti-air and a throw apart, and counts the jumps during the player's own button by the
frames left. Hand-made rows only."""
import pytest


def _row(answer, left=None, dp=None, free=1):
    return dict(answer=answer, aa_special=0, context="neutral", after_whiff=None, defender_free=free, frames_left=left, dp_input=dp)


@pytest.fixture
def answers(client, monkeypatch):
    from app.queries import stats as ST

    def run(rows, new=True, late_n=20):
        def fake(sql, **p):
            if "set_stats" in sql: return [{"n": late_n}]
            if "frames_left" not in sql: return [r for r in rows if r["defender_free"] and r["answer"]]
            if not new: raise RuntimeError("no such column: frames_left")
            return [r for r in rows if r["frames_left"] is not None or r["dp_input"] is not None]
        monkeypatch.setattr(ST, "rows", fake)
        return ST._answers(1, "(:k0)", {"k0": "SET"})
    return run


def test_late_is_ready_but_not_pressed_in_time(answers):
    r = answers([_row("late")] * 5 + [_row("throw")] * 5 + [_row("stopped")] * 5 + [_row("none")] * 5)
    assert (r["counts"]["late"], r["counts"]["throw_or_throw_tech"], r["counts"]["not_ready"]) == (5, 5, 5) and sum(r["counts"].values()) == 20
    assert r["ready_pct"] == 75.0 and r["stopped_when_a_button_was_pressed_pct"] == 50.0


def test_the_zones_count_every_jump_and_rate_the_free_ones(answers):
    r = answers([_row("none", 7)] * 6 + [_row("stopped", 14, 9)] * 6 + [_row(None, -2, free=0)] * 3 + [_row("none", 15)] + [_row("stopped", None, 12)] * 4)["after_their_own_button"]
    z = r["zones"]
    assert [z[w]["jump_ins"] for w in z] == [3, 0, 12, 1]
    assert z["7-14 frames"] == {"jump_ins": 12, "free_for": 12, "not_ready": 6, "not_ready_pct": 50.0, "stopped": 6}
    assert z["no time"]["free_for"] == 0 and "inhuman reaction time" in z["no time"]["note"] and z["15 frames or more"]["not_ready_pct"] is None   # one jump: too few
    assert r["dp_input_frames"] == {"dps": 10, "median": 9.0, "average": 10.2}


def test_no_time_is_apart_from_one_to_six(answers):
    z = answers([_row("none", n) for n in (-5, 0, 1, 6, 7)])["after_their_own_button"]["zones"]
    assert [(w, z[w]["jump_ins"]) for w in z] == [("no time", 2), ("1-6 frames", 2), ("7-14 frames", 1), ("15 frames or more", 0)]


@pytest.mark.parametrize("n", [None, 0])
def test_late_is_null_where_it_cannot_be_read(answers, n):
    r = answers([_row("none")] * 20, late_n=n)
    assert r["counts"]["late"] is None and r["late_pct"] is None and r["counts"]["not_ready"] == 20
    assert answers([_row("late")] + [_row("none")] * 29, late_n=20)["late_pct"] == 5.0


def test_an_older_snapshot_has_no_zones(answers):
    r = answers([_row("none")] * 3, new=False)
    assert r["after_their_own_button"] is None and r["counts"]["not_ready"] == 3


def test_the_words_blame_nobody(answers):
    r = answers([_row("late", 8)] * 3)
    words = " ".join([*r["counts"], *r["after_their_own_button"]["zones"], r["after_their_own_button"]["meaning"]]).lower()
    assert "nothing" not in words and "didn't" not in words
