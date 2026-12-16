"""The capture queue (2026-12-15): replays still to record, from the tools' sf6.db `capture_queue` (tools shotokan/intake/wanted.py,
`cli.py wanted`). publish.py copies it with an allowlist of columns (no IDs-file comment, no recorder errors) and leaves lists
for local-only material out. A snapshot as of the last publish: the recorder on the publishing PC keeps changing the live table.
Read by the MCP tool capture_queue only; no site page shows it."""
from ..db import rows
from ..util import paginate

STATUSES = ("wanted", "recorded", "failed", "expired", "dropped")
PER_PAGE = 100


def _has_table():
    return bool(rows("select 1 as x from sqlite_master where type='table' and name='capture_queue'"))


def _player_ids():
    """{lower(name): player_id} for players with a unique name (current or past), to link a list's player to the site."""
    seen = {}
    for r in rows("select player_id, name from players union select player_id, name from player_names"):
        k = (r["name"] or "").lower()
        if k: seen.setdefault(k, set()).add(r["player_id"])
    return {k: next(iter(v)) for k, v in seen.items() if len(v) == 1}


def _cfn_names(cfn):
    """Every name (current and past) of the player with this CFN ID."""
    return {(r["name"] or "").lower() for r in rows("""select name from players where cfn_id=:c
                                                        union select n.name from player_names n join players p using (player_id) where p.cfn_id=:c""", c=cfn)}


def queue(status="wanted", player=None, list_name=None, page=1):
    if not _has_table():
        return {"note": "this snapshot has no capture queue (published before 2026-12-15)"}
    status = (status or "all").strip().lower()
    if status not in STATUSES + ("all", "open"):
        return {"error": f"status must be one of {list(STATUSES)}, 'open' (wanted + failed) or 'all'"}
    want = set(STATUSES) if status == "all" else {"wanted", "failed"} if status == "open" else {status}
    ids = _player_ids()
    lists = rows("""select list, max(player) as player, min(priority) as priority, count(*) as total,
                           sum(status='wanted') as wanted, sum(status='recorded') as recorded, sum(status='failed') as failed,
                           sum(status='expired') as expired, sum(status='dropped') as dropped,
                           min(case when status in ('wanted','failed') then uploaded_at end) as oldest_wanted,
                           min(added_at) as added_at, max(updated_at) as updated_at
                    from capture_queue group by list order by min(priority), list""")
    if player:
        q = player.strip().lower()
        names = _cfn_names(q) if q.isdigit() else set()
        lists = [l for l in lists if (l["player"] or "").lower() in names or (not q.isdigit() and q in (l["player"] or "").lower())]
    if list_name:
        lists = [l for l in lists if list_name.strip().lower() in (l["list"] or "").lower()]
    for l in lists:
        l["player_id"] = ids.get((l["player"] or "").lower())
    shown = [l for l in lists if any(l[s] for s in want)]
    out = {"status": status, "lists": shown,
           "totals": {s: sum(l[s] or 0 for l in shown) for s in ("total",) + STATUSES},
           "note": "As of the last publish (snapshot.built_at), not live: recording since then isn't shown. priority: lower is "
                   "recorded sooner. oldest_wanted: the earliest Buckler upload time still wanted or failed (replays stay "
                   "playable by ID only until the next game patch). Give list_name to get one list's replay IDs."}
    if list_name:
        if len(shown) != 1:
            out["note"] = (f"{len(shown)} lists match '{list_name}'" + (" with that status" if lists else "") +
                           ": give more of the list name for its replay IDs. " + out["note"])
            return out
        lst = shown[0]["list"]
        ph = ",".join(f":s{i}" for i in range(len(want)))
        reps = rows(f"""select q.replay_id, q.pos, q.uploaded_at, q.battle_type, q.priority, q.status, q.attempts, q.added_at, q.updated_at,
                               g.set_key, g.game_no
                        from capture_queue q left join games g on g.replay_id = q.replay_id
                        where q.list = :lst and q.status in ({ph}) order by q.pos""", lst=lst, **{f"s{i}": s for i, s in enumerate(sorted(want))})
        page_rows, pg = paginate(reps, page, PER_PAGE)
        out.update(list=lst, replays=page_rows, **pg)
    return out
