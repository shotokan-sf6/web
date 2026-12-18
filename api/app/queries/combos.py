"""Characters: per-character combo sheets (tools/character_combos.py, copied into the snapshot as character_combos).
Empty when the snapshot has no such table (older snapshots, or a source without it)."""
from ..db import rows, one
from ..util import loads


def _has_table():
    return bool(rows("select 1 as x from sqlite_master where type='table' and name='character_combos'"))


def _sets_by_char():
    """{character: sets it was played in (either player, a mirror counted once)} from the snapshot's games (T-131: the
    Characters picker shows it)."""
    try:
        return {r["c"]: r["n"] for r in rows("""select c, count(distinct set_key) as n from
                (select set_key, p1_char as c from games union all select set_key, p2_char as c from games)
                where c is not null group by c""")}
    except Exception:
        return {}


def all_():
    if not _has_table():
        return []
    out = []
    sets = _sets_by_char()
    for r in rows("select char, slug, built_at, combos, data from character_combos order by char"):
        d = loads(r.pop("data"), {}) or {}
        r["sets"] = sets.get(r["char"], 0)
        r["starters"] = len(d.get("starters", []))
        r["efficient_routes"] = sum(len(g) for p in (d.get("efficient") or {}).values() for g in p.values())
        r["lethal_routes"] = sum(len(c.get("entries") or []) for p in (d.get("lethal") or {}).values() for c in p)
        out.append(r)
    return out


def get(slug):
    if not _has_table():
        return None
    r = one("select char, slug, built_at, combos, data from character_combos where slug=:s", s=slug)
    if not r:
        return None
    d = loads(r.pop("data"), {}) or {}
    d.update(r)
    return d
