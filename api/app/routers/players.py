from fastapi import APIRouter, Query
from ..util import wrap, not_found, paginate, loads, PER_PAGE
from ..queries import players as Q, confirms as HC
from ..db import meta_value

router = APIRouter(tags=["players"])


@router.get("/search")
def search(q: str = Query(..., min_length=1), limit: int = Query(20, le=50)):
    return wrap(Q.search(q, limit))


@router.get("/players")
def players():
    r = Q.list_all()
    fl = Q.flags_by_player()
    for p in r:
        p["characters"] = loads(p["characters"], [])
        p["flags"] = fl.get(p["player_id"], [])
    return wrap(r)


@router.get("/players/{pid}")
def profile(pid: int):
    p = Q.profile(pid)
    return wrap(p) if p else not_found("player")


@router.get("/players/{pid}/archetypes")
def archetypes(pid: int):
    if not Q.profile(pid):
        not_found("player")
    return wrap(Q.archetypes(pid))


@router.get("/players/{pid}/mr")
def mr(pid: int, date_from: str | None = None, date_to: str | None = None, character: str | None = None):
    """MR over time (reviewed ranked games). `characters` lists every character with MR points, in first-played order,
    so colours stay fixed when a filter narrows the points; `phases` are the ranked phase start dates from the publish config."""
    if not Q.profile(pid):
        not_found("player")
    pts, chars = Q.mr_history(pid, date_from=date_from, date_to=date_to, character=character)
    phases = loads(meta_value("phases"), [])
    return wrap(pts, characters=chars, phases=phases)


@router.get("/players/{pid}/hit-confirms")
def hit_confirms(pid: int):
    """Per character: how often the player follows up when the button hit and when it was blocked (cancels, Drive Rush cancels,
    light strings, links), over every reviewed game that marks its punish counters; numbers from 25 hits and 25 blocks. `since`:
    the first day of those captures."""
    from ..db import one
    if not one("select 1 from players where player_id=:p", p=pid):   # cheap check, as per_game()
        not_found("player")
    return wrap(HC.player(pid), since=HC.SINCE)


@router.get("/players/{pid}/winrates")
def winrates(pid: int, context: str | None = None):
    """Game win rates per character played: by the opponent's MR (100-point bands, games where the opponent had an MR)
    and by opponent character. `context=ranked` keeps ranked sets only."""
    if not Q.profile(pid):
        not_found("player")
    return wrap(Q.win_rates(pid, context=context))


@router.get("/players/{pid}/sets")
def sets(pid: int, opponent: int | None = None, character: str | None = None, result: str | None = None, review: str | None = None,
         context: str | None = None, band: str | None = None, date_from: str | None = None, date_to: str | None = None,
         page: int = 1, per_page: int = PER_PAGE):
    if not Q.profile(pid):
        not_found("player")
    r = Q.sets(pid, opponent=opponent, character=character, result=result, review=review, context=context, band=band,
               date_from=date_from, date_to=date_to)
    totals = {"sets": len(r), "won": sum(x["won"] or 0 for x in r), "lost": sum(1 for x in r if x["won"] == 0), "games_won": sum(x["games_won"] or 0 for x in r),
              "games_lost": sum(x["games_lost"] or 0 for x in r)}
    data, pg = paginate(r, page, per_page)
    return wrap(data, totals=totals, page=pg)


@router.get("/players/{pid}/per-game")
def per_game(pid: int, character: str | None = None, opp_character: str | None = None, window: str = "all", stats: int = 1):
    """Per game average, damage taken by situation and record over the player's sets on `character` (optional) against
    `opp_character` (optional), computed live (2026-12-12). window: all, recent10 or last7. `opponents` lists the
    characters faced on `character`, for the page's "vs" picker; `stats=0` returns only that list."""
    from ..db import one
    if not one("select 1 from players where player_id=:p", p=pid):   # cheap check: profile() builds the whole page
        not_found("player")
    from ..queries import per_game as PGQ
    if window not in PGQ.WINDOWS:
        window = "all"
    return wrap(PGQ.per_game(pid, character, opp_character, window) if stats else None, opponents=PGQ.opponent_characters(pid, character),
                character=character, opp_character=opp_character, window=window)


@router.get("/players/{pid}/tendencies")
def tendencies(pid: int, character: str | None = None, context: str | None = None):
    """Round openers (first button of each round, the player's and opponents') and the strength mix of each special by
    situation (2026-12-09). `character` narrows both and adds the character-wide strength mix; `context=ranked` keeps ranked sets."""
    if not Q.profile(pid):
        not_found("player")
    from ..queries import stats as ST
    sets = ST.select_sets(pid, character, None, None, context)
    return wrap({"sets": len(sets), "character": character, "openers": ST.round_openers(pid, sets),
                 "special_strengths": ST.special_strengths(pid, sets, character)})
