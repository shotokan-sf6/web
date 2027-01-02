"""Pooled stats for the MCP server (2026-12-03): the numbers behind the coaching reports, for any player and window.

Every function selects a player's sets (player_set: character, dates, context, opponent character, last N), then pools
the snapshot's per-set tables over them. Rates are per round unless named `_pct` / `_rate`. Opponent numbers (`opp_...`)
come from the same sets, so they describe what the player faced. Sample sizes come with every result; small windows are
hints, not trends."""
import math
from collections import Counter, defaultdict
from statistics import mean, median, pstdev
from ..db import rows, one
from . import confirms

# Every set_stats metric comes from the registry (snapshot metric_defs, app/metrics.py; Rule 3, 2026-12-13): counts per round,
# rates 100 x sum(num) / sum(den), ratios sum(num) / sum(den), each under its key and its aliases. `<counter>_n` gives the
# sample (the denominators and base counters). Resource numbers (Drive, super) come from the resources table below.


def _registry():
    """[(key, aliases, kind, num, den, per, definition)] for the metrics computed from set_stats (per: a count's scaling, 'round' /
    'game' / 'set'; T-181: it was dropped, so the per-game counts came out per round. The definition is for the kind 'gap' and the
    min_n floor, T-313)."""
    from .. import metrics as MD
    seen, out = set(), []
    for k, d in MD.defs().items():
        if d["key"] != k or k in seen: continue
        seen.add(k)
        if d["kind"] in ("count", "rate", "ratio", "gap", "base") and d.get("num"):
            out.append((k, [a.strip() for a in (d.get("aliases") or "").split(",") if a.strip()], d["kind"], d["num"], d.get("den"), d.get("per"), d))
    return out


def _in(prefix, vals):
    """'(:p0,:p1,...)' and its params, for an IN list."""
    vals = list(vals)
    return "(" + ",".join(f":{prefix}{i}" for i in range(len(vals))) + ")" if vals else "(NULL)", {f"{prefix}{i}": v for i, v in enumerate(vals)}


def select_sets(pid, character=None, date_from=None, date_to=None, context=None, opp_character=None, last_n=None, result=None, before_last_n=False):
    """A player's sets, oldest first: [{set_key, played_date, won, character, opp_character, opp_id, mr, band, context}].
    character matches either side of a swap set ("Cammy / Mai"). last_n keeps the newest N (or, with before_last_n, all but them)."""
    r = rows("""select set_key, played_date, won, character, opp_character, opp_id, mr, band, context, games_won, games_lost
                from player_set where player_id=:p order by played_date, set_key""", p=pid)
    if character: r = [x for x in r if character.lower() in [c.strip().lower() for c in (x["character"] or "").split("/")]]
    if opp_character: r = [x for x in r if opp_character.lower() in [c.strip().lower() for c in (x["opp_character"] or "").split("/")]]
    if date_from: r = [x for x in r if (x["played_date"] or "") >= date_from]
    if date_to: r = [x for x in r if (x["played_date"] or "") <= date_to]
    if context == "ranked": r = [x for x in r if x["context"] == "ranked"]
    elif context == "other": r = [x for x in r if x["context"] != "ranked"]
    if result == "won": r = [x for x in r if x["won"] == 1]
    elif result == "lost": r = [x for x in r if x["won"] == 0]
    if last_n:
        r = r[:-last_n] if before_last_n else r[-last_n:]
    return r


def _rounds(keys):
    q, p = _in("k", keys)
    out = Counter()
    for x in rows(f"select set_key, round_winners from games where set_key in {q}", **p):
        out[x["set_key"]] += len([w for w in (x["round_winners"] or "").split(",") if w.strip()])
    return out


def _stats(pairs):
    """{(set_key, player_id): Counter(metric: value)} for the given pairs."""
    out = defaultdict(Counter)
    if not pairs: return out
    keys = {k for k, _ in pairs}; pids = {p for _, p in pairs}
    qk, pk = _in("k", keys); qp, pp = _in("p", pids)
    for x in rows(f"select set_key, player_id, metric, value from set_stats where set_key in {qk} and player_id in {qp}", **pk, **pp):
        if (x["set_key"], x["player_id"]) in pairs: out[(x["set_key"], x["player_id"])][x["metric"]] += x["value"] or 0
    return out


def _resources(pairs):
    out = defaultdict(Counter)
    if not pairs: return out
    keys = {k for k, _ in pairs}; pids = {p for _, p in pairs}
    qk, pk = _in("k", keys); qp, pp = _in("p", pids)
    for x in rows(f"""select set_key, player_id, drive_rush, drive_parry, drive_impact, drive_reversal, od_specials, drive_total, super_bars,
                             supers, burnouts, super_end, gain_hit, gain_block, loss_block, loss_hit, drive_rush_cancel
                      from resources where set_key in {qk} and player_id in {qp}""", **pk, **pp):
        if (x["set_key"], x["player_id"]) in pairs:
            c = out[(x["set_key"], x["player_id"])]
            for k, v in x.items():
                if k not in ("set_key", "player_id") and isinstance(v, (int, float)): c[k] += v   # some older rows hold text
    return out


# Internal metrics (T-158 block punishes at range, T-159 / T-160 unsafe moves at range and lights thrown, T-157 corner carry
# flags): kept in the registry, left out of the pooled outputs the pages and the MCP (player_stats, compare, group_stats)
# show. Since T-181 (2026-12-22) the list is the snapshot's metric_defs.internal flag (tools metrics.INTERNAL), not a copy here.
def internal():
    from .. import metrics as MD
    return MD.internal()


def _metrics(s, res, R, games, sets=1):
    """The pooled metric dict from summed set_stats (s) and resources (res) over R rounds, `games` games and `sets` sets
    (internal metrics left out). Counts per round, per game or per set as the registry's `per` says; rates to 1 decimal,
    ratios to 2 (T-181: they were rounded to integers, which flattened small ratios such as seconds per install)."""
    from .. import metrics as MD
    d = lambda a, b: round(a / b, 3) if b else None
    m = {}
    reg = _registry()
    hide = internal()
    if not reg:   # a snapshot without metric_defs (older builds, the demo): every counter per round, no rates
        reg = [(k, [], "count", k, None) for k in s if ":" not in k]
    for key, aliases, kind, num, den, *rest in reg:
        if key in hide: continue
        per = (rest[0] if rest else None) or "round"
        full = rest[1] if len(rest) > 1 else {}
        if kind == "base": m[f"{num}_n"] = int(s[num]); continue   # base counters: the sample only
        if kind == "count":   # a count with den: per round of that base (T-61, 2026-12-16); else per round / game / set
            v = d(s[num], s[den] if den else {"round": R, "game": games, "set": sets}.get(per, R)); m[f"{num}_n"] = int(s[num])
        elif kind == "gap" or full.get("min_n"):   # two rates, or a floor on the sample: the registry's own rule (T-313)
            v = MD.value(full, s); v = None if v is None else round(v, 2 if kind == "ratio" else 1)
        elif kind == "rate": v = round(100 * s[num] / s[den], 1) if s[den] else None
        else: v = round(s[num] / s[den], 2) if s[den] else None
        for k in [key] + aliases: m.setdefault(k, v)
        for x in (den, full.get("den2")):
            if x: m[f"{x}_n"] = int(s[x])
    # resource splits the registry doesn't have yet (Drive Rush, Drive Impact, Drive Parry bars, Drive lost to hits); the
    # registry's drive_bars_spent / od_bars / super_bars_spent / drive_lost_blocking come from the stored counters (T-181)
    m["drive_rush_bars"] = d(res["drive_rush"], R)
    m["drive_impact_bars"] = d(res["drive_impact"], R); m["drive_parry_bars"] = d(res["drive_parry"], R)
    m["drive_lost_to_hits"] = d(res["loss_hit"], R)
    return m


def _taken_lens(s):
    tot = sum(v for k, v in s.items() if k.startswith("taken_dmg: ") and not k.endswith("Unclear / super")) or 0
    return [{"lens": k.split(": ", 1)[1], "damage": int(v), "share_pct": round(100 * v / tot, 1)}
            for k, v in sorted(s.items(), key=lambda x: -x[1]) if k.startswith("taken_dmg: ") and tot and v][:8]


def pool(pid, sets):
    """Pooled metrics for a player over the given sets, plus the opponents' over the same sets."""
    if not sets:
        return {"sets": 0, "note": "no sets match"}
    keys = [x["set_key"] for x in sets]
    rounds = _rounds(keys)
    mine = {(k, pid) for k in keys}; opp = {(x["set_key"], x["opp_id"]) for x in sets}
    st = _stats(mine | opp); rs = _resources(mine | opp)
    S, O, RS, RO = Counter(), Counter(), Counter(), Counter()
    for x in sets:
        S.update(st[(x["set_key"], pid)]); RS.update(rs[(x["set_key"], pid)])
        O.update(st[(x["set_key"], x["opp_id"])]); RO.update(rs[(x["set_key"], x["opp_id"])])
    R = sum(rounds[k] for k in keys) or 1
    games = sum((x["games_won"] or 0) + (x["games_lost"] or 0) for x in sets) or 1
    me, op = _metrics(S, RS, R, games, len(sets)), _metrics(O, RO, R, games, len(sets))   # press_share_pct: the registry's press_share (T-181)
    dec = [x for x in sets if x["won"] is not None]
    mrs = [x["mr"] for x in sets if x["mr"]]
    return {"sets": len(sets), "games": games, "rounds": R, "sets_won": sum(1 for x in dec if x["won"]), "sets_lost": sum(1 for x in dec if not x["won"]),
            "first": sets[0]["played_date"], "last": sets[-1]["played_date"], "mr_median": sorted(mrs)[len(mrs) // 2] if mrs else None,
            "opponents": len({x["opp_id"] for x in sets}), "characters": dict(Counter(x["character"] for x in sets)),
            "me": me, "opponents_vs_me": op, "taken_by_situation": _taken_lens(S)}


def per_set_values(pid, sets, metric_keys):
    """Each metric per set (for spreads): {metric: [value per set]}."""
    out = defaultdict(list)
    for x in sets:
        p = pool(pid, [x])
        for k in metric_keys:
            v = p["me"].get(k)
            if v is not None: out[k].append(v)
    return out


# the MCP's headline metrics: registry keys or aliases only (T-181: press_share_pct, drive_bars_spent, od_bars and super_bars_spent
# are registry aliases now; damage dealt / taken per game became the registry's per round)
KEY_METRICS = ["decision_presses", "damage_per_press", "press_share_pct", "counter_hits", "punish_counters", "throws", "throw_techs", "anti_air_pct",
               "perfect_parries", "drive_reversals", "raw_drive_rush", "pressure_drive_rush_cancel", "combo_drive_rush_cancel", "burnouts",
               "after_block_attack_pct", "after_block_hold_pct", "wake_up_attack_pct", "wake_up_hold_pct", "close_punish_pct", "whiff_punish_pct",
               "punish_starter_optimal_pct", "punish_damage_gap",
               "ch_light_confirm_pct", "pc_light_confirm_pct", "clean_light_confirm_pct", "ch_route_pct",   # light confirms (T-66, 2026-12-16)
               "lethal_pct", "cornering_pct", "cornered_pct", "drive_bars_spent", "od_bars", "super_bars_spent", "damage_dealt", "damage_taken"]


def key_metrics(keys=None):
    """KEY_METRICS (or the given keys) that the snapshot's registry has: an older snapshot without a metric is left out, never
    filled from a local formula."""
    from .. import metrics as MD
    return [k for k in (keys or KEY_METRICS) if MD.get(k)]


def compare(a, b, keys=None):
    """Side-by-side rows {metric, a, b, diff} from two pool() results' `me` dicts."""
    keys = key_metrics(keys)
    out = []
    for k in keys:
        x, y = a["me"].get(k), b["me"].get(k)
        out.append({"metric": k, "a": x, "b": y, "diff": round(x - y, 3) if x is not None and y is not None else None})
    return out


def _group_sets(character=None, pids=None, exclude_pid=None, band=None, context=None):
    """(player_id, set row) pairs for a group: everyone on a character, an MR band, or a list of players."""
    sql = "select player_id, set_key, played_date, won, character, opp_character, opp_id, mr, band, context, games_won, games_lost from player_set"
    r = rows(sql)
    if character: r = [x for x in r if character.lower() in [c.strip().lower() for c in (x["character"] or "").split("/")]]
    if pids is not None: r = [x for x in r if x["player_id"] in pids]
    if exclude_pid is not None: r = [x for x in r if x["player_id"] != exclude_pid]
    if band: r = [x for x in r if x["band"] == band]
    if context == "ranked": r = [x for x in r if x["context"] == "ranked"]
    return r


def pool_group(sets_by_player):
    """Pooled metrics over many players' sets, each player-set counted once (players with many sets weigh more)."""
    keys = [x["set_key"] for x in sets_by_player]
    if not keys: return {"sets": 0, "note": "no sets"}
    rounds = _rounds(keys)
    pairs = {(x["set_key"], x["player_id"]) for x in sets_by_player}
    st = _stats(pairs); rs = _resources(pairs)
    S, RS = Counter(), Counter()
    for k in pairs: S.update(st[k]); RS.update(rs[k])
    R = sum(rounds[x["set_key"]] for x in sets_by_player) or 1
    games = sum((x["games_won"] or 0) + (x["games_lost"] or 0) for x in sets_by_player) or 1
    m = _metrics(S, RS, R, games, len(pairs))
    return {"sets": len(pairs), "players": len({x["player_id"] for x in sets_by_player}), "rounds": R, "me": m}


def notable_ids():
    try:
        return {r["player_id"] for r in rows("select player_id from player_flags where flag='notable'")}
    except Exception:
        return set()


def damage_breakdown(pid, sets, top=15):
    keys = [x["set_key"] for x in sets]
    if not keys: return {"sets": 0}
    q, p = _in("k", keys)
    hs = rows(f"""select attacker_id, victim_id, damage, starter, hit_kind, lens, anti_air, situation, hits_in_combo, drive_spent, super_spent
                  from hits where set_key in {q} and (attacker_id=:pid or victim_id=:pid)""", pid=pid, **p)
    dealt = [h for h in hs if h["attacker_id"] == pid]; taken = [h for h in hs if h["victim_id"] == pid]
    def by(xs, key):
        c = defaultdict(lambda: [0, 0])
        for h in xs: c[h[key] or "None"][0] += h["damage"] or 0; c[h[key] or "None"][1] += 1
        tot = sum(v[0] for v in c.values()) or 1
        return [{key: k, "damage": v[0], "hits": v[1], "share_pct": round(100 * v[0] / tot, 1)} for k, v in sorted(c.items(), key=lambda x: -x[1][0])[:top]]
    single = Counter(h["starter"] for h in dealt if (h["hits_in_combo"] or 1) == 1 and h["hit_kind"] in ("counter hit", "punish counter"))
    return {"sets": len(keys), "rounds": sum(_rounds(keys).values()),
            "dealt_total": sum(h["damage"] or 0 for h in dealt), "taken_total": sum(h["damage"] or 0 for h in taken),
            "dealt_by_starter": by(dealt, "starter"), "dealt_by_hit_kind": by(dealt, "hit_kind"), "dealt_by_situation": by(dealt, "situation"),
            "taken_by_lens": by(taken, "lens"), "taken_by_opponent_starter": by(taken, "starter"), "taken_by_situation": by(taken, "situation"),
            "counter_hits_left_as_single_hits": [{"starter": k, "n": v} for k, v in single.most_common(8)],
            "anti_air_damage": sum(h["damage"] or 0 for h in dealt if h["anti_air"])}


def lethals(pid, sets, limit=30):
    keys = [x["set_key"] for x in sets]
    if not keys: return {"sets": 0}
    q, p = _in("k", keys)
    try:
        ls = rows(f"""select set_key, replay_id, round, round_timer, attacker_id, victim_id, starter, hit_kind, victim_hp, drive_before, super_before,
                             position, converted, damage, route_taken, lethal_route, lethal_route_damage, confidence, miss_kind, super_unspent
                      from lethal_chances where set_key in {q} and (attacker_id=:pid or victim_id=:pid)""", pid=pid, **p)
    except Exception:
        try:   # snapshot before super_unspent (2026-12-13)
            ls = rows(f"""select set_key, replay_id, round, round_timer, attacker_id, victim_id, starter, hit_kind, victim_hp, drive_before, super_before,
                                 position, converted, damage, route_taken, lethal_route, lethal_route_damage, confidence, miss_kind, null as super_unspent
                          from lethal_chances where set_key in {q} and (attacker_id=:pid or victim_id=:pid)""", pid=pid, **p)
        except Exception:
            return {"note": "this snapshot has no lethal_chances"}
    mine = [x for x in ls if x["attacker_id"] == pid]; theirs = [x for x in ls if x["victim_id"] == pid]
    missed = sorted([x for x in mine if not x["converted"]], key=lambda x: (x["set_key"], x["replay_id"], x["round"], -(x["round_timer"] or 0)), reverse=True)
    cat = Counter(x.get("miss_kind") or "other" for x in mine if not x["converted"])   # missed confirm / wrong route (2026-12-08)
    return {"sets": len(keys), "converted": sum(1 for x in mine if x["converted"]), "chances": len(mine),
            "opponents_converted": sum(1 for x in theirs if x["converted"]), "opponents_chances": len(theirs),
            "missed_by_kind": dict(cat), "missed_super_unspent": sum(1 for x in mine if not x["converted"] and x["super_unspent"]), "missed": [{k: x[k] for k in ("set_key", "replay_id", "round", "round_timer", "starter", "hit_kind", "victim_hp", "drive_before",
                                                                       "super_before", "position", "damage", "route_taken", "lethal_route", "lethal_route_damage", "confidence", "miss_kind", "super_unspent")}
                                                    for x in missed[:limit]]}


def move_usage(pid, sets, character, top=30):
    """Moves per round against the character's average (all player-sets on that character)."""
    keys = [x["set_key"] for x in sets]
    if not keys or not character: return {"note": "needs a character and sets"}
    q, p = _in("k", keys)
    mine = Counter()
    for x in rows(f"select move, n from usage where set_key in {q} and player_id=:pid", pid=pid, **p): mine[x["move"]] += x["n"]
    R = sum(_rounds(keys).values()) or 1
    avg, RA = _char_usage(character)
    return {"sets": len(keys), "rounds": R, "character": character, "character_rounds": RA,
            "moves": [{"move": m, "per_round": round(n / R, 2), "character_avg": round(avg[m] / RA, 2),
                       "ratio": round((n / R) / (avg[m] / RA), 2) if avg[m] else None} for m, n in mine.most_common(top)]}


def _char_usage(character):
    """(Counter of moves, rounds) over every player-set on a character; cached per snapshot (see `cached` below)."""
    allp = _group_sets(character=character)
    ak = list({x["set_key"] for x in allp}); pairs = {(x["set_key"], x["player_id"]) for x in allp}
    qa, pa = _in("a", ak)
    avg = Counter()
    for x in rows(f"select set_key, player_id, move, n from usage where set_key in {qa}", **pa):
        if (x["set_key"], x["player_id"]) in pairs: avg[x["move"]] += x["n"]
    rd = _rounds(ak)
    return avg, sum(rd[x["set_key"]] for x in allp) or 1


ANTI_AIRED = ("anti-air", "air-to-air", "trade")   # same as tools/shared_core_antiair.py and set_stats jump_ins_anti_aired


def _not_ready(j):
    """Whether a jump met nothing (T-321): its answer, as in _answers; on a row without one, no attack after the reaction time."""
    return j["answer"] == "none" if j.get("answer") else not j["pressed"]


def _aa_block(free):
    """Anti-air numbers for a list of free jump-ins at the defender."""
    if not free: return {"free": 0}
    aa = [j for j in free if j["result"] in ANTI_AIRED]
    missed = [j for j in free if j["result"] in ("hit", "blocked")]
    band = lambda d: None if d is None else ("under 1 square" if d / 2 < 1 else "1-2 squares" if d / 2 < 2 else "2+ squares")
    by_d = defaultdict(lambda: [0, 0])
    for j in free:
        b = band(j["distance"])
        if b: by_d[b][0] += 1; by_d[b][1] += j["result"] in ANTI_AIRED
    return {"free": len(free), "anti_aired": len(aa), "anti_air_pct": round(100 * len(aa) / len(free), 1),
            "ground_anti_airs": sum(j["result"] == "anti-air" for j in free), "air_to_airs": sum(j["result"] == "air-to-air" for j in free),
            "trades": sum(j["result"] == "trade" for j in free),
            "by_start_distance": {b: {"jump_ins": n, "anti_air_pct": round(100 * a / n, 1)} for b, (n, a) in sorted(by_d.items())},
            "missed": len(missed),
            "missed_not_ready_pct": round(100 * sum(map(_not_ready, missed)) / len(missed), 1) if missed else None,
            "missed_pressed": dict(Counter(j["pressed"] for j in missed if j["pressed"]).most_common(6))}


# jump-in context (2026-12-15; tools shared_core_antiair.jump_context): what came right before each jump, frame-exact.
# The names are the jumper's view; the defender's view is in the labels below.
JUMP_CONTEXTS = ("out_of_pressure", "own_pressure", "knockdown", "throw", "neutral")
_CTX_DEFENDER = {"out_of_pressure": "right out of the player's own pressure (the jumper had just left blockstun from the player's button)",
                 "own_pressure": "in the jumper's pressure (the player had just left blockstun from the jumper's button, or was still in it)",
                 "knockdown": "around a knockdown (an oki jump on the player's wake-up, or the jumper's own wake-up jump)",
                 "throw": "after a throw or a throw tech", "neutral": "none of the above"}
_GAP_BANDS = (("jumper plus (still in blockstun)", None, -1), ("0-5 frames", 0, 5), ("6-12 frames", 6, 12))


def _ctx_defender(de, free):
    """Jumps at the player by context: share, anti-air numbers when free, and the context's own detail."""
    known = [j for j in de if j.get("context")]
    if not known: return None
    out = {}
    for c in JUMP_CONTEXTS:
        xs = [j for j in known if j["context"] == c]
        fr_ = [j for j in xs if j["defender_free"]]
        b = {"jump_ins": len(xs), "share_pct": round(100 * len(xs) / len(known), 1), "meaning": _CTX_DEFENDER[c], **_aa_block(fr_)}
        b.pop("by_start_distance", None)
        b["results_when_free"] = dict(Counter(j["result"] for j in fr_).most_common())
        if c == "own_pressure" and xs:
            gaps = sorted(j["context_gap"] for j in xs if j["context_gap"] is not None)
            b["median_gap_frames"] = gaps[len(gaps) // 2] if gaps else None
            b["by_gap"] = {}
            for lab, lo, hi in _GAP_BANDS:
                g = [j for j in fr_ if j["context_gap"] is not None and (lo is None or j["context_gap"] >= lo) and j["context_gap"] <= hi]
                b["by_gap"][lab] = {"free": len(g), "anti_air_pct": round(100 * sum(j["result"] in ANTI_AIRED for j in g) / len(g), 1) if g else None}
        if c in ("knockdown", "throw") and xs:
            side = {"defender": "on the player's wake-up", "jumper": "the jumper's own wake-up jump", "both": "after a throw tech"}
            b["by_whose"] = {}
            for k, lab in side.items():
                g = [j for j in xs if j["context_side"] == k]
                if not g: continue
                gf = [j for j in g if j["defender_free"]]
                b["by_whose"][lab] = {"jump_ins": len(g), "free": len(gf),
                                      "anti_air_pct": round(100 * sum(j["result"] in ANTI_AIRED for j in gf) / len(gf), 1) if gf else None}
        out[c] = b
    out["jumps_with_context"] = len(known)
    return out


def _ctx_jumper(ju):
    """The player's own jumps by context: share, and how often they got anti-aired when the opponent was free."""
    known = [j for j in ju if j.get("context")]
    if not known: return None
    out = {}
    for c in JUMP_CONTEXTS:
        xs = [j for j in known if j["context"] == c]
        fr_ = [j for j in xs if j["defender_free"]]
        out[c] = {"jumps": len(xs), "share_pct": round(100 * len(xs) / len(known), 1), "opponent_free": len(fr_),
                  "anti_aired_pct": round(100 * sum(j["result"] in ANTI_AIRED for j in fr_) / len(fr_), 1) if fr_ else None,
                  "results": dict(Counter(j["result"] for j in xs).most_common())}
    out["jumps_with_context"] = len(known)
    return out


# What the defender did about a jump they were free for (T-321, 2026-12-31; tools shared_core_antiair.answer_of). "Not ready" is what the
# inputs show (nothing came out), never why: no text may say a player didn't try.
_ANSWERS = (("stopped", "stopped"), ("stopped early", "stopped_by_a_button_already_out"), ("parried", "parried"), ("anti-air lost", "anti_air_special_lost"), ("misinput", "misinput"),
            ("throw", "throw_or_throw_tech"), ("other button", "other_button"), ("late", "late"), ("no move", "button_but_no_move"), ("moved", "jumped_dashed_or_walked_under"), ("none", "not_ready"))
_SITUATIONS = (("out_of_pressure", "right out of the player's own pressure"), ("own_pressure", "in the jumper's pressure"), ("knockdown", "around a knockdown"),
               ("throw", "after a throw or throw tech"), ("defender", "after the player's own whiffed normal"), ("jumper", "after the jumper's whiffed normal"),
               ("neutral", "in neutral, no whiff before"))


# Frames left from being free of their own ground normal or throw to the jump's usual arrival (T-326; tools shared_core_antiair.ZONES)
_LEFT = (("no time", None, 0), ("1-6 frames", 1, 6), ("7-14 frames", 7, 14), ("15 frames or more", 15, None))


def _frames_left(pid, q, p):
    """Jumps that came during the player's own button or throw, by frames left, and how long their DPs took; None on a snapshot from before it."""
    try:
        js = rows(f"""select answer, defender_free, frames_left, dp_input from jump_ins where set_key in {q} and defender_id=:pid and (frames_left is not null or dp_input is not null)
                      and cancel_from is null and jump_type <> 'arc special'""", pid=pid, **p)
    except Exception:
        return None
    out = {}
    for w, lo, hi in _LEFT:
        xs = [j for j in js if j["frames_left"] is not None and (lo is None or j["frames_left"] >= lo) and (hi is None or j["frames_left"] <= hi)]
        k = Counter(j["answer"] for j in xs if j["defender_free"] and j["answer"]); n = sum(k.values())
        out[w] = {"jump_ins": len(xs), "free_for": n, "not_ready": k["none"], "not_ready_pct": round(100 * k["none"] / n, 1) if n >= 10 else None, "stopped": k["stopped"]}
    out["no time"]["note"] = "Still in their own move when the jump usually arrives: answering these would take inhuman reaction time. Show them as that, never as missed anti-airs."
    t = sorted(j["dp_input"] for j in js if j["dp_input"] is not None)
    return {"zones": out, "dp_input_frames": {"dps": len(t), "median": median(t) if len(t) >= 10 else None, "average": round(sum(t) / len(t), 1) if len(t) >= 10 else None},
            "meaning": "Jumps that started while the player's own ground normal or throw was out, by the frames between being free of it and the jump's usual arrival. no time = 0 or fewer. "
                       "For a DP that takes N frames to input: N frames or more is time for all of it once free, 1 to N - 1 only when its motion begins during the recovery. dp_input_frames = first direction of a 623 to its button, both counted, on the DPs that came out against a jump (late DPs and DPs out of a held walk or crouch left out). "
                       "Count a DP as 8 frames to input, or the player's own average (10-12 is fine while learning; drilling the input helps to react in time more often)."}


# Jumps at the player's own fireball (T-329, 2027-01-01; tools shared_core_antiair.fireball_before, FB_KINDS, FB_ZONES)
_FB = (("neutral", "one_fireball", 10), ("trap", "fireball_trap", 20))   # no share under that many jumps
_FB_LEFT = (("no time", None, 0), ("1-7 frames", 1, 7), ("8 frames or more", 8, None))


def _own_fireballs(pid, q, p):
    """Jumps at the player's own fireball by the time it left them, one fireball and a fireball trap apart, and the jumpers it hit; None on a snapshot from before it."""
    try:
        js = rows(f"""select result, fireball_situation, fireball_left from jump_ins where set_key in {q} and defender_id=:pid and fireball_hit is not null
                      and cancel_from is null and jump_type <> 'arc special'""", pid=pid, **p)
    except Exception:
        return None
    out = {"stopped_by_the_fireball_itself": sum(j["result"] == "fireball" for j in js)}
    for sit, w, least in _FB:
        ys = [j for j in js if j["fireball_situation"] == sit and j["result"] != "fireball" and j["fireball_left"] is not None]; z = {}
        for lab, lo, hi in _FB_LEFT:
            xs = [j for j in ys if (lo is None or j["fireball_left"] >= lo) and (hi is None or j["fireball_left"] <= hi)]; n = len(xs); aa = sum(j["result"] in ANTI_AIRED for j in xs)
            z[lab] = {"jump_ins": n, "share_pct": round(100 * n / len(ys), 1) if len(ys) >= least else None, "anti_aired": aa, "anti_air_pct": round(100 * aa / n, 1) if n >= least else None}
        z["no time"]["note"] = "Still in the throw when the jump usually arrives: answering these would take inhuman reaction time. Show them as that, never as missed anti-airs."; z["no time"].pop("anti_air_pct")
        out[w] = {"jump_ins": len(ys), "by_time_left": z}
    out["meaning"] = ("Jumps that started with the player's own fireball on its way, by the frames between being free of that throw and the jump's usual arrival. one_fireball = thrown on its own in neutral. fireball_trap = the opponent had blocked a fireball, "
                      "the next one came right after it, and the opponent jumped (left out for A.K.I., whose fireballs linger). Other orders, and throws already started when the jump couldn't be seen yet, are in neither. 1-7 frames = enough for a DP only when its motion begins "
                      "during the throw; 8 or more = the whole input once free. stopped_by_the_fireball_itself = the fireball hit the jumper: not an anti-air, and no anti-air was needed, so these jumps are in neither part of anti_air_pct. Shares need 10 jumps, 20 for a trap, else null.")
    return out


def _answers(pid, q, p):
    """The split of the jumps the player was free for; None on a snapshot from before it."""
    try:
        js = rows(f"""select answer, aa_special, context, after_whiff from jump_ins where set_key in {q} and defender_id=:pid and defender_free=1
                      and answer is not null and cancel_from is null and jump_type <> 'arc special'""", pid=pid, **p)
    except Exception:
        return None
    if not js: return None
    k = Counter(j["answer"] for j in js); special = sum(j["aa_special"] == 1 for j in js)
    went = len(js) - k["none"] - k["late"] - k["moved"] - k["parried"] - k["stopped early"]   # pressed once they could react to the jump
    late_n = (rows(f"select sum(value) n from set_stats where set_key in {q} and player_id=:pid and metric='jump_ins_late_n'", pid=pid, **p) or [{}])[0].get("n")   # jumps a late one can be read for
    share = lambda a, n, least=10: round(100 * a / n, 1) if n >= least else None
    where = defaultdict(list)
    for j in js: where[(j["after_whiff"] or "neutral") if j["context"] == "neutral" else j["context"]].append(j["answer"])
    return {"jump_ins": len(js), "counts": {w: k[a] if a != "late" or late_n else None for a, w in _ANSWERS}, "late_pct": share(k["late"], late_n, 20) if late_n else None, "ready_pct": share(len(js) - k["none"], len(js), 20),
            "stopped_when_a_button_was_pressed_pct": share(k["stopped"], went), "anti_air_special_attempts": special,
            "misinput_pct_of_attempts": share(k["misinput"], special),
            "not_ready_by_situation": {w: {"jump_ins": len(where[c]), "not_ready": where[c].count("none"), "not_ready_pct": share(where[c].count("none"), len(where[c]))}
                                       for c, w in _SITUATIONS if where[c]},
            "after_their_own_button": _frames_left(pid, q, p),
            "meaning": "What the player did about the jumps they were free to anti-air, from the inputs. misinput = the anti-air special's motion and button, and "
                       "another move or nothing came out (Classic controls and readable motions only, so attempts can be 0). late = the jump hit and the anti-air special's button came 1 to 3 frames after it: ready, but too late; not an attempt in time. It is null when it can't be read for this player "
                       "(Modern controls, A.K.I., C. Viper, Rashid, or no readable anti-air special); late_pct is of the jumps where it can. "
                       "throw_or_throw_tech = a throw input at the jump (a throw and a tech are the same buttons). not_ready = they stood, crouched, "
                       "blocked or walked back (the same input as blocking), or a button from before the jump was still out and missed: the data doesn't say why, so never say the player didn't try; name the situation to get ready for instead. "
                       "A percentage needs 10 jumps (ready_pct 20), else null."}


def anti_airs(pid, sets, by_direction=False, by_context=False):
    keys = [x["set_key"] for x in sets]
    if not keys: return {"sets": 0}
    q, p = _in("k", keys)
    base = "jumper_id, defender_id, direction, jump_attack, result, defender_free, anti_air_with, opened, pressed, distance"
    try: rows("select answer from jump_ins limit 1"); base += ", answer"
    except Exception: pass   # a snapshot from before T-321
    try:   # cancel_from (2026-12-16): C. Viper's super jump cancels are combo / blockstring extensions, not jump-ins
        # jump_type 'arc special' (T-56, 2026-12-16): E. Honda Sumo Smash, M. Bison Devil Reverse, C. Viper Burn Kick ... are counted
        # apart (arc_specials below), as the set_stats jump-in counters do
        js = rows(f"""select {base}, context, context_gap, context_side, cancel_from, jump_type
                      from jump_ins where set_key in {q} and (jumper_id=:pid or defender_id=:pid)""", pid=pid, **p)
        js = [j for j in js if not j.pop("cancel_from")]
        arcs = [j for j in js if j.get("jump_type") == "arc special"]
        js = [j for j in js if j.pop("jump_type") != "arc special"]   # pops the field from the arc rows too (same dicts)
    except Exception:
        js = None; arcs = []
    try:
        if js is None:   # a snapshot from before the super-jump columns (2026-12-16)
            js = rows(f"""select {base}, context, context_gap, context_side
                          from jump_ins where set_key in {q} and (jumper_id=:pid or defender_id=:pid)""", pid=pid, **p)
    except Exception:
        try:   # a snapshot from before the jump-in context (2026-12-15)
            js = rows(f"select {base} from jump_ins where set_key in {q} and (jumper_id=:pid or defender_id=:pid)", pid=pid, **p)
        except Exception:
            return {"note": "this snapshot has no jump_ins (published before 2026-12-03)"}
    de = [j for j in js if j["defender_id"] == pid]; ju = [j for j in js if j["jumper_id"] == pid]
    free = [j for j in de if j["defender_free"]]
    beat = Counter(j["jump_attack"] or "empty jump" for j in free if j["result"] in ("hit", "blocked"))
    out = {"jump_ins": len(de), **_aa_block(free),
           "results_when_free": dict(Counter(j["result"] for j in free).most_common()),
           "anti_air_with": dict(Counter(j["anti_air_with"] for j in free if j["result"] in ANTI_AIRED and j["anti_air_with"]).most_common(8)),
           "jump_attacks_that_got_through": [{"jump_attack": k, "n": v} for k, v in beat.most_common(8)],
           "blocked_then_opened_up": sum(1 for j in free if j["result"] == "blocked" and j["opened"])}
    ad = [j for j in arcs if j["defender_id"] == pid]
    if ad or any(j["jumper_id"] == pid for j in arcs):   # arc specials (T-56): not in the numbers above
        out["arc_specials"] = {"faced": len(ad), **_aa_block([j for j in ad if j["defender_free"]]),
                               "moves": dict(Counter(j["jump_attack"] for j in ad).most_common(6)),
                               "own": sum(1 for j in arcs if j["jumper_id"] == pid),
                               "meaning": "Jumps whose first air attack is a special that changes or replaces the jump arc (E. Honda Sumo Smash, "
                                          "M. Bison Shadow Rise / Devil Reverse, C. Viper Burn Kick, charge up specials such as Guile Flash Kick, air "
                                          "tatsus); left out of the jump-ins and anti-air rate above since 2026-12-16."}
    if by_direction:
        out["by_direction"] = {d: _aa_block([j for j in free if j["direction"] == d]) for d in ("forward", "neutral")}
    answers = _answers(pid, q, p)
    if answers: out["answers"] = answers
    balls = _own_fireballs(pid, q, p)
    if balls: out["at_their_own_fireball"] = balls
    jumper = {"jump_ins": len(ju), "results": dict(Counter(j["result"] for j in ju if j["defender_free"]).most_common()),
              "stopped_by_a_fireball": sum(j["result"] == "fireball" for j in ju)}
    defs = ("Forward and neutral jumps that made contact or landed within 0.9 squares (back jumps left out). Free = the defender "
            "could have anti-aired. anti_air_pct counts ground anti-airs, air-to-airs and trades (as the site and player_stats do); a jumper the "
            "defender's own fireball hit is counted apart, on neither side of the rate. "
            "Distances in training-room squares.")
    if by_context:
        cd, cj = _ctx_defender(de, free), _ctx_jumper(ju)
        if cd is None and cj is None:
            out["by_context"] = {"note": "no jump-in context in this window (sets published before 2026-12-15 or not backfilled)"}
        else:
            out["by_context"] = cd; jumper["by_context"] = cj
        defs += (" Context (by_context) is what came right before the jump, from the frames: a release (out of blockstun, up from a "
                 "knockdown, out of a throw tech) at most 12 frames, about the reaction time, before the jump started; a defender still in "
                 "blockstun or knocked down at the jump start decides it. Context names are the jumper's view: out_of_pressure = the "
                 "jumper had just left blockstun, own_pressure = the defender had (gap = frames from the defender leaving blockstun to the "
                 "jump, negative = the jumper was plus). A landed throw's knockdown counts as throw, not knockdown.")
    return {"sets": len(keys), "as_defender": out, "as_jumper": jumper, "definitions": defs}


# ---- wake-up and after-block choices (2026-12-08): timings (every free wake-up / after-block moment and what the player did,
# with frames until the press) joined to defense_presses (each press's outcome) and to hits (punishes of a reversal)
REVERSAL_SPECIALS = ("Cannon Spike", "Shoryuken", "Ryuuenjin (DP)", "Rising Uppercut", "Vertical Rolling", "Gou Shoryuken", "Tensenrin",
                     "Scratch Wheel", "Tensho Kicks", "Tiger Uppercut", "Jackknife Maximum", "Flash Kick", "Sumo Headbutt", "Spinning Mixer")
_REV = {s + " (OD)" for s in REVERSAL_SPECIALS}
LANDED = ("clean hit", "counter hit", "punish counter", "reversal", "throw")


def _is_reversal(move):
    return move in _REV or move.startswith(("SA1", "SA2", "SA3", "CA"))


def _choice(action, fu):
    kind, _, m = (action or "").partition(": ")
    if action == "nothing (30f)": return "held / walked"
    if kind == "parry": return "drive_parry"
    if m == "Throw attempt": return "throw_tech"
    if m == "Drive Reversal": return "drive_reversal"
    if kind == "jump": return "back_jump" if "JUMP_B" in m else ("neutral_jump" if "JUMP_N" in m else "forward_jump")
    if kind == "dash": return "backdash" if "DASH_B" in m else "dash_forward"   # 'dash: BAS_DASH_B' logged since 2026-12-16
    if kind == "air": return "air_option"   # 'air: <Character> <move>': a wake-up jump into an approved air option (2026-12-16)
    if (kind in ("special", "super")) and _is_reversal(m): return "invincible_reversal"
    if kind in ("special", "super"): return "other_special"
    if kind == "atck":   # the four defensive timings of sf6-stagger-pressure-exdojo (reversal ~1, quick ~3, safe ~6, reactive ~12), plus late
        f = fu or 0
        return ("button_reversal_timing" if f <= 1 else "button_quick_delay" if f <= 4 else "button_safe_delay" if f <= 9
                else "button_reactive_delay" if f <= 15 else "button_late")
    return "other"


def _outcome_group(o):
    if o is None: return "unmatched"
    if o in LANDED: return "landed"
    if o in ("blocked", "parried"): return o
    if o.startswith("got") or o == "whiff punished": return "got_hit"
    return "whiffed_or_nothing"


# ---- wake-up option EV (2026-12-16; tools shotokan/wakeup.py): set_stats wev_<option>[_<choice>]_n / _net per defender and set,
# the defender's first action within 12 frames of waking up x the attacker's oki choice, net damage over 3 s minus the option's
# Drive / super spend. Invincibility from frame data, not names (unlike REVERSAL_SPECIALS above).
WEV_CHOICES = ("meaty", "throw", "cov", "bait", "block", "walkback", "held", "jump")


def wakeup_ev(pairs):
    """{option: {n, share_pct, net_per, label, vs: {choice: {n, net_per}}}} pooled over (set_key, player_id) pairs."""
    from .. import metrics as MD
    pairs = set(pairs); keys = sorted({k for k, _ in pairs})
    if not keys: return {}
    q, p = _in("k", keys)
    tot = Counter()
    for r in rows(f"select set_key, player_id, metric, value from set_stats where set_key in {q} and metric like 'wev%'", **p):
        if (r["set_key"], r["player_id"]) in pairs: tot[r["metric"]] += r["value"] or 0
    n_all = tot["wev_n"]
    if not n_all: return {"note": "no wake-up option counters in these sets (wakeup backfill not run, or a snapshot from before 2026-12-16)"}
    opts = sorted({m[4:-2] for m in tot if m.startswith("wev_") and m.endswith("_n") and m.count("_") == 2 and m != "wev_n"})
    out = {"wakeups": int(n_all), "net_per": round(tot["wev_net"] / n_all), "options": {}}
    for o in sorted(opts, key=lambda o: -tot[f"wev_{o}_n"]):
        n = tot[f"wev_{o}_n"]
        lab = (MD.label(f"wakeup_ev_{o}") or o).replace("Wake-up EV: ", "")
        vs = {c: {"n": int(tot[f"wev_{o}_{c}_n"]), "net_per": round(tot[f"wev_{o}_{c}_net"] / tot[f"wev_{o}_{c}_n"])}
              for c in WEV_CHOICES if tot[f"wev_{o}_{c}_n"]}
        out["options"][o] = {"label": lab, "n": int(n), "share_pct": round(100 * n / n_all, 1), "net_per": round(tot[f"wev_{o}_net"] / n), "vs": vs}
    return out


def defense_choices(pairs, character=None):
    """pairs: (set_key, player_id) pairs (one player's sets or a group's). Wake-up and after-block choices with outcomes."""
    pairs = set(pairs)
    keys = sorted({k for k, _ in pairs}); pids = {p for _, p in pairs}
    if not keys: return {"sets": 0}
    q, p = _in("k", keys)
    try:
        dp = rows(f"select replay_id, player_id, round, round_timer, ctx, move, outcome, damage from defense_presses where set_key in {q}", **p)
    except Exception:
        return {"note": "this snapshot has no defense_presses (published before 2026-12-08)"}
    chars = {}
    for g in rows(f"select replay_id, p1_player_id, p2_player_id, p1_char, p2_char from games where set_key in {q}", **p):
        chars[(g["replay_id"], g["p1_player_id"])] = g["p1_char"]; chars[(g["replay_id"], g["p2_player_id"])] = g["p2_char"]
    ok = lambda rid, pid: pid in pids and (not character or (chars.get((rid, pid)) or "").lower() == character.lower())
    press = defaultdict(list)
    for x in dp:
        if ok(x["replay_id"], x["player_id"]): press[(x["replay_id"], x["player_id"], x["round"], x["ctx"], x["move"])].append(x)
    pun = defaultdict(list)
    for h in rows(f"""select replay_id, victim_id, round, round_timer, victim_move, damage from hits where set_key in {q}
                      and lens in ('Unsafe move punished', 'Whiff punished')""", **p):
        if ok(h["replay_id"], h["victim_id"]) and h["victim_move"] and _is_reversal(h["victim_move"]):
            pun[(h["replay_id"], h["victim_id"], h["round"], h["victim_move"])].append(h)
    out = {}
    for ev, ctx in (("wake-up", "wake-up"), ("after block", "after blocking")):
        tl = [t for t in rows(f"""select set_key, replay_id, player_id, round, round_timer, action, frames_until from timings
                                  where event=:ev and set_key in {q}""", ev=ev, **p)
              if (t["set_key"], t["player_id"]) in pairs and ok(t["replay_id"], t["player_id"])]
        free = [t for t in tl if t["action"] != "blocked/hit again"]
        ch = Counter(); rev = defaultdict(Counter); btn = defaultdict(Counter); first_moves = Counter()
        for t in free:
            c_ = _choice(t["action"], t["frames_until"]); ch[c_] += 1
            mv = (t["action"] or "").partition(": ")[2]
            cand = [x for x in press.get((t["replay_id"], t["player_id"], t["round"], ctx, mv), []) if abs(x["round_timer"] - t["round_timer"]) <= 1]
            x = cand[0] if cand else None
            if c_ == "invincible_reversal":
                r = rev[mv]; r["n"] += 1; g = _outcome_group(x and x["outcome"]); r[g] += 1
                if x and x["damage"] > 0: r["dealt"] += x["damage"]
                for h in pun.get((t["replay_id"], t["player_id"], t["round"], mv), []):
                    if t["round_timer"] - 4 <= h["round_timer"] <= t["round_timer"]: r["punished"] += 1; r["taken"] += h["damage"]
            elif c_.startswith("button_"):
                b = btn[c_]; b["n"] += 1; b[_outcome_group(x and x["outcome"])] += 1; b["net"] += (x["damage"] if x else 0); b["matched"] += x is not None
                if c_ == "button_reversal_timing": first_moves[mv] += 1
        nf = len(free) or 1
        revs = []
        for mv, r in sorted(rev.items(), key=lambda z: -z[1]["n"]):
            n = r["n"]
            revs.append({"move": mv, "n": n, "landed": r["landed"], "blocked": r["blocked"], "parried": r["parried"],
                         "whiffed_or_other": r["whiffed_or_nothing"] + r["got_hit"] + r["unmatched"], "landed_pct": round(100 * r["landed"] / n, 1),
                         "damage_dealt": r["dealt"], "punished": r["punished"], "damage_taken": r["taken"], "net_per_use": round((r["dealt"] - r["taken"]) / n)})
        buttons = {}
        for k_, b in btn.items():
            m = b["matched"] or 1
            buttons[k_] = {"n": b["n"], "landed_pct": round(100 * b["landed"] / m, 1), "blocked_pct": round(100 * b["blocked"] / m, 1),
                           "got_hit_pct": round(100 * b["got_hit"] / m, 1), "whiffed_pct": round(100 * b["whiffed_or_nothing"] / m, 1),
                           "net_damage_per_press": round(b["net"] / m)}
        out[ev.replace(" ", "_").replace("-", "_")] = {
            "moments": len(tl), "free": len(free),
            "choices_pct": {k_: round(100 * v / nf, 1) for k_, v in ch.most_common()},
            "reversals": revs, "buttons_by_timing": buttons,
            "reversal_timing_buttons_pct": {m_: round(100 * v / nf, 1) for m_, v in first_moves.most_common(8)}}
    return {"sets": len(pairs), "players": len(pids), **out, "wakeup_ev": wakeup_ev(pairs),
            "definitions": "Shares are of free moments (the player wasn't already being hit or blocking a meaty). invincible_reversal = an OD "
                           "DP-type special or a super, by name (characters whose reversal isn't a DP-type special show near 0); air_option = a "
                           "wake-up jump into Juri Shiku-sen, Chun-Li air Hundred Lightning Kicks, Cammy Cannon Strike or C. Viper air Burn Kick. "
                           "Button timing, in frames after becoming free: reversal 0-1, quick delay 2-4, safe delay 5-9 (delayed tech), reactive "
                           "delay 10-15, late 16-29. Reversal net_per_use = damage dealt minus punishes taken within 4 s; Drive and super spent "
                           "aren't counted. wakeup_ev (2026-12-16): every wake-up where the opponent made an oki choice (not far), by the "
                           "player's first action within 12 frames (block = none; invrev = a special or super frame data marks fully or strike "
                           "invincible from frame 1, armrev = armor or a counter from frame 1, nonrev = not invincible, unkrev = not in frame "
                           "data; iair / dair = instant (within 10 frames of leaving the ground) / delayed air option), net_per = damage dealt - "
                           "damage taken in the 3 s from waking up - the Drive and super the option spent (damage-equivalents); vs = the "
                           "opponent's oki choice (meaty, throw, cov = covered: bait + block + walk back + held). Character filter doesn't apply "
                           "to wakeup_ev (set-level counters)."}


def _squares(d):
    """Capture distance -> training-room squares (2 units a square; 1.5 units = 0.75 squares)."""
    return None if d is None else round(d / 2, 2)


def whiff_punishes(pid, sets, limit=20):
    keys = [x["set_key"] for x in sets]
    if not keys: return {"sets": 0}
    q, p = _in("k", keys)
    try:
        ws = rows(f"""select set_key, round, round_timer, whiffer_id, punisher_id, move, window, distance, result, punish, pressed, best, chance
                      from whiff_windows where set_key in {q} and (whiffer_id=:pid or punisher_id=:pid)""", pid=pid, **p)
    except Exception:
        return {"note": "this snapshot has no whiff_windows (published before 2026-12-03)"}
    for w in ws: w["distance_squares"] = _squares(w.pop("distance"))
    mine = [w for w in ws if w["punisher_id"] == pid and w["chance"]]; own = [w for w in ws if w["whiffer_id"] == pid and w["chance"]]
    hit = lambda w: (w["result"] or "").startswith("punished")
    return {"sets": len(keys), "chances": len(mine), "punished": sum(hit(w) for w in mine),
            "missed_by_whiffed_move": dict(Counter(w["move"] for w in mine if not hit(w)).most_common(10)),
            "what_they_did_instead": dict(Counter(w["pressed"] or "nothing" for w in mine if not hit(w)).most_common(8)),
            "own_whiffs_the_opponent_could_punish": len(own), "own_whiffs_punished": sum(hit(w) for w in own),
            "own_whiffed_moves": dict(Counter(w["move"] for w in own).most_common(10)),
            "missed": [w for w in mine if not hit(w)][-limit:]}


PUNISH_BANDS = (("4-6", "-4 to -6"), ("7-10", "-7 to -10"), ("11+", "-11 or worse"))
_PW_CHAR = ("coalesce(w.{c}_char, case when g.p1_player_id = w.{c}_id then g.p1_char when g.p2_player_id = w.{c}_id then g.p2_char end) {c}_char")


def _mv(char, move, adv=None):
    """A move named with whose it is (2026-12-16): 'Ryu 3HP (-18)', 'Cammy 2HP'."""
    if not move: return move
    s = f"{char} {move}" if char else move
    return f"{s} ({adv:+d})" if adv is not None else s


def block_punishes(pid, sets, limit=20):
    """Block punish windows (punish_windows): close range only since T-158 (2026-12-20; ranged windows stay internal and are
    not returned, so a reader never adds them to block punishes), what happened instead, and since 2026-12-16 the punish starter chosen vs
    the best available (verdict columns from the tools' punish step). Every move carries its character.
    T-106 (2026-12-18): windows are counted two ways, as the registry does: `windows` stand-still (a starter fast enough
    reaches from where the player stood: the tools' punish_windows.reach_still, the registry's punish_windows_close|mid) and
    `windows_with_movement` (it reaches after walking, dashing or, with a Drive bar, Drive Rushing in: reach_moving,
    punish_windows_*_mv); an unpunished window is left out only when its reach is 'no', and windows the wiki disagrees with
    are left out of both. A snapshot without the reach columns counts every row (`windows_rule` says which)."""
    keys = [x["set_key"] for x in sets]
    if not keys: return {"sets": 0}
    q, p = _in("k", keys)
    base = (f"select w.set_key, g.game_no, w.round, w.round_timer, w.defender_id, w.attacker_id, {_PW_CHAR.format(c='attacker')}, "
            f"{_PW_CHAR.format(c='defender')}, w.move, w.adv, w.distance, w.range, w.result, w.action, w.check_note")
    starter_cols = (", w.adv_used, w.adv_band, w.punish_starter, w.punish_damage, w.used_damage, w.best_starter, w.best_route, w.best_damage, "
                    "w.best_meterless_starter, w.best_meterless_damage, w.damage_gap, w.starter_verdict, w.verdict_note")
    where = f" from punish_windows w join games g using (replay_id) where w.set_key in {q} and (w.defender_id=:pid or w.attacker_id=:pid)"
    has_reach = True
    try:
        try:
            ps = rows(base + starter_cols + ", w.reach_still, w.reach_moving" + where, pid=pid, **p)
        except Exception:   # a snapshot from before T-106 (2026-12-18): no reach columns
            ps = rows(base + starter_cols + where, pid=pid, **p); has_reach = False
        has_starter = True
    except Exception:
        has_reach = False
        try:   # a snapshot from before 2026-12-16: no starter columns, no character columns
            ps = rows(base.replace(_PW_CHAR.format(c="attacker"), "case when g.p1_player_id = w.attacker_id then g.p1_char else g.p2_char end attacker_char")
                          .replace(_PW_CHAR.format(c="defender"), "case when g.p1_player_id = w.defender_id then g.p1_char else g.p2_char end defender_char") + where,
                      pid=pid, **p); has_starter = False
        except Exception:
            return {"note": "this snapshot has no punish_windows (published before 2026-12-03)"}
    punished = lambda x: (x["result"] or "").startswith("punished")
    for x in ps:
        x["distance_squares"] = _squares(x.pop("distance"))
        x["move"] = _mv(x["attacker_char"], x["move"])
        x["action"] = _mv(x["defender_char"], x["action"])
        x["when"] = f"G{x['game_no']} R{x['round']} @{x['round_timer']}"
    mine = [x for x in ps if x["defender_id"] == pid]; given = [x for x in ps if x["attacker_id"] == pid]
    out = {"sets": len(keys)}

    def counted(x, col):   # the registry's rule (tools punish.window_counts): reach 'no' leaves an unpunished window out
        return not (x.get("check_note") or "").startswith("wiki disagrees") and not (not punished(x) and x.get(col) == "no")
    if has_reach:
        out["windows_rule"] = ("block punishes at close range. windows: stand-still (a starter reaches from where the player stood; close_punish_pct); "
                               "windows_with_movement: a starter reaches after walking, forward dashing or (with a Drive bar) Drive Rushing in first "
                               "(close_punish_mv_pct); windows_all: every blocked move at -5 or worse before the reach check")
    else:
        out["windows_rule"] = "every blocked move at -5 or worse (this snapshot predates the reach check columns, 2026-12-18)"
    for rg in ("close",):   # T-158: ranged (mid) windows stay internal
        xs = [x for x in mine if x["range"] == rg]
        still = [x for x in xs if counted(x, "reach_still")] if has_reach else xs
        moving = [x for x in xs if counted(x, "reach_moving")] if has_reach else xs
        pct = lambda ws: round(100 * sum(punished(x) for x in ws) / len(ws), 1) if ws else None
        out["block_punishes"] = {"windows": len(still), "punished": sum(punished(x) for x in still), "punished_pct": pct(still),
                   **({"windows_with_movement": len(moving), "punished_pct_with_movement": pct(moving), "windows_all": len(xs)} if has_reach else {}),
                   "instead": dict(Counter(x["result"] for x in xs if not punished(x)).most_common(6)),
                   "buttons_pressed_instead": dict(Counter(x["action"] for x in xs if x["action"] and not punished(x)).most_common(6))}
    slim = ("when", "set_key", "move", "adv", "distance_squares", "range", "result", "action", "check_note")
    out["missed_block_punishes"] = [{k: x[k] for k in slim} for x in mine if x["range"] == "close" and not punished(x)][-limit:]
    out["unsafe_moves_they_threw_out"] = dict(Counter(x["move"] for x in given).most_common(10))
    out["of_those_punished"] = sum(punished(x) for x in given)
    if has_starter:
        out["punish_starters"] = _punish_starters([x for x in mine if punished(x)], limit)
    return out


def _punish_starters(xs, limit=10):
    """Punish starter chosen vs best available over the player's punished windows (pooled: optimal / judged, gap / judged;
    the registry's punish_starter_optimal_pct and punish_damage_gap)."""
    judged = [x for x in xs if x["starter_verdict"] in ("optimal", "suboptimal")]

    def summary(js):
        n = len(js)
        return {"judged": n, "optimal_pct": round(100 * sum(x["starter_verdict"] == "optimal" for x in js) / n, 1) if n else None,
                "damage_gap_per_punish": round(sum(x["damage_gap"] or 0 for x in js) / n) if n else None}
    out = {**summary(judged), "unknown": sum(x["starter_verdict"] == "unknown" for x in xs),
           "unknown_why": dict(Counter(("a starter with unknown reach or startup would beat it" if "would beat it" in (x["verdict_note"] or "") else x["verdict_note"])
                                       for x in xs if x["starter_verdict"] == "unknown").most_common(5)),
           "by_window": {lab: summary([x for x in judged if x["adv_band"] == b]) for b, lab in PUNISH_BANDS}}
    adv = lambda x: x["adv_used"]
    out["starters_used"] = {lab: dict(Counter(_mv(x["defender_char"], x["punish_starter"]) for x in judged if x["adv_band"] == b).most_common(6))
                            for b, lab in PUNISH_BANDS}
    worst = sorted((x for x in judged if x["starter_verdict"] == "suboptimal"), key=lambda x: -(x["damage_gap"] or 0))[:limit]
    out["biggest_misses"] = [{"when": x["when"], "set_key": x["set_key"], "blocked": f"{x['move']} ({adv(x):+d})" if adv(x) is not None else x["move"],
                              "punished_with": _mv(x["defender_char"], x["punish_starter"]), "damage": x["punish_damage"],
                              "best_starter": _mv(x["defender_char"], x["best_starter"]), "best_route": x["best_route"], "best_damage": x["best_damage"],
                              "meterless_best": _mv(x["defender_char"], x["best_meterless_starter"]), "meterless_best_damage": x["best_meterless_damage"],
                              "damage_gap": x["damage_gap"]} for x in worst]
    out["definitions"] = ("Judged = punished windows with the advantage known (measured, or judged on a value we don't ship), the punish linked frame-exact to its combo and a "
                          "library route that reaches. Best = the highest-value library route (median punish-counter damage, else counter hit, else clean hit, "
                          "2+ uses) the punisher could start: startup within the window, in reach on a frame the attacker was grounded, the same Drive / super "
                          "as the player spent. Suboptimal = a better starter beat the one used by 15% of its value and 300 damage; unknown = only a starter "
                          "whose reach or startup isn't known would have. damage_gap = best minus the damage dealt (starter and execution together). "
                          "The wiki's advantage isn't shipped (T-179): a window judged on it (the capture didn't show the advantage) counts in judged "
                          "and optimal_pct, but shows no advantage on its blocked move and has no window band, so by_window and starters_used leave it out.")
    return out


def combo_routes(pid, sets, starter=None, top=25):
    keys = [x["set_key"] for x in sets]
    if not keys: return {"sets": 0}
    q, p = _in("k", keys)
    try:
        cs = rows(f"""select route, character, sum(n) n, sum(kills) kills, sum(damage) damage, sum(drive_before) drive, sum(super_before) sup,
                             sum(carry) carry, sum(side_switches) sw from combo_route_summary where set_key in {q} and player_id=:pid
                      group by route, character""", pid=pid, **p)
    except Exception:
        return {"note": "this snapshot has no combo routes (published before 2026-12-03)"}
    if starter: cs = [c for c in cs if c["route"].split(" > ")[0].strip().lower() == starter.strip().lower()]
    by_start = defaultdict(lambda: [0, 0])
    for c in cs: s = c["route"].split(" > ")[0].strip(); by_start[s][0] += c["n"]; by_start[s][1] += c["damage"] or 0
    r = sorted(cs, key=lambda c: -c["n"])[:top]
    return {"sets": len(keys), "combos": sum(c["n"] for c in cs),
            "starters": [{"starter": k, "combos": v[0], "avg_damage": round(v[1] / v[0]) if v[0] else None} for k, v in sorted(by_start.items(), key=lambda x: -x[1][0])[:15]],
            "routes": [{"route": c["route"], "character": c["character"], "n": c["n"], "kills": c["kills"], "avg_damage": round((c["damage"] or 0) / c["n"]),
                        "avg_drive_before": round((c["drive"] or 0) / c["n"], 1), "avg_super_before": round((c["sup"] or 0) / c["n"], 1),
                        "avg_carry": round((c["carry"] or 0) / c["n"], 2), "side_switches": c["sw"]} for c in r]}


GOOD = ("clean hit", "counter hit", "punish counter", "throw", "reversal")


def decision_presses(pid, sets, top_moves=6):
    keys = [x["set_key"] for x in sets]
    if not keys: return {"sets": 0}
    q, p = _in("k", keys)
    try:
        ps = rows(f"select ctx, move, outcome, n, damage from press_summary where set_key in {q} and player_id=:pid", pid=pid, **p)
    except Exception:
        return {"note": "this snapshot has no press outcomes (published before 2026-12-03)"}
    R = sum(_rounds(keys).values()) or 1
    out = {"sets": len(keys), "rounds": R, "presses_per_round": round(sum(x["n"] for x in ps) / R, 2), "by_situation": []}
    for ctx in sorted({x["ctx"] for x in ps}, key=lambda c: -sum(x["n"] for x in ps if x["ctx"] == c)):
        xs = [x for x in ps if x["ctx"] == ctx]; n = sum(x["n"] for x in xs)
        oc = Counter(); dm = 0
        for x in xs: oc[x["outcome"]] += x["n"]; dm += x["damage"] or 0
        bad = sum(v for k, v in oc.items() if k.startswith("got") or k == "whiff punished")
        mv = defaultdict(lambda: [0, 0, 0])
        for x in xs:
            mv[x["move"]][0] += x["n"]; mv[x["move"]][1] += x["n"] if x["outcome"] in GOOD else 0
            mv[x["move"]][2] += x["n"] if (x["outcome"].startswith("got") or x["outcome"] == "whiff punished") else 0
        out["by_situation"].append({"situation": ctx, "per_round": round(n / R, 2), "landed_pct": round(100 * sum(oc[g] for g in GOOD) / n), "blocked_pct": round(100 * oc["blocked"] / n),
                                    "whiffed_pct": round(100 * oc["whiffed / nothing"] / n), "parried_pct": round(100 * oc["parried"] / n), "got_hit_pct": round(100 * bad / n),
                                    "net_damage_per_press": round(dm / n), "top_moves": [{"move": m, "share_pct": round(100 * v[0] / n), "landed_pct": round(100 * v[1] / v[0]),
                                                                                           "got_hit_pct": round(100 * v[2] / v[0])} for m, v in sorted(mv.items(), key=lambda t: -t[1][0])[:top_moves]]})
    return out


def fireball_rushes(pid, sets):
    keys = [x["set_key"] for x in sets]
    if not keys: return {"sets": 0}
    q, p = _in("k", keys)
    try:
        fr = rows(f"select * from fireball_rushes where set_key in {q} and player_id=:pid", pid=pid, **p)
    except Exception:
        return {"note": "this snapshot has no fireball_rushes (published before 2026-12-03)"}
    R = sum(_rounds(keys).values()) or 1
    def summ(xs):
        n = len(xs)
        if not n: return {"n": 0}
        bars = sum(x["drive_bars"] or 0 for x in xs)
        return {"n": n, "per_round": round(n / R, 2), "net_per": round(sum(x["net"] or 0 for x in xs) / n), "dealt_per": round(sum(x["dealt"] or 0 for x in xs) / n),
                "taken_per": round(sum(x["taken"] or 0 for x in xs) / n), "drive_bars_per": round(bars / n, 2),
                "net_per_bar": round(sum(x["net"] or 0 for x in xs) / bars) if bars else None, "contact": dict(Counter(x["contact"] for x in xs).most_common())}
    fdr = [x for x in fr if x["kind"] == "fdr"]; raw = [x for x in fr if x["kind"] == "raw"]
    return {"sets": len(keys), "rounds": R, "fireball_drive_rush": summ(fdr), "other_raw_drive_rush": summ(raw),
            "by_fireball_state": {s: summ([x for x in fdr if x["state"] == s]) for s in ("blocked", "neutral", "hit")},
            "od_fireball": summ([x for x in fdr if x["od"]]), "light_or_normal_fireball": summ([x for x in fdr if not x["od"]])}


def wins_vs_losses(pid, sets):
    won = [x for x in sets if x["won"] == 1]; lost = [x for x in sets if x["won"] == 0]
    a, b = pool(pid, won), pool(pid, lost)
    out = {"won": {k: a.get(k) for k in ("sets", "games", "rounds")}, "lost": {k: b.get(k) for k in ("sets", "games", "rounds")}}
    if won and lost:
        out["rows"] = [{"metric": r["metric"], "in_wins": r["a"], "in_losses": r["b"], "diff": r["diff"]} for r in compare(a, b)]
        out["opponents_in_wins_vs_losses"] = [{"metric": k, "in_wins": a["opponents_vs_me"].get(k), "in_losses": b["opponents_vs_me"].get(k)}
                                              for k in ("decision_presses", "damage_per_press", "counter_hits", "throws", "raw_drive_rush", "anti_air_pct")]
        out["taken_by_situation_in_wins"] = a["taken_by_situation"]; out["taken_by_situation_in_losses"] = b["taken_by_situation"]
    return out


def per_pair_metrics(set_rows, pid=None):
    """{(set_key, player_id): metrics} for many player-sets at once (a few queries, not one pool() per set). set_rows need
    set_key, games_won, games_lost and player_id (or pass pid for one player's sets)."""
    pairs = {(x["set_key"], pid if pid is not None else x["player_id"]) for x in set_rows}
    if not pairs: return {}
    rounds = _rounds({k for k, _ in pairs}); st = _stats(pairs); rs = _resources(pairs)
    games = {x["set_key"]: (x["games_won"] or 0) + (x["games_lost"] or 0) for x in set_rows}
    out = {}
    for k, p in pairs:
        s = st[(k, p)]
        m = _metrics(s, rs[(k, p)], rounds[k] or 1, games.get(k) or 1)
        out[(k, p)] = m
    return out


def baseline_compare(pid, recent, base_rows, base_pid=None, keys=None):
    """Recent window vs a baseline: pooled values, difference, the baseline's per-set spread, and a flag where the recent
    mean sits outside what a window of this size would usually show (|diff| > 2 x per-set sd / sqrt(recent sets))."""
    keys = key_metrics(keys)
    a = pool(pid, recent)
    if base_pid is not None:
        b = pool(base_pid, base_rows)
    else:
        b = pool_group(base_rows)
    per = per_pair_metrics(base_rows, base_pid)
    n = max(1, len(recent)); out = []
    for k in keys:
        x, y = a["me"].get(k) if a.get("me") else None, b["me"].get(k) if b.get("me") else None
        vals = [m[k] for m in per.values() if m.get(k) is not None]
        sd = pstdev(vals) if len(vals) >= 3 else None
        diff = round(x - y, 3) if x is not None and y is not None else None
        flag = None
        if diff is not None and sd:
            z = diff / (sd / math.sqrt(n))
            flag = "higher than usual" if z >= 2 else "lower than usual" if z <= -2 else None
        out.append({"metric": k, "recent": x, "baseline": y, "diff": diff, "baseline_per_set_sd": round(sd, 3) if sd else None, "flag": flag})
    return a, b, out


def group_stats(group, character=None, band=None, context=None, keys=None):
    """A baseline group's pooled metrics and per-set spread, without a player: everyone on a character ('character'),
    notable players on a character or overall ('notables'), an MR band ('mr_band'), or every set ('all'). For comparing
    numbers from somewhere else (e.g. the caller's own local sf6.db) with the same definitions."""
    keys = key_metrics(keys)
    if group == "character":
        if not character: return {"error": "group 'character' needs a character"}
        base = _group_sets(character=character, context=context); what = f"everyone on {character}"
    elif group == "notables":
        base = _group_sets(character=character, pids=notable_ids(), context=context); what = "notable players" + (f" on {character}" if character else "")
    elif group == "mr_band":
        if not band: return {"error": "group 'mr_band' needs a band (see site_info for the band ids)"}
        base = _group_sets(character=character, band=band, context=context); what = f"MR band {band}" + (f" on {character}" if character else "")
    elif group == "all":
        base = _group_sets(character=character, context=context); what = "every reviewed player-set" + (f" on {character}" if character else "")
    else:
        return {"error": "group must be character, notables, mr_band or all"}
    p = pool_group(base)
    if not p.get("me"): return {"group": what, "sets": 0, "note": "no sets"}
    per = per_pair_metrics(base)
    rows_ = []
    for k in keys:
        vals = sorted(m[k] for m in per.values() if m.get(k) is not None)
        rows_.append({"metric": k, "pooled": p["me"].get(k), "per_set_sd": round(pstdev(vals), 3) if len(vals) >= 3 else None,
                      "per_set_p25": vals[len(vals) // 4] if vals else None, "per_set_median": vals[len(vals) // 2] if vals else None,
                      "per_set_p75": vals[(3 * len(vals)) // 4] if vals else None, "n_sets": len(vals)})
    return {"group": what, "sets": p["sets"], "players": p["players"], "rounds": p["rounds"], "rows": rows_,
            "how_to_compare": "For a window of n sets with pooled value x: diff = x - pooled; it is unusual when |diff| > 2 * per_set_sd / sqrt(n) "
                              "(the same test compare_to_baseline uses). Per-round rates unless the metric ends in _pct."}


# ---- 2026-12-03 (second batch): cache, similar players, trends, predictions, habits, observations, timelines, matchups, reference

# Remember results per snapshot (the published data can't change under a snapshot id). One cache for the app since
# 2026-12-17 (app/cache.py: computed once when requests overlap, least recently used dropped, older snapshots dropped).
from ..cache import cached


group_stats = cached(group_stats)   # the group pools are the slow part of group_stats
_char_usage = cached(_char_usage)   # move_usage's character averages

STYLE = ["decision_presses", "press_share_pct", "counter_hits", "punish_counters", "throws", "throw_techs", "anti_air_pct", "perfect_parries",
         "drive_reversals", "raw_drive_rush", "pressure_drive_rush_cancel", "combo_drive_rush_cancel", "after_block_attack_pct",
         "after_block_hold_pct", "wake_up_attack_pct", "wake_up_hold_pct", "od_bars", "drive_impact_bars", "drive_parry_bars", "cornering_pct"]


@cached
def _pool_features(min_sets):
    """{(player_id, character): {metric: value measured against the character's average, standardised}} for pools with
    min_sets+ sets, plus raw values, set counts and the opponents' press share. Same idea as the player archetypes."""
    ps = rows("select set_key, player_id, opp_id, character, games_won, games_lost from player_set")
    ps = [x for x in ps if x["character"] and "/" not in x["character"]]
    pools = defaultdict(list)
    for x in ps: pools[(x["player_id"], x["character"])].append(x)
    pools = {k: v for k, v in pools.items() if len(v) >= min_sets}
    pairs = {(x["set_key"], x["player_id"]) for v in pools.values() for x in v} | {(x["set_key"], x["opp_id"]) for v in pools.values() for x in v}
    rounds = _rounds({k for k, _ in pairs}); st = _stats(pairs); rs = _resources(pairs)
    raw = {}
    for pc, v in pools.items():
        S, O, RS = Counter(), Counter(), Counter()
        for x in v: S.update(st[(x["set_key"], pc[0])]); O.update(st[(x["set_key"], x["opp_id"])]); RS.update(rs[(x["set_key"], pc[0])])
        R = sum(rounds[x["set_key"]] for x in v) or 1; G = sum((x["games_won"] or 0) + (x["games_lost"] or 0) for x in v) or 1
        raw[pc] = _metrics(S, RS, R, G, len(v))   # press_share_pct from the registry (T-181)
    if len(raw) < 3: return {}, raw, {pc: len(v) for pc, v in pools.items()}
    chars = defaultdict(list)
    for pc in raw: chars[pc[1]].append(pc)
    avg = lambda xs: mean(xs) if xs else 0.0
    rel = {}
    for pc, m in raw.items():
        peers = chars[pc[1]] if len(chars[pc[1]]) >= 3 else list(raw)
        rel[pc] = {k: (m[k] - avg([raw[q][k] for q in peers if raw[q][k] is not None])) if m[k] is not None else None for k in STYLE}
    sd = {k: (pstdev(v) if len(v := [r[k] for r in rel.values() if r[k] is not None]) >= 2 else 0) or 1 for k in STYLE}
    z = {pc: {k: (r[k] / sd[k] if r[k] is not None else 0.0) for k in STYLE} for pc, r in rel.items()}
    return z, raw, {pc: len(v) for pc, v in pools.items()}


def similar_players(pid, character=None, top=10, min_sets=5, same_character=False):
    z, raw, n = _pool_features(min_sets)
    if not z: return {"note": f"too few players with {min_sets}+ sets on one character to compare styles"}
    mine = [pc for pc in z if pc[0] == pid and (not character or pc[1].lower() == character.lower())]
    if not mine: return {"note": f"no pool with {min_sets}+ sets for this player" + (f" on {character}" if character else "")}
    me = max(mine, key=lambda pc: n[pc])
    names = {r["player_id"]: r["name"] for r in rows("select player_id, name from players")}
    try: pa = {(r["player_id"], r["character"]): r["archetype"] for r in rows("select player_id, character, archetype from player_archetype")}
    except Exception: pa = {}
    out = []
    for pc, v in z.items():
        if pc[0] == pid or (same_character and pc[1] != me[1]): continue
        d = math.sqrt(sum((v[k] - z[me][k]) ** 2 for k in STYLE))
        shared = sorted(((k, z[me][k]) for k in STYLE if z[me][k] * v[k] > 0 and abs(z[me][k]) >= 0.7 and abs(v[k]) >= 0.7), key=lambda t: -abs(t[1]))
        out.append({"player_id": pc[0], "name": names.get(pc[0]), "character": pc[1], "sets": n[pc], "distance": round(d, 2), "player_archetype": pa.get(pc),
                    "shared_traits": [f"{'more' if s > 0 else 'less'} {k.replace('_', ' ')} than their character's average" for k, s in shared[:4]]})
    out.sort(key=lambda r: r["distance"])
    mine_traits = sorted(((k, z[me][k]) for k in STYLE), key=lambda t: -abs(t[1]))[:6]
    return {"player": {"player_id": pid, "name": names.get(pid), "character": me[1], "sets": n[me], "player_archetype": pa.get(me),
                       "standout_traits": [{"metric": k, "z_vs_character": round(s, 2)} for k, s in mine_traits]},
            "pools_compared": len(z) - len(mine), "how": "Style = behaviour against the character's own average (z-scores); distance = Euclidean over "
            + ", ".join(STYLE) + ". Smaller is more alike.", "similar": out[:top]}


def spectra_trend(pid, character=None, bucket="month", sets_per_bucket=10):
    sets = select_sets(pid, character)
    if not sets: return {"note": "no sets"}
    if bucket == "month":
        groups = defaultdict(list)
        for x in sets: groups[(x["played_date"] or "?")[:7]].append(x)
        buckets = sorted(groups.items())
    else:
        buckets = [(f"sets {i + 1}-{min(i + sets_per_bucket, len(sets))}", sets[i:i + sets_per_bucket]) for i in range(0, len(sets), sets_per_bucket)]
    keys = [x["set_key"] for x in sets]; q, p = _in("k", keys)
    sp = defaultdict(dict)
    for r in rows(f"select set_key, axis, score from spectra where player_id=:pid and set_key in {q}", pid=pid, **p):
        if r["score"] is not None and r["axis"] not in ("Variety", "Space", "Drive spending", "Composure", "Adaptability", "Press value", "Cash-in"): sp[r["set_key"]][r["axis"]] = r["score"]   # internal (2026-12-17) and dropped axes
    axes = sorted({a for d in sp.values() for a in d})
    per = per_pair_metrics(sets, pid)
    stat_keys = ["decision_presses", "damage_per_press", "counter_hits", "anti_air_pct", "whiff_punish_pct", "close_punish_pct", "lethal_pct", "after_block_attack_pct", "burnouts"]
    out = []
    for label, xs in buckets:
        dec = [x for x in xs if x["won"] is not None]
        row = {"bucket": label, "sets": len(xs), "won": sum(1 for x in dec if x["won"]), "lost": sum(1 for x in dec if not x["won"]),
               "first": xs[0]["played_date"], "last": xs[-1]["played_date"],
               "mr_median": sorted(x["mr"] for x in xs if x["mr"])[len([x for x in xs if x["mr"]]) // 2] if any(x["mr"] for x in xs) else None,
               "spectra": {a: round(mean(v), 2) for a in axes if (v := [sp[x["set_key"]][a] for x in xs if a in sp[x["set_key"]]])}}
        P = pool(pid, xs)
        row["stats"] = {k: P["me"].get(k) for k in stat_keys}
        out.append(row)
    return {"sets": len(sets), "bucket": bucket, "buckets": out,
            "note": "Spectra are 1-5 per set (against the player's character), averaged per bucket. Space and Drive spending are internal (set pages only) and left out. Buckets under 5 sets are hints."}


def _latest_mr(pid):
    r = one("select latest_mr, latest_league from player_profile where player_id=:p", p=pid)
    return (r or {}).get("latest_mr"), (r or {}).get("latest_league")


def predict_set(a, b):
    names = {r["player_id"]: r["name"] for r in rows("select player_id, name from players where player_id in (:a, :b)", a=a, b=b)}
    if a not in names or b not in names: return {"error": "player not found", "status": 404}
    ma, la = _latest_mr(a); mb, lb = _latest_mr(b)
    odds = None
    if ma and mb:
        pg = 1 / (1 + 10 ** ((mb - ma) / 400.0)); qg = 1 - pg
        odds = {"game": round(pg, 3), "ft2": round(pg * pg * (1 + 2 * qg), 3), "ft3": round(pg ** 3 * (1 + 3 * qg + 6 * qg * qg), 3),
                "mr_at_stake_for_a": {"win": round(16 * (1 - pg)), "loss": -round(16 * pg)}}
    h = [x for x in rows("select set_key, played_date, won, character, opp_character, games_won, games_lost from player_set where player_id=:a and opp_id=:b order by played_date", a=a, b=b)]
    def form(pid):
        s = select_sets(pid, last_n=10); d = [x for x in s if x["won"] is not None]
        return {"last_sets": len(s), "won": sum(1 for x in d if x["won"]), "lost": sum(1 for x in d if not x["won"])}
    try: pa = {(r["player_id"]): r for r in rows("select player_id, character, archetype, secondary, sets from player_archetype where player_id in (:a, :b) order by sets", a=a, b=b)}
    except Exception: pa = {}
    fav = None
    if odds: fav = names[a] if odds["ft2"] >= 0.5 else names[b]
    conf = None
    if odds:
        q = max(odds["ft2"], 1 - odds["ft2"]); conf = "High" if q >= 0.75 else "Medium" if q >= 0.6 else "Low"
    return {"a": {"player_id": a, "name": names[a], "mr": ma, "league": la, "form": form(a), "player_archetype": pa.get(a)},
            "b": {"player_id": b, "name": names[b], "mr": mb, "league": lb, "form": form(b), "player_archetype": pa.get(b)},
            "mr_odds_for_a": odds, "favourite": fav, "confidence_from_mr": conf,
            "head_to_head": {"sets": len(h), "a_won": sum(1 for x in h if x["won"] == 1), "b_won": sum(1 for x in h if x["won"] == 0), "sets_list": h[-10:]},
            "how_to_read": "MR odds are Elo with K=16 (as sfbuff). In SHOTOKAN's graded predictions, FT2 odds under 0.6 played like coin flips, and bigger "
                           "gaps favoured the higher MR more than the formula says; the higher-MR player wins about two sets in three. Head-to-head history, "
                           "matchup and recent form are the reasons to go against the odds. MR is each player's latest reviewed MR, so it may be stale."}


def habit_search(text, kind=None, area=None, limit=30):
    like = f"%{text.strip()}%" if text else "%"
    r = rows("""select h.player_id, p.name, h.kind, h.area, h.habit, h.times, h.fix, h.confidence, h.set_key, s.played_date, ps.character
                from habits h join players p using (player_id) join set_summary s using (set_key)
                left join player_set ps on ps.set_key = h.set_key and ps.player_id = h.player_id
                where (h.habit like :t or h.area like :t or h.fix like :t)""", t=like)
    if kind: r = [x for x in r if (x["kind"] or "").lower() == kind.lower()]
    if area: r = [x for x in r if area.lower() in (x["area"] or "").lower()]
    by = defaultdict(list)
    for x in r: by[x["player_id"]].append(x)
    out = []
    for pid, xs in by.items():
        xs.sort(key=lambda x: x["played_date"] or "")
        out.append({"player_id": pid, "name": xs[0]["name"], "sets_with_it": len({x["set_key"] for x in xs}), "kinds": dict(Counter(x["kind"] for x in xs)),
                    "characters": dict(Counter(x["character"] for x in xs if x["character"])), "latest": {k: xs[-1][k] for k in ("played_date", "kind", "area", "habit", "fix", "set_key")}})
    out.sort(key=lambda o: -o["sets_with_it"])
    return {"query": text, "matches": len(r), "players": len(out), "results": out[:limit]}


def search_observations(text, topic=None, limit=15):
    like = f"%{text.strip()}%"
    r = rows("select obs_id, written_at, topic, title, body, supersedes from observations where (title like :t or body like :t) order by written_at desc, obs_id desc", t=like)
    if topic: r = [x for x in r if (x["topic"] or "").lower() == topic.lower()]
    def snip(b):
        i = (b or "").lower().find(text.strip().lower())
        return ("…" if i > 120 else "") + (b or "")[max(0, i - 120): i + 280].replace("\n", " ") + "…"
    return {"query": text, "found": len(r), "results": [{"id": x["obs_id"], "date": x["written_at"], "topic": x["topic"], "title": x["title"],
                                                        "supersedes": x["supersedes"], "snippet": snip(x["body"])} for x in r[:limit]]}


def round_timeline(set_key, game_no=1, round_no=1):
    g = one("select replay_id, p1_player_id, p2_player_id, p1_char, p2_char, round_winners from games where set_key=:k and game_no=:g", k=set_key, g=game_no)
    if not g: return {"error": "no such set or game", "status": 404}
    names = {r["player_id"]: r["name"] for r in rows("select player_id, name from players where player_id in (:a, :b)", a=g["p1_player_id"], b=g["p2_player_id"])}
    hs = rows("""select round_timer, attacker_id, victim_id, damage, starter, hits_in_combo, hit_kind, anti_air, situation, lens, victim_move,
                        drive_spent, super_spent, knockdown, kd_adv, corner_dist from hits where replay_id=:r and round=:n""", r=g["replay_id"], n=round_no)
    ev = rows("select round_timer, player_id, type, note from events where replay_id=:r and round=:n", r=g["replay_id"], n=round_no)
    items = [{"t": h["round_timer"], "kind": "hit", "who": names.get(h["attacker_id"]), "to": names.get(h["victim_id"]), "starter": h["starter"],
              "hits": h["hits_in_combo"], "damage": h["damage"], "hit_kind": h["hit_kind"], "anti_air": bool(h["anti_air"]), "situation": h["situation"],
              "victim_lens": h["lens"], "victim_was_doing": h["victim_move"], "drive_spent": h["drive_spent"], "super_spent": h["super_spent"],
              "knockdown": h["knockdown"], "kd_adv": h["kd_adv"]} for h in hs]
    items += [{"t": e["round_timer"], "kind": e["type"], "who": names.get(e["player_id"]), "note": e["note"]} for e in ev]
    items.sort(key=lambda x: -(x["t"] if x["t"] is not None else -1))   # the round timer counts down
    w = [x.strip() for x in (g["round_winners"] or "").split(",")]
    hp = {names.get(g["p1_player_id"]): 0, names.get(g["p2_player_id"]): 0}
    for h in hs: hp[names.get(h["victim_id"])] = hp.get(names.get(h["victim_id"]), 0) + (h["damage"] or 0)
    return {"set_key": set_key, "game": game_no, "round": round_no, "replay_id": g["replay_id"],
            "players": {names.get(g["p1_player_id"]): g["p1_char"], names.get(g["p2_player_id"]): g["p2_char"]},
            "round_winner": w[round_no - 1] if 0 < round_no <= len(w) else None, "damage_taken": hp, "events": items,
            "note": "Times are the round timer (99 down to 0), written @t. Damage counts white (recoverable) health a hit cashed in."}


def _matchup_games(ps, char_a, char_b, context=None, band=None):
    """([games won by the char_a side, by the char_b side], {set keys}) over decided games where char_a played char_b, by each
    game's own characters (tools T-152 Q3), with the context / band filters on the char_a player's player_set row. A mirror
    counts every game from both sides, as the set rows did."""
    side = {(x["set_key"], x["player_id"]): x for x in ps}
    won, keys = [0, 0], set()
    for g in rows("""select set_key, p1_player_id as a, p2_player_id as b, p1_char as ca, p2_char as cb, winner_player_id as w
                     from games where winner_player_id is not null"""):
        for me, c, oc in ((g["a"], g["ca"], g["cb"]), (g["b"], g["cb"], g["ca"])):
            if (c or "").lower() != char_a.lower() or (oc or "").lower() != char_b.lower(): continue
            x = side.get((g["set_key"], me))
            if x is None or (context == "ranked" and x["context"] != "ranked") or (band and x["band"] != band): continue
            won[0 if g["w"] == me else 1] += 1; keys.add(g["set_key"])
    return won, keys


def character_matchup(char_a, char_b, context=None, band=None, top=10):
    ps = rows("select set_key, player_id, opp_id, character, opp_character, won, games_won, games_lost, band, context from player_set")
    ok = lambda c, want: want.lower() in [x.strip().lower() for x in (c or "").split("/")]
    sel = [x for x in ps if ok(x["character"], char_a) and ok(x["opp_character"], char_b)]
    if context == "ranked": sel = [x for x in sel if x["context"] == "ranked"]
    if band: sel = [x for x in sel if x["band"] == band]
    # games by the characters played in each game (tools T-152 Q3): a set with a mid-set switch counts each game under
    # its own matchup; the set-level numbers (metrics, sets won) stay with the sets' own characters
    gw, mixed = _matchup_games(ps, char_a, char_b, context, band)
    mixed -= {x["set_key"] for x in sel}
    if not sel and not mixed: return {"note": f"no reviewed sets of {char_a} against {char_b}"}
    if not sel:
        return {"matchup": f"{char_a} vs {char_b}", "sets": 0, "sets_with_switch": len(mixed), "games_won_by_a": gw[0], "games_won_by_b": gw[1],
                "note": f"Only played in sets where a player switched character mid-set ({len(mixed)}): games are counted, set-level numbers aren't."}
    dec = [x for x in sel if x["won"] is not None]
    a = pool_group(sel); b = pool_group([dict(x, player_id=x["opp_id"]) for x in sel])
    keys = list({x["set_key"] for x in sel} | mixed); q, p = _in("k", keys)
    hs = rows(f"select attacker_char, victim_char, damage, starter, lens, hit_kind from hits where set_key in {q}", **p)
    def starters(att, vic):
        c = defaultdict(lambda: [0, 0])
        for h in hs:
            if (h["attacker_char"] or "").lower() == att.lower() and (h["victim_char"] or "").lower() == vic.lower():
                c[h["starter"]][0] += h["damage"] or 0; c[h["starter"]][1] += 1
        return [{"starter": k, "damage": v[0], "hits": v[1]} for k, v in sorted(c.items(), key=lambda t: -t[1][0])[:top]]
    def lenses(vic, att):
        c = Counter()
        for h in hs:
            if (h["victim_char"] or "").lower() == vic.lower() and (h["attacker_char"] or "").lower() == att.lower(): c[h["lens"] or "None"] += h["damage"] or 0
        t = sum(c.values()) or 1
        return [{"lens": k, "share_pct": round(100 * v / t, 1)} for k, v in c.most_common(8)]
    names = {r["player_id"]: r["name"] for r in rows("select player_id, name from players")}
    pl = Counter(x["player_id"] for x in sel)
    return {"matchup": f"{char_a} vs {char_b}", "sets": len(sel), "sets_with_switch": len(mixed), "games_won_by_a": gw[0], "games_won_by_b": gw[1],
            "sets_won_by_a": sum(1 for x in dec if x["won"]), "sets_won_by_b": sum(1 for x in dec if not x["won"]),
            "a_metrics": {k: a["me"].get(k) for k in key_metrics()}, "b_metrics": {k: b["me"].get(k) for k in key_metrics()},
            "a_top_starters": starters(char_a, char_b), "b_top_starters": starters(char_b, char_a),
            "a_takes_damage_from": lenses(char_a, char_b), "b_takes_damage_from": lenses(char_b, char_a),
            "a_players": [{"name": names.get(k), "sets": v} for k, v in pl.most_common(8)],
            "note": "Mirror matches count both sides. Few sets or one player dominating the sample make it a read on those players, not the matchup."}


NOT_MEASURED = "not measured yet"
FRAME_NOTE = ("Measured from SHOTOKAN's replay captures, not taken from a frame data wiki. startup: the 10th percentile of the "
              "frame a move's first hit landed on, over the combos it opened (startup_combos of them, 3+). reach_squares: how "
              "far the button made contact, centre to centre in training-room squares (90th percentile, max, contacts); "
              "reach_vs_move_squares: the same, only hits on an opponent who was attacking (as when whiff punishing). cancel: "
              "times the button was followed in a combo route / times by a Drive Rush cancel, special or super. poke_class: a "
              "hand mark (poke / other) where one is set. block_adv, active and recovery: from the move property reference "
              "(measured, see measured_note) where it has the move, else \"not measured yet\": say so rather than filling them "
              "in. measured: every field of the move property reference for the move(s), with sample counts and the few / "
              "carried_from / changed_in / varies marks.")


def _frame_move(x, measured=()):
    sq, NM = _squares, NOT_MEASURED
    # the measured move with this input or label (schema 1.12, T-114): its block advantage replaces "not measured yet"
    mm = next((m for m in measured or () if not m.get("variant_of") and x["move"] in (m["input"], m["label"])), None)
    out = {"move": x["move"],
           "startup": x["startup"] if x["startup"] is not None else NM,
           "startup_combos": x["startup_n"],
           "reach_squares": {"p90": sq(x["reach_p90"]), "max": sq(x["reach_max"]), "contacts": x["reach_n"]} if x["reach_p90"] is not None else NM,
           "reach_vs_move_squares": ({"p90": sq(x["reach_vs_move_p90"]), "max": sq(x["reach_vs_move_max"]), "contacts": x["reach_vs_move_n"]}
                                     if x["reach_vs_move_p90"] is not None else NM),
           "cancel": {"followed": x["cancel_followed"], "cancelled": x["cancel_cancelled"]} if x["cancel_followed"] is not None else NM,
           "block_adv": (mm["fields"].get("block_adv") or NM) if mm else NM,
           "active": (mm["fields"].get("active") or NM) if mm else NM, "recovery": (mm["fields"].get("recovery") or NM) if mm else NM}
    if x["poke_class"]: out["poke_class"] = x["poke_class"]
    return out


# --- the move property reference (schema 1.12, T-114): measured from the captures, keyed by the game's action id ----------
MOVE_NOTE = ("Measured from SHOTOKAN's replay captures (not a frame data wiki), per move id on the patch shown. startup: the "
             "first frame that made contact (a projectile move: the frame the projectile appears); active: from the frames "
             "later hits connected on (where the samples cover every active frame); total and recovery: on contact, the "
             "whiff value in brackets when it differs (notation, e.g. 23(26)); len_whiff / len_hit / len_block "
             "(normals): the total frames when the move whiffs, hits and is blocked, given with 10+ presses agreeing 90%+; recovery = total - startup - active "
             "+ 1 (a projectile move: frames after it appears). block_adv / hit_adv: the normal value, a clean hit on the "
             "move's first active frame (not meaty, counter hit, punish counter, Drive Rush or vs burnout); other states come "
             "from it by formula (see formula). varies 'height': an air normal, value = the typical advantage, range = what "
             "the height gave; varies 'spacing': a special, typical (median) and best case. damage: the whole move as a "
             "combo's first move, the normal value (counter hit and punish counter by formula, see damage_formula); drive / super: gauge units (10,000 = one Drive bar); kd_adv*: knockdown advantage. few: "
             "few samples (under 3 clean first-frame samples, or under 80% agreeing; distances under 30): don't quote it as "
             "the move's value; value null = no clean first-frame sample yet (never filled in from a meaty). carried_from: "
             "the newest patch doesn't have 3 agreeing samples yet, so the value is from that older patch; changed_in: the "
             "patch notes changed the move and it isn't re-measured yet. Invincibility, armor and boxes are not measured "
             "yet: say so rather than filling them in.")
FORMULA = ("Other states come from the normal value by formula: counter hit +2 and punish counter +4, on hit only (a blocked "
           "move can't counter hit); out of a Drive Rush +4, on block and on hit; they add up (a punish counter out of a Drive "
           "Rush is +8). The formula holds while the hit leaves the opponent standing: a counter hit or punish counter that "
           "knocks down, crumples, launches, spins or wall splats is its own result.")
DAMAGE_FORMULA = ("Counter hit and punish counter damage come from the normal damage by formula: 1.2 times, on a counter hit "
                  "and on a punish counter alike (Cammy 2HP: 700, 840 on both). On most multi-hit moves only the first hit is "
                  "raised. A counter hit or punish counter that launches into extra hits is its own result.")
# T-130: the tools' internal fields; derive/reference.py keeps them out of the snapshot, and the API drops them from an older one
INTERNAL_FIELDS = {"whiff_id", "ch_adv", "pc_adv", "block_adv_dr", "hit_adv_dr", "block_adv_burnout", "meaty_block_adv", "meaty_hit_adv",
                   "effect_hit", "effect_ch", "effect_pc", "damage_ch", "damage_pc", "drive_damage_pc"}
ADV_FIELDS = ("block_adv", "hit_adv")
DIST_FIELDS = ("reach", "reach_vs_move")


def _move_field(f, x):
    """One move_frames row -> its API form (reach in training-room squares)."""
    sq = (lambda v: _squares(v) if isinstance(v, (int, float)) else v) if f in DIST_FIELDS else (lambda v: v)
    out = {"value": sq(x["value"]), "n": x["n"]}
    if x["agree"] is not None and f not in DIST_FIELDS: out["agree"] = x["agree"]
    varies = x.get("varies")   # schema 1.13 (T-128); an older snapshot has no column
    if f in DIST_FIELDS:
        if x["hi"] is not None: out["max"] = sq(x["hi"])
    elif varies:
        out["varies"] = varies
        if x["lo"] is not None and x["hi"] is not None: out["range"] = [x["lo"], x["hi"]]
        if varies == "spacing": out["typical"], out["best"] = x["value"], x["hi"]
    elif f in ADV_FIELDS and x.get("varies", "") is None:
        pass   # 1.13: the normal value is one number (the old 'later active frames' range is gone)
    elif x["lo"] is not None and x["hi"] is not None and x["lo"] != x["hi"]:
        out["range"] = [x["lo"], x["hi"]]
    if x["few"]: out["few"] = True
    if x["carried_from"]: out["carried_from"] = x["carried_from"]
    if x["changed_in"]: out["changed_in"] = x["changed_in"]
    if x["was"] is not None: out["was"] = sq(x["was"])
    if x["new_value"] is not None: out["new"] = {"value": sq(x["new_value"]), "n": x["new_n"]}
    return out


def _xy(contact, whiff):
    """'23(26)': on contact (on whiff); '23' when they match or the whiff is unknown; '(26)' with only the whiff known."""
    if contact is None and whiff is None: return None
    if contact is None: return f"({whiff})"
    if whiff is None or whiff == contact: return f"{contact}"
    return f"{contact}({whiff})"


def _has_moves():
    try:
        return bool(rows("select name from sqlite_master where type='table' and name='move_list'"))
    except Exception:
        return False


def _norm_name(x):
    return _re.sub(r"[^a-z0-9]", "", (x or "").lower())


def measured_moves(character, move=None):
    """[move dicts] from move_list / move_frames for a character (name or slug), optionally one move: an input ('2MK'), a
    label ('Spiral Arrow (H)') or a label without strength ('Spiral Arrow': every version)."""
    if not _has_moves():
        return None, []
    chars = [x["character"] for x in rows("select distinct character from move_list")]
    ch = next((c for c in chars if _norm_name(c) == _norm_name(character)), None)
    if not ch:
        return None, []
    ml = rows("select * from move_list where character=:c order by ord", c=ch)
    ff = defaultdict(dict)
    for x in rows("select * from move_frames where character=:c", c=ch):
        if x["field"] in INTERNAL_FIELDS:
            continue   # T-130: an older snapshot's per-state values (by formula now)
        ff[x["move_id"]][x["field"]] = _move_field(x["field"], x)
    out = []
    for m in ml:
        fields = ff.get(m["move_id"], {})
        # X(Y) (T-128): the value on contact with the whiff value in brackets when it differs
        for k in ("total", "recovery"):
            c, w = fields.get(k), fields.get(f"{k}_whiff")
            if c or w:
                (c or w)["notation"] = _xy(c["value"] if c else None, w["value"] if w else None)
        d = {"move_id": m["move_id"], "input": m["input"], "label": m["label"], "kind": m["kind"], "patch": m["patch"],
             "starts": m["starts"], "fields": fields}
        for k in ("strength", "variant_of", "changed_in"):
            if m[k] is not None: d[k] = m[k]
        if m["modern_share"]: d["modern_share"] = m["modern_share"]
        out.append(d)
    if move:
        q = move.strip().lower()
        base = _re.sub(r" \((l|m|h|od)\)$", "", q)
        hit = [d for d in out if (d["input"] or "").lower() == q or (d["label"] or "").lower() == q]
        if not hit:
            hit = [d for d in out if _re.sub(r" \((l|m|h|od)\)$", "", (d["label"] or "").lower()) == base]
        out = hit
    return ch, out


@cached
def moves_page(slug):
    """GET /characters/{slug}/moves: the character's measured moves (the site's moves page), or None."""
    ch, mv = measured_moves(slug)
    if not ch:
        return None
    meta = {x["k"]: _j_loads(x["v"]) for x in rows("select k, v from move_frames_meta")}
    return {"character": ch, "patch": mv[0]["patch"] if mv else None, "patches": meta.get("patches"), "built": meta.get("built"),
            "thresholds": meta.get("thresholds"), "not_measured": meta.get("not_measured") or [], "moves": mv, "note": MOVE_NOTE,
            "formula": meta.get("formula") or FORMULA, "damage_formula": meta.get("damage_formula") or DAMAGE_FORMULA,
            "hit_confirm": confirms.windows(ch)}   # T-313; None in a snapshot from before 1.16


def _j_loads(v):
    import json as _json
    try:
        return _json.loads(v)
    except (TypeError, ValueError):
        return None


def frame_data(character, move=None):
    """SHOTOKAN's own frame data (schema 1.11, T-118): measured startup, reach, reach vs a move, cancel, poke class; nothing
    from the wiki or FAT. An older snapshot's table held the wiki's values and isn't served."""
    try:
        cols = {x["name"] for x in rows("select name from pragma_table_info('frame_data')")}
        if cols and "move" not in cols:
            return {"note": "this snapshot's frame data is from before schema 1.11 and isn't served; the next publish has SHOTOKAN's measured values"}
        r = rows("select * from frame_data where lower(character)=lower(:c)", c=character)
        al = rows("select label, input from frame_data_alias where lower(character)=lower(:c)", c=character)
    except Exception:
        return {"note": "this snapshot has no frame data (published before 2026-12-03, or no frame_data_dir in the publish config)"}
    _mch, measured = measured_moves(character, move)
    if not r and not measured: return {"character": character, "moves": [], "note": f"{NOT_MEASURED}: no SHOTOKAN frame data for {character}"}
    if not r:
        return {"character": character, "moves": [], "measured": measured, "note": MOVE_NOTE, "formula": FORMULA,
                "damage_formula": DAMAGE_FORMULA}
    if move:
        m = move.strip().lower()
        inp = next((a["input"] for a in al if a["label"].lower() == m or m.startswith(a["label"].lower())), None)
        # an alias like 236?K stands for the L / M / H versions and OD (the button doubled: 236KK)
        cands = {inp.lower()} if inp and "?" not in inp else ({inp.replace("?", x).lower() for x in "LMH"} | {(inp.replace("?", "") + inp[-1]).lower()} if inp else set())
        r = [x for x in r if x["move"].lower() == m or x["move"].lower() in cands or m in x["move"].lower()]
        exact = [x for x in r if x["move"].lower() == m]   # a measured label ("Spiral Arrow (H)") or an input ("2MK")
        if exact:
            r = exact
        elif inp and "?" in inp:   # "Spiral Arrow (H)" / "(OD)": keep that version only
            for tag, x in (("(l)", "L"), ("(m)", "M"), ("(h)", "H"), ("(od)", None)):
                if tag in m:
                    want = (inp.replace("?", "") + inp[-1]) if x is None else inp.replace("?", x)
                    r = [y for y in r if y["move"].lower() == want.lower()] or r
                    break
        if not r and not measured:
            return {"character": character, "move": move, "moves": [], "aliases": {a["label"]: a["input"] for a in al},
                    "note": f"{NOT_MEASURED}: SHOTOKAN has no measured frame data for {move}. " + FRAME_NOTE}
    out = {"character": character, "source": r[0]["source"] if r else None, "aliases": {a["label"]: a["input"] for a in al},
           "moves": [_frame_move(x, measured) for x in r], "note": FRAME_NOTE}
    if measured:
        out["measured"] = measured
        out["measured_note"] = MOVE_NOTE
        out["formula"] = FORMULA
        out["damage_formula"] = DAMAGE_FORMULA
    return out


def combo_library(character, starter=None, position=None, max_drive=None, max_super=None, killed_only=False, top=25):
    import json as _j
    try:
        r = rows("select * from combo_library where lower(character)=lower(:c)", c=character)
    except Exception:
        return {"note": "this snapshot has no combo library (published before 2026-12-03, or no combo_library_dir in the publish config)"}
    if starter: r = [x for x in r if (x["starter"] or "").lower() == starter.lower()]
    if position: r = [x for x in r if (x["position"] or "").lower() == position.lower()]
    if max_drive is not None: r = [x for x in r if (x["drive"] or 0) <= max_drive]
    if max_super is not None: r = [x for x in r if (x["super"] or 0) <= max_super]
    if killed_only: r = [x for x in r if x["killed"]]
    r.sort(key=lambda x: -(x["best"] or 0))
    return {"character": character, "routes": len(r), "top": [{"route": x["route"], "starter": x["starter"], "position": x["position"], "drive_bars": x["drive"],
            "super_bars": x["super"], "stocks": x["stocks"], "seen": x["seen"], "killed": x["killed"], "best_damage": x["best"],
            "damage_by_starter_type": _j.loads(x["damage_json"] or "{}"), "max_distance_squares": _squares(x["max_dist"]), "oki": _j.loads(x["oki_json"] or "{}")} for x in r[:top]],
            "note": "The route library the lethal check uses: routes landed 2+ times in the reviewed sets. Drive: DRC 3 bars, DR 1, each OD move 2."}


# --- special strengths and round openers (shog, 2026-12-09; work/proposals/concept-ideas.md) ---------------------------------
import re as _re

STRENGTH_RE = _re.compile(r"^(?P<base>.+?) \((?P<st>L|M|H|OD)(?:[,)].*)?$")   # 'Cannon Spike (L)', 'Sun Flare (H, 1 stock)'
STRENGTH_CTX = {"vs a jump": "anti-air", "wake-up": "wake-up", "after blocking": "after blocking", "neutral close": "neutral",
                "neutral mid": "neutral", "neutral far": "neutral", "own pressure": "pressure / oki", "oki": "pressure / oki",
                "after a hit": "pressure / oki", "air button": "air"}
STRENGTHS = ("L", "M", "H", "OD")


def _split_strength(label):
    m = STRENGTH_RE.match((label or "").strip())
    return (m["base"], m["st"]) if m else (None, None)


def _strength_counts(pairs_or_pid, keys):
    """{special: {context: Counter(strength)}} from decision presses (press_summary) and combo steps after the starter
    (combo_route_summary). pairs_or_pid: a player id, or a set of (set_key, player_id) pairs."""
    q, p = _in("k", keys)
    one_pid = pairs_or_pid if isinstance(pairs_or_pid, int) else None
    pairs = None if one_pid is not None else pairs_or_pid
    who = "and player_id=:pid" if one_pid is not None else ""
    out = defaultdict(lambda: defaultdict(Counter))
    for x in rows(f"select set_key, player_id, ctx, move, n from press_summary where set_key in {q} {who}", **p, **({"pid": one_pid} if one_pid is not None else {})):
        if pairs is not None and (x["set_key"], x["player_id"]) not in pairs: continue
        b, st = _split_strength(x["move"])
        if b: out[b][STRENGTH_CTX.get(x["ctx"], x["ctx"])][st] += x["n"]
    for x in rows(f"select set_key, player_id, route, n from combo_route_summary where set_key in {q} {who}", **p, **({"pid": one_pid} if one_pid is not None else {})):
        if pairs is not None and (x["set_key"], x["player_id"]) not in pairs: continue
        for step in (x["route"] or "").split(" > ")[1:]:
            b, st = _split_strength(step)
            if b: out[b]["in combos"][st] += x["n"]
    return out


def _mix(c):
    n = sum(c.values())
    return {"n": n, **{f"{s}_pct": round(100 * c[s] / n) for s in STRENGTHS if c[s]}} if n else {"n": 0}


@cached
def _char_strengths(character):
    allp = _group_sets(character=character)
    keys = list({x["set_key"] for x in allp})
    return _strength_counts({(x["set_key"], x["player_id"]) for x in allp}, keys) if keys else {}


def special_strengths(pid, sets, character=None, min_uses=5):
    """Which strength (L / M / H / OD) of each special the player uses, by situation: anti-air (pressed against a jump),
    wake-up, after blocking, neutral, pressure / oki, air, and in combos (any step after the starter). Strength comes from the
    inputs (analyzer, 2026-12-09). With a character, each special also gets the character-wide mix for comparison."""
    keys = [x["set_key"] for x in sets]
    if not keys: return {"sets": 0}
    try:
        mine = _strength_counts(pid, keys)
    except Exception:
        return {"note": "this snapshot has no press or combo summaries (published before 2026-12-03)"}
    pool = _char_strengths(character) if character else {}
    specials = []
    for b, by in mine.items():
        tot = sum((c for c in by.values()), Counter())
        if sum(tot.values()) < min_uses: continue
        row = {"special": b, "overall": _mix(tot), "by_situation": {ctx: _mix(c) for ctx, c in sorted(by.items(), key=lambda t: -sum(t[1].values()))}}
        if b in pool:
            row["character_avg"] = {ctx: _mix(c) for ctx, c in pool[b].items() if ctx in by}
        specials.append(row)
    specials.sort(key=lambda r: -r["overall"]["n"])
    return {"sets": len(keys), "character": character, "specials": specials,
            "note": "anti-air = pressed against a jump (some are juggles or trades); in combos = combo steps after the starter"}


OPENER_GOOD = ("clean hit", "counter hit", "punish counter", "throw", "reversal")


def _opener_block(xs):
    n = len(xs)
    if not n: return {"rounds": 0}
    by = defaultdict(list)
    for x in xs: by[x["move"]].append(x)
    def st(ys):
        k = len(ys); oc = Counter(y["outcome"] for y in ys)
        bad = sum(v for o, v in oc.items() if o.startswith("got") or o == "whiff punished")
        return {"n": k, "share_pct": round(100 * k / n), "landed_pct": round(100 * sum(oc[g] for g in OPENER_GOOD) / k),
                "blocked_pct": round(100 * oc["blocked"] / k), "got_hit_pct": round(100 * bad / k),
                "net_damage": round(sum((y["damage"] or 0) for y in ys) / k)}
    top = sorted(by.items(), key=lambda t: -len(t[1]))
    return {"rounds": n, "most_common_share_pct": round(100 * len(top[0][1]) / n), **{k: v for k, v in st(xs).items() if k not in ("n", "share_pct")},
            "openers": [{"move": m, **st(ys)} for m, ys in top[:8]]}


def round_openers(pid, sets):
    """The first decision press of each round (in its first ~4 seconds), for the player and for opponents against the player:
    which move, how often, and how it went (landed, blocked, got hit, net damage per round start). A first press can be a
    reaction to the opponent's first move, so these aren't all pure choices."""
    keys = [x["set_key"] for x in sets]
    if not keys: return {"sets": 0}
    q, p = _in("k", keys)
    try:
        xs = rows(f"select * from round_openers where set_key in {q} and (player_id=:pid or opp_id=:pid)", pid=pid, **p)
    except Exception:
        return {"note": "this snapshot has no round_openers (published before 2026-12-09)"}
    me = [x for x in xs if x["player_id"] == pid]; them = [x for x in xs if x["opp_id"] == pid]
    vs = defaultdict(Counter)
    for x in me: vs[x["move"]][x["opp_move"] or "nothing yet"] += 1
    return {"sets": len(keys), "mine": _opener_block(me), "opponents_vs_me": _opener_block(them),
            "what_opponents_opened_with_against_my_openers": {m: dict(c.most_common(4)) for m, c in sorted(vs.items(), key=lambda t: -sum(t[1].values()))[:5]}}
