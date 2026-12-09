from fastapi import APIRouter
from .. import db
from ..util import wrap, loads
from ..queries import sets as Q

router = APIRouter(tags=["meta"])


@router.get("/meta")
def meta():
    m = {r["key"]: r["value"] for r in db.rows("select key, value from snapshot_meta")}
    # players = the Players page's list (player_profile: players with a published set), so Home and /players agree (2026-12-09)
    counts = {"players": db.one("select count(*) as n from player_profile")["n"]}
    counts |= {t: db.one(f"select count(*) as n from {t}")["n"] for t in ("sets", "games", "hits")}
    return wrap({"bands": loads(m.get("bands"), []), "jp_adjustment": m.get("jp_adjustment"), "counts": counts,
                 "recent_sets": Q.recent()})


@router.get("/glossary")
def glossary():
    """The site's Glossary page: the same text the MCP server serves (mcp_glossary.py), by topic (2026-12-04)."""
    from ..mcp_glossary import GLOSSARY
    return wrap([{"topic": k, "text": v} for k, v in GLOSSARY.items()])
