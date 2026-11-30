from ..db import rows, one
from ..util import loads


def _has_table():
    # snapshots before schema 1.4 have no reports table
    return bool(rows("select 1 as x from sqlite_master where type='table' and name='reports'"))


def all_(player_id=None):
    if not _has_table():
        return []
    r = rows("select report_id, written_at, title, summary, players_json from reports order by written_at desc, report_id")
    for x in r:
        x["players"] = loads(x.pop("players_json"), [])
    if player_id is not None:
        r = [x for x in r if any(p.get("player_id") == player_id for p in x["players"])]
    return r


def get(report_id):
    if not _has_table():
        return None
    r = one("select report_id, written_at, title, summary, players_json from reports where report_id=:i", i=report_id)
    if r:
        r["players"] = loads(r.pop("players_json"), [])
    return r


def html(report_id):
    if not _has_table():
        return None
    r = one("select html from reports where report_id=:i", i=report_id)
    return r["html"] if r else None
