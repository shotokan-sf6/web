"""player_archetype (2026-12-03; v2 2026-12-08): one archetype per player per character, pooled over 10+ sets.

Copied from sf6.db's player_archetypes (tools/player_archetype.py: every behaviour measured against the character's
own average and the MR band's, scored against each archetype's signature) with the reviewer's call from player_archetype_override
applied: `archetype` is what the site shows, `computed` what the numbers said. Snapshots of sf6.db without those
tables give an empty table."""


def _has(con, table):
    return bool(con.execute("select 1 from sqlite_master where type='table' and name=?", (table,)).fetchone())


def build(con, cfg):
    if not _has(con, "player_archetypes"):
        return 0
    ov = {}
    if _has(con, "player_archetype_override"):
        ov = {(p, c): (a, r) for p, c, a, r in con.execute("select player_id, character, archetype, reason from player_archetype_override")}
    n = 0
    for r in con.execute("""select player_id, character, archetype, secondary, score, sets, sets_won, sets_decided, evidence, computed_at
                            from player_archetypes""").fetchall():
        p, ch, arch, sec, sc, sets, w, dec, ev, at = r
        o = ov.get((p, ch))
        con.execute("insert into player_archetype values (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (p, ch, o[0] if o else arch, arch, None if o else sec, sc, sets, w, dec, ev, o[1] if o else None, at))
        n += 1
    return n
