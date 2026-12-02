"""Characters: combo sheets per character (efficient routes by starter, side-switch utility, lethal routes by Drive budget)."""
from fastapi import APIRouter, HTTPException
from ..util import wrap
from ..queries import combos as Q

router = APIRouter(prefix="/characters", tags=["characters"])


@router.get("")
def characters():
    """Every character with a combo sheet: combos counted, common starters, route rows."""
    return wrap(Q.all_())


@router.get("/{slug}")
def character(slug: str):
    d = Q.get(slug)
    if not d:
        raise HTTPException(404, "no combo sheet for that character")
    return wrap(d)
