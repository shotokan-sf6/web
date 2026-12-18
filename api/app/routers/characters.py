"""Characters: combo sheets per character (efficient routes by starter, side-switch utility, lethal routes by Drive budget), and
the measured moves page (schema 1.12, T-114: the move property reference from the captures)."""
from fastapi import APIRouter, HTTPException
from ..util import wrap
from ..queries import combos as Q, stats as ST

router = APIRouter(prefix="/characters", tags=["characters"])


@router.get("")
def characters():
    """Every character with a combo sheet: sets played (the Characters picker, T-131), combos counted, common starters, route rows."""
    return wrap(Q.all_())


@router.get("/{slug}")
def character(slug: str):
    d = Q.get(slug)
    if not d:
        raise HTTPException(404, "no combo sheet for that character")
    return wrap(d)


@router.get("/{slug}/moves")
def character_moves(slug: str):
    """The character's moves as SHOTOKAN measured them from the captures (newest patch): input, label, startup, total,
    advantage, damage, gauges, knockdown advantage, reach, with sample counts and the few / carried / changed marks."""
    d = ST.moves_page(slug)
    if not d:
        raise HTTPException(404, "no measured moves for that character")
    return wrap(d)
