"""Archetypes: player archetypes (pooled per player + character, 10+ sets, v2 2026-12-08) and how the four set styles
(Aggressive, Balanced, Defensive, Fundamentalist; set styles keep the name Fundamentalist, Sean 2026-12-03, while the
player archetype is Footsies Enjoyer; hand-written reads labelled Footsies Enjoyer count as Fundamentalist) are spread, how they do,
and how they do against each other (docs/pages/archetype-predictions.md). The unit is a player-set with a read.
A band filter keeps player-sets whose player was in that MR band at the set; in the head-to-head table the filter
applies to the row player."""
from collections import defaultdict, Counter
from statistics import mean
from ..db import rows
from .traits import HIGH_END
from .mr_bands import context_ok

MAIN = ["Aggressive", "Balanced", "Defensive", "Fundamentalist"]
OLD = {"Footsies Enjoyer": "Fundamentalist"}   # hand-written reads and snapshots from 2026-12-03 used the player-archetype name
# player archetypes in display order (tools/player_archetype.py)
PLAYER_ARCH = ["Rushdown", "Observer", "Counter-puncher", "Wall", "Maniac", "Footsies Enjoyer", "Space controller", "Zoner", "Grappler", "Throw-heavy", "Balanced"]
# hand-written (Full review) leans use free words; map the common ones onto the generated tags so they count together
_SYN = {"throws": "throw-heavy", "throw loop": "throw-heavy", "throws and shimmies": "throw-heavy", "anti-airs": "anti-airs a lot",
        "raw drive rush": "Drive Rush pressure", "drive rush": "Drive Rush pressure", "counter-pokes": "counter-pokes and punishes"}


def _tag(x):
    x = x.strip()
    return _SYN.get(x.lower(), x)


def _arch(a):
    """The set style a read starts with ("Aggressive / pressure", "Fundamentalist, lean ..."), or None."""
    a = (a or "").strip()
    for old, new in OLD.items():
        if a.startswith(old): a = new + a[len(old):]
    return next((m for m in MAIN if a.startswith(m)), None)


def player_archetypes():
    """Player archetypes (10+ sets on one character): per archetype the players, their sets and record. Empty before snapshot 1.6."""
    try:
        r = rows("""select pa.player_id, p.name, pa.character, pa.archetype, pa.computed, pa.secondary, pa.sets, pa.sets_won, pa.sets_decided,
                           pa.evidence, pa.override_reason from player_archetype pa join players p using (player_id) order by pa.sets desc""")
    except Exception:
        return []
    out = []
    for a in PLAYER_ARCH:
        xs = [x for x in r if x["archetype"] == a]
        w = sum(x["sets_won"] or 0 for x in xs); d = sum(x["sets_decided"] or 0 for x in xs)
        out.append({"archetype": a, "pools": len(xs), "sets": sum(x["sets"] for x in xs), "won": w, "decided": d,
                    "win_pct": round(100 * w / d) if d else None, "players": xs})
    return out


def archetypes(band=None, context="all"):
    """context: 'ranked', 'other' (casual, custom room, local, tournament, unknown) or 'all'."""
    band = None if band in (None, "", "all") else band
    ps = rows("""select ps.set_key, ps.player_id, ps.opp_id, ps.band, ps.archetype, ps.lean, ps.opp_archetype, ps.won, ps.character, ps.context
                 from player_set ps""")
    ps = [p for p in ps if context_ok(p["context"], context)]
    sel = [p for p in ps if _arch(p["archetype"]) and (band is None or p["band"] == band)]
    by = defaultdict(list)
    for p in sel:
        by[_arch(p["archetype"])].append(p)
    tot = len(sel)
    spec = defaultdict(lambda: defaultdict(list))
    keys = {(p["set_key"], p["player_id"]): _arch(p["archetype"]) for p in sel}
    for r in rows("select set_key, player_id, axis, score from spectra"):
        a = keys.get((r["set_key"], r["player_id"]))
        if a and r["score"] is not None:
            spec[a][r["axis"]].append(r["score"])
    summary = []
    for a in MAIN:
        xs = by.get(a, [])
        dec = [p for p in xs if p["won"] is not None]
        chars = Counter(c.strip() for p in xs if p["character"] for c in p["character"].split(" / "))   # a swap set counts for each character
        # count each lean tag ("Drive Rush pressure, stays grounded" counts both); "no strong lean" is left out
        leans = Counter(_tag(x) for p in xs if p["lean"] for x in p["lean"].split(", ") if x.strip() and x.strip() != "no strong lean")
        summary.append({
            "archetype": a, "player_sets": len(xs), "share_pct": round(100 * len(xs) / tot) if tot else None,
            "decided": len(dec), "won": sum(1 for p in dec if p["won"]), "win_pct": round(100 * sum(1 for p in dec if p["won"]) / len(dec)) if dec else None,
            "players": len({p["player_id"] for p in xs}),
            "top_characters": [{"character": c, "n": n} for c, n in chars.most_common(5)],
            "top_leans": [{"lean": l, "n": n} for l, n in leans.most_common(4)],
            "spectra": [{"axis": ax, "high_end": HIGH_END[ax], "mean": round(mean(spec[a][ax]), 2) if spec[a][ax] else None, "n": len(spec[a][ax])}
                        for ax in HIGH_END],
        })
    vs = defaultdict(lambda: [0, 0])
    for p in sel:
        a, b = _arch(p["archetype"]), _arch(p["opp_archetype"])
        if b and p["won"] is not None:
            vs[(a, b)][1] += 1
            vs[(a, b)][0] += 1 if p["won"] else 0
    matrix = [{"archetype": a, "opp_archetype": b, "sets": v[1], "won": v[0], "win_pct": round(100 * v[0] / v[1]) if v[1] else None}
              for (a, b), v in sorted(vs.items())]
    return {"band": band or "all", "context": context or "all", "player_sets": tot, "summary": summary, "matrix": matrix,
            "player_archetypes": player_archetypes()}
