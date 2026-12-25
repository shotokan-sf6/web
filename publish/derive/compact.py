"""Store the per-game and per-set counters compactly (T-237, 2026-12-25, schema 1.15).

game_stats (8.8 million rows) and set_stats (4.7 million) repeated the set key, replay ID, player, character and metric name as
text in every row and again in their indexes: about two thirds of a 2.7 GB snapshot. Here each player-game, player-set and metric
name is stored once, and a value row is two small numbers and the value, in key order. Views named game_stats and set_stats give
the same columns and rows, so queries read them as before; sf6.db keeps its plain tables."""
import itertools

TABLES = {   # view: (key columns, table of keys, table of values, the values' column pointing at the keys)
    "game_stats": (("set_key", "replay_id", "player_id", "character"), "stat_games", "stat_game_values", "gp"),
    "set_stats": (("set_key", "player_id"), "stat_sets", "stat_set_values", "sp"),
}
INDEXES = {"stat_games": (("replay_id", "player_id"), ("set_key", "player_id"), ("player_id", "character")),
           "stat_sets": (("set_key", "player_id"), ("player_id",))}
TEXT = "text"
TYPES = {"player_id": "integer"}


def build(con):
    """Replace the plain tables that exist with compact tables and views. Raises if a row is lost or a key repeats."""
    have = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
    views = [v for v in TABLES if v in have]
    # ids in the names' byte order, SQLite's own text order
    names = sorted({r[0] for v in views for r in con.execute(f"select distinct metric from {v}")}, key=lambda m: m.encode())
    ids = {m: i for i, m in enumerate(names, 1)}
    con.execute("create table stat_metrics (id integer primary key, metric text not null unique)")
    con.executemany("insert into stat_metrics values (?, ?)", [(i, m) for m, i in ids.items()])
    for v in views:
        cols, keys, values, ref = TABLES[v]
        n = con.execute(f"select count(*) from {v}").fetchone()[0]
        con.execute(f"create table {keys} (id integer primary key, {', '.join(f'{c} {TYPES.get(c, TEXT)}' for c in cols)})")
        con.execute(f"create table {values} ({ref} integer not null, metric integer not null, value real, primary key ({ref}, metric)) without rowid")
        seen = {}

        def packed():
            rows = con.execute(f"select {', '.join(cols)}, metric, value from {v} order by rowid")
            for key, group in itertools.groupby(rows, key=lambda r: tuple(r)[:-2]):
                i = seen.setdefault(key, len(seen) + 1)
                yield from sorted((i, ids[r[-2]], r[-1]) for r in group)
        con.executemany(f"insert into {values} values (?, ?, ?)", packed())
        con.executemany(f"insert into {keys} values (?{', ?' * len(cols)})", [(i, *k) for k, i in seen.items()])
        for ic in INDEXES[keys]:
            con.execute(f"create index ix_{keys}__{'_'.join(ic)} on {keys} ({', '.join(ic)})")
        con.execute(f"drop table {v}")
        con.execute(f"create view {v} as select {', '.join('k.' + c for c in cols)}, m.metric, x.value "
                    f"from {keys} k join {values} x on x.{ref} = k.id join stat_metrics m on m.id = x.metric")
        got = con.execute(f"select count(*) from {v}").fetchone()[0]
        if got != n:
            raise RuntimeError(f"{v}: {got} rows after compacting, {n} before")
