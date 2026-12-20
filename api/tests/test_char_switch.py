"""A mid-set character switch (tools T-152): made-up players 101 (Cammy) and 102 (Chun-Li in game 1, Elena in games 2-3).

The tools store each player's most-played character on the set (sets.opp_char = Elena) and every game's own character in
games. Publish counts the set on both of 102's characters, bands 102 by the Elena MR, and the per-game / matchup queries
count each game under the matchup it was played in."""
import json, os, sqlite3, subprocess, sys

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
KEY = "SWG1_SWG2_SWG3"


@pytest.fixture(scope="module")
def snap(tmp_path_factory):
    d = tmp_path_factory.mktemp("switch")
    src = d / "demo_source.db"
    subprocess.run([sys.executable, os.path.join(ROOT, "publish", "demo", "make_demo.py"), str(src)], check=True)
    con = sqlite3.connect(src)
    con.executemany("insert into players values (?,?,?,?,?)", [(101, None, "Switch_Subject", "2026-11-01", "2026-11-01"),
                                                                 (102, None, "Switch_Opp", "2026-11-01", "2026-11-01")])
    con.execute("insert into sets values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (KEY, "2026-11-20", 1, "FT2", "Quick", 101, 102, "Cammy", "Elena", 1, 2, 102, 1700, 0, None, None, "demo", None))
    for g, (a, b, ca, cb, ma, mb, w) in enumerate([(101, 102, "Cammy", "Chun-Li", 1700, 2000, 101), (102, 101, "Elena", "Cammy", 2200, 1700, 102),
                                                   (101, 102, "Cammy", "Elena", 1700, 2200, 102)], 1):
        con.execute("insert into games values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (f"SWG{g}", KEY, g, None, a, b, ca, cb, "Classic", "Classic", ma, mb, w, "2-0", "", None, None, None, f"{ma} MR", f"{mb} MR"))
    for pid in (101, 102):
        con.executemany("insert into set_stats values (?,?,?,?)", [(KEY, pid, "games", 3), (KEY, pid, "rounds", 6), (KEY, pid, "throws", 3)])
    con.commit(); con.close()
    subprocess.run([sys.executable, os.path.join(ROOT, "publish", "publish.py"), "--source", str(src), "--out", str(d / "data")],
                   check=True, capture_output=True)
    return d / "data" / "current.db"


@pytest.fixture
def api(snap, monkeypatch):
    sys.path.insert(0, os.path.join(ROOT, "api"))
    from app import settings
    monkeypatch.setattr(settings, "DB_PATH", str(snap))
    from app.queries import per_game, stats
    return per_game, stats


def test_player_set_bands_the_switcher_by_the_set_character_mr(snap):
    c = sqlite3.connect(snap)
    assert c.execute("select character, mr from player_set where set_key=? and player_id=102", (KEY,)).fetchone() == ("Elena", 2200)   # old: 2000 (game 1)


def test_player_character_counts_the_set_on_both_characters(snap):
    c = sqlite3.connect(snap)
    got = {ch: (s, g, w) for ch, s, g, w in c.execute("select character, sets, games, games_won from player_character where player_id=102")}
    assert got == {"Elena": (1, 2, 2), "Chun-Li": (1, 1, 0)}   # old: Chun-Li 0 sets


def test_player_profile_lists_both_characters(snap):
    c = sqlite3.connect(snap)
    chars = dict(json.loads(c.execute("select characters from player_profile where player_id=102").fetchone()[0]))
    assert chars == {"Elena": 1, "Chun-Li": 1}   # old: Elena only


def test_per_game_filters_by_each_games_characters(api):
    per_game, _ = api
    opp = {x["character"]: x["sets"] for x in per_game.opponent_characters(101)}
    assert opp == {"Elena": 1, "Chun-Li": 1}   # old: Elena only
    rec = per_game.per_game(101, opp_character="Chun-Li")["record"]
    assert (rec["sets"], rec["games_won"], rec["games_lost"]) == (1, 1, 0)   # old: None (no set listed Chun-Li)
    rec = per_game.per_game(101, opp_character="Elena")["record"]
    assert (rec["games_won"], rec["games_lost"]) == (0, 2)   # old: 1-2 (game 1 counted under Elena)


def test_character_matchup_counts_games_by_game_characters(api):
    _, stats = api
    m = stats.character_matchup("Chun-Li", "Cammy")
    assert (m["games_won_by_a"], m["games_won_by_b"], m["sets"], m["sets_with_switch"]) == (0, 1, 0, 1)   # old: "no reviewed sets"
    m = stats.character_matchup("Elena", "Cammy")
    assert (m["games_won_by_a"], m["games_won_by_b"], m["sets"]) == (2, 0, 1)   # old: 2-1 (game 1 counted as Elena's)
