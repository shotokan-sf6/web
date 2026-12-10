"""Buckler rankings (2026-12-09): the Master ranking's top players overall (one row per player, their highest-MR character) and
the top players of each character. The data isn't in the snapshot: an hourly job on the publishing machine pulls it from Buckler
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
    """The rankings file, reread when it changes (the hourly job replaces it with an atomic mv). None when there isn't one."""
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
    out = {k: r.get(k) for k in ("rank", "cfn_id", "name", "character", "character_id", "mr")}
    pid, flags = known.get(str(r.get("cfn_id") or ""), (None, []))
    out.update(player_id=pid, flags=flags)
    return out


@router.get("")
def rankings():
    d = load()
    if not d:
        raise HTTPException(404, "no rankings yet: the hourly Buckler pull hasn't run on this server")
    known = _players()
    # per character, "rank" is Buckler's overall MR rank of that row; "place" is the place on the character's own list
    chars = [{"id": cid, "name": (L[0].get("character") if L else cid), "rows": [dict(_row(r, known), place=i + 1) for i, r in enumerate(L)]}
             for cid, L in (d.get("per_character") or {}).items()]
    chars.sort(key=lambda c: (c["name"] or "").lower())
    overall = [_row(r, known) for r in d.get("overall") or []]
    return wrap({"pulled_at": d.get("pulled_at"), "overall": overall, "characters": chars,
                 "on_site": sum(1 for r in overall if r["player_id"])})
