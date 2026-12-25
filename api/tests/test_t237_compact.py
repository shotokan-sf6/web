"""T-237 (2026-12-25): the stats views give the plain tables' rows back, set_stats_for reads the compact tables the way the view
does, and a warm run reads the counters once."""
import os, sqlite3, sys
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "publish"))

GAME = [("B", "r2", 2, "Ken", "zeta", 1.5), ("B", "r2", 2, "Ken", "games", 1.0), ("A", "r1", 1, "Ryu", "games", 1.0), ("A", "r1", 1, None, "é", None)]
SET = [("B", 2, "taken_share: x", 0.25), ("A", 1, "games", 3.0), ("B", 2, "games", 2.0)]


def _plain(game=True):
    con = sqlite3.connect(":memory:")
    if game:
        con.execute("create table game_stats (set_key text, replay_id text, player_id integer, character text, metric text, value real)")
        con.executemany("insert into game_stats values (?,?,?,?,?,?)", GAME)
    con.execute("create table set_stats (set_key text, player_id integer, metric text, value real)")
    con.executemany("insert into set_stats values (?,?,?,?)", SET)
    return con


def test_views_give_the_same_rows():
    from derive import compact
    con = _plain(); compact.build(con)
    assert sorted(con.execute("select * from game_stats"), key=repr) == sorted(GAME, key=repr)
    assert sorted(con.execute("select * from set_stats"), key=repr) == sorted(SET, key=repr)
    assert {r[0] for r in con.execute("select name from sqlite_master where type='view'")} == {"game_stats", "set_stats"}


def test_a_source_without_game_stats_still_builds():
    from derive import compact
    con = _plain(game=False); compact.build(con)
    assert con.execute("select count(*) from set_stats").fetchone()[0] == len(SET)
    assert not con.execute("select 1 from sqlite_master where name='game_stats'").fetchone()


def test_a_repeated_row_stops_the_build():
    from derive import compact
    con = _plain(); con.execute("insert into set_stats values ('A', 1, 'games', 4.0)")
    with pytest.raises(sqlite3.IntegrityError):
        compact.build(con)


@pytest.mark.parametrize("one_player", (False, True))
def test_set_stats_for_matches_the_view(client, one_player):
    from app.db import rows
    from app.queries.traits import set_stats_for
    pid = rows("select player_id from set_stats limit 1")[0]["player_id"] if one_player else None
    all_ = [r for r in rows("select * from set_stats") if pid in (None, r["player_id"])]
    asked = {"games", "rounds", "throws", "no such metric"}
    present, st, flagged = set_stats_for(asked, "taken_share: ", pid)
    key = lambda r: (r["set_key"], r["player_id"])
    want = {}
    for r in all_:
        if r["metric"] in asked:
            want.setdefault(key(r), {})[r["metric"]] = r["value"] or 0
    assert all_ and dict(st) == want and present == {key(r) for r in all_}
    assert flagged == {key(r) for r in all_ if r["metric"].startswith("taken_share: ")}


def test_a_warm_run_shares_its_reads(client, monkeypatch):
    from app import cache
    n = []
    read = lambda: n.append(1) or len(n)
    monkeypatch.setattr(cache, "_WARM", [(1, "a", lambda: cache.shared("k", read)), (2, "b", lambda: cache.shared("k", read))])
    assert set(cache.warm()) == {"a", "b"} and len(n) == 1
    cache.shared("k", read); cache.shared("k", read)   # outside a warm run nothing is kept
    assert len(n) == 3
