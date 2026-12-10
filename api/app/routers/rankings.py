"""Buckler rankings (2026-12-09): the Master ranking's top players overall (one row per player, their highest-MR character) and
the top players of each character. The data isn't in the snapshot: a job on the publishing machine (every 12 hours) pulls it from Buckler
(tools/batch/buckler_ranking.py --slim) and drops rankings.json next to current.db (docs/pages/rankings.md). Players already on the
site are linked by CFN ID through the current snapshot."""
import json, os, threading
from fastapi import APIRouter, HTTPException
from .. import settings
from ..db import rows
from ..util import wrap
from ..queries.players import flags_by_player

router = APIRouter(prefix="/rankings", tags=["rankings"])

_lock = threading.Lock()
_cache = {"key": None, "data": None}


def path():
    return settings.RANKINGS_PATH or os.path.join(os.path.dirname(settings.DB_PATH), "rankings.json")


def load():
    """The rankings file, reread when it changes (the pull job replaces it with an atomic mv). None when there isn't one."""
    p = path()
    try:
        st = os.stat(p)
    except OSError:
        return None
    key = (st.st_mtime_ns, st.st_size)
    with _lock:
        if _cache["key"] != key:
            with open(p, encoding="utf-8") as f:
                _cache.update(key=key, data=json.load(f))
        return _cache["data"]


def _players():
    """{cfn_id: (player_id, flags)} from the snapshot; empty on an anonymized build (no CFN IDs)."""
    try:
        ids = {str(r["cfn_id"]): r["player_id"] for r in rows("select player_id, cfn_id from player_profile where cfn_id is not null and cfn_id <> ''")}
    except Exception:
        return {}
    fl = flags_by_player()
    return {cfn: (pid, fl.get(pid, [])) for cfn, pid in ids.items()}


def _row(r, known):
    out = {k: r.get(k) for k in ("rank", "na_rank", "cfn_id", "name", "character", "character_id", "mr")}
    pid, flags = known.get(str(r.get("cfn_id") or ""), (None, []))
    out.update(player_id=pid, flags=flags)
    return out


@router.get("")
def rankings():
    d = load()
    if not d:
        raise HTTPException(404, "no rankings yet: the Buckler pull hasn't run on this server")
    known = _players()
    # per character, "rank" is Buckler's worldwide MR rank of that row; "place" is the place on the character's own list
    def chars_of(per):
        out = [{"id": cid, "name": (L[0].get("character") if L else cid), "rows": [dict(_row(r, known), place=i + 1) for i, r in enumerate(L)]}
               for cid, L in (per or {}).items()]
        out.sort(key=lambda c: (c["name"] or "").lower())
        return out
    overall = [_row(r, known) for r in d.get("overall") or []]
    # North America (2026-12-09): the same two lists filtered to North American players; na_rank is the place in North America
    na_overall = [_row(r, known) for r in d.get("na_overall") or []]
    return wrap({"pulled_at": d.get("pulled_at"), "overall": overall, "characters": chars_of(d.get("per_character")),
                 "on_site": sum(1 for r in overall if r["player_id"]),
                 "na_overall": na_overall, "na_characters": chars_of(d.get("na_per_character")),
                 "na_on_site": sum(1 for r in na_overall if r["player_id"])})
