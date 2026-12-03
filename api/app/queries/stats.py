"""Pooled stats for the MCP server (2026-12-03): the numbers behind the coaching reports, for any player and window.

Every function selects a player's sets (player_set: character, dates, context, opponent character, last N), then pools
the snapshot's per-set tables over them. Rates are per round unless named `_pct` / `_rate`. Opponent numbers (`opp_...`)
come from the same sets, so they describe what the player faced. Sample sizes come with every result; small windows are
hints, not trends."""
import math
from collections import Counter, defaultdict
from statistics import mean, pstdev
from ..db import rows, one

# set_stats metrics pooled per round (sums), and rates built from them
PER_ROUND = ["decision_presses", "presses", "damage_dealt", "damage_taken", "counter_hits", "punish_counters", "throws", "throw_techs",
             "anti_airs", "perfect_parries", "drive_reversals", "raw_drive_rush", "pressure_drive_rush_cancel", "combo_drive_rush_cancel",
             "whiff_drive_rush_cancel", "burnouts", "whiffs"]
RATES = {   # name: (numerator, denominator)
    "after_block_attack_pct": ("after_block_attack", "after_block_n"), "after_block_hold_pct": ("after_block_hold", "after_block_n"),
    "after_block_reversal_timing_pct": ("after_block_attack_f0", "after_block_n"), "after_block_parry_pct": ("after_block_parry", "after_block_n"),
    "after_block_jump_pct": ("after_block_jump", "after_block_n"),
    "wake_up_attack_pct": ("wake_up_attack", "wake_up_n"), "wake_up_hold_pct": ("wake_up_hold", "wake_up_n"),
    "wake_up_reversal_timing_pct": ("wake_up_attack_f0", "wake_up_n"), "wake_up_parry_pct": ("wake_up_parry", "wake_up_n"),
    "wake_up_jump_pct": ("wake_up_jump", "wake_up_n"),
    "anti_air_pct": ("jump_ins_anti_aired", "jump_ins_free"), "close_punish_pct": ("punishes_landed_close", "punish_windows_close"),
    "mid_punish_pct": ("punishes_landed_mid", "punish_windows_mid"), "whiff_punish_pct": ("whiff_punishes", "whiff_chances"),
    "own_whiffs_punished_pct": ("whiffs_punished", "whiffs"), "lethal_pct": ("lethals_converted", "lethal_chances"),
    "cornering_pct": ("cornering_frames", "active_frames"), "cornered_pct": ("cornered_frames", "active_frames"),
}
COUNTS = ["jump_ins_free", "punish_windows_close", "whiff_chances", "lethal_chances", "after_block_n", "wake_up_n"]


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


def _metrics(s, res, R, games):
    """The pooled metric dict from summed set_stats (s) and resources (res) over R rounds."""
    d = lambda a, b: round(a / b, 3) if b else None
    m = {k: d(s[k], R) for k in PER_ROUND}
    m.update({k: (round(100 * s[a] / s[b], 1) if s[b] else None) for k, (a, b) in RATES.items()})
    m.update({f"{k}_n": int(s[k]) for k in COUNTS})
    m["damage_per_press"] = round(s["damage_dealt"] / s["decision_presses"]) if s["decision_presses"] else None
    m["drive_bars_spent"] = d(res["drive_total"], R); m["drive_rush_bars"] = d(res["drive_rush"], R); m["od_bars"] = d(res["od_specials"], R)
    m["drive_impact_bars"] = d(res["drive_impact"], R); m["drive_parry_bars"] = d(res["drive_parry"], R); m["super_bars_spent"] = d(res["super_bars"], R)
    m["drive_lost_blocking"] = d(res["loss_block"], R); m["drive_lost_to_hits"] = d(res["loss_hit"], R)
    m["damage_dealt_per_game"] = round(s["damage_dealt"] / games) if games else None
    m["damage_taken_per_game"] = round(s["damage_taken"] / games) if games else None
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
    me, op = _metrics(S, RS, R, games), _metrics(O, RO, R, games)
    pr = (S["decision_presses"] + O["decision_presses"]) or 1
    me["press_share_pct"] = round(100 * S["decision_presses"] / pr, 1)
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


KEY_METRICS = ["decision_presses", "damage_per_press", "press_share_pct", "counter_hits", "punish_counters", "throws", "throw_techs", "anti_air_pct",
               "perfect_parries", "drive_reversals", "raw_drive_rush", "pressure_drive_rush_cancel", "combo_drive_rush_cancel", "burnouts",
               "after_block_attack_pct", "after_block_hold_pct", "wake_up_attack_pct", "wake_up_hold_pct", "close_punish_pct", "whiff_punish_pct",
               "lethal_pct", "cornering_pct", "cornered_pct", "drive_bars_spent", "od_bars", "super_bars_spent", "damage_dealt_per_game", "damage_taken_per_game"]


def compare(a, b, keys=KEY_METRICS):
    """Side-by-side rows {metric, a, b, diff} from two pool() results' `me` dicts."""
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
    m = _metrics(S, RS, R, games)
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
                             position, converted, damage, route_taken, lethal_route, lethal_route_damage, confidence
                      from lethal_chances where set_key in {q} and (attacker_id=:pid or victim_id=:pid)""", pid=pid, **p)
    except Exception:
        return {"note": "this snapshot has no lethal_chances"}
    mine = [x for x in ls if x["attacker_id"] == pid]; theirs = [x for x in ls if x["victim_id"] == pid]
    missed = sorted([x for x in mine if not x["converted"]], key=lambda x: (x["set_key"], x["replay_id"], x["round"], -(x["round_timer"] or 0)), reverse=True)
    cat = Counter("from a counter hit" if x["hit_kind"] in ("counter hit", "punish counter") else "with super available" if (x["super_before"] or 0) >= 3 else "other"
                  for x in mine if not x["converted"])
    return {"sets": len(keys), "converted": sum(1 for x in mine if x["converted"]), "chances": len(mine),
            "opponents_converted": sum(1 for x in theirs if x["converted"]), "opponents_chances": len(theirs),
            "missed_by_kind": dict(cat), "missed": [{k: x[k] for k in ("set_key", "replay_id", "round", "round_timer", "starter", "hit_kind", "victim_hp", "drive_before",
                                                                       "super_before", "position", "damage", "route_taken", "lethal_route", "lethal_route_damage", "confidence")}
                                                    for x in missed[:limit]]}


def move_usage(pid, sets, character, top=30):
    """Moves per round against the character's average (all player-sets on that character)."""
    keys = [x["set_key"] for x in sets]
    if not keys or not character: return {"note": "needs a character and sets"}
    q, p = _in("k", keys)
    mine = Counter()
    for x in rows(f"select move, n from usage where set_key in {q} and player_id=:pid", pid=pid, **p): mine[x["move"]] += x["n"]
    R = sum(_rounds(keys).values()) or 1
    allp = _group_sets(character=character)
    ak = list({x["set_key"] for x in allp}); pairs = {(x["set_key"], x["player_id"]) for x in allp}
    qa, pa = _in("a", ak)
    avg = Counter()
    for x in rows(f"select set_key, player_id, move, n from usage where set_key in {qa}", **pa):
        if (x["set_key"], x["player_id"]) in pairs: avg[x["move"]] += x["n"]
    RA = sum(_rounds(ak)[x["set_key"]] for x in allp) or 1
    return {"sets": len(keys), "rounds": R, "character": character, "character_rounds": RA,
            "moves": [{"move": m, "per_round": round(n / R, 2), "character_avg": round(avg[m] / RA, 2),
                       "ratio": round((n / R) / (avg[m] / RA), 2) if avg[m] else None} for m, n in mine.most_common(top)]}


def anti_airs(pid, sets):
    keys = [x["set_key"] for x in sets]
    if not keys: return {"sets": 0}
    q, p = _in("k", keys)
    try:
        js = rows(f"""select jumper_id, defender_id, direction, jump_attack, result, defender_free, anti_air_with, opened
                      from jump_ins where set_key in {q} and (jumper_id=:pid or defender_id=:pid)""", pid=pid, **p)
    except Exception:
        return {"note": "this snapshot has no jump_ins (published before 2026-12-03)"}
    de = [j for j in js if j["defender_id"] == pid]; ju = [j for j in js if j["jumper_id"] == pid]
    free = [j for j in de if j["defender_free"]]
    beat = Counter(j["jump_attack"] or "empty jump" for j in free if j["result"] in ("hit", "blocked"))
    return {"sets": len(keys), "as_defender": {"jump_ins": len(de), "free": len(free), "anti_aired": sum(j["result"] == "anti-air" for j in free),
            "anti_air_pct": round(100 * sum(j["result"] == "anti-air" for j in free) / len(free), 1) if free else None,
            "results_when_free": dict(Counter(j["result"] for j in free).most_common()),
            "anti_air_with": dict(Counter(j["anti_air_with"] for j in free if j["result"] == "anti-air" and j["anti_air_with"]).most_common(8)),
            "jump_attacks_that_got_through": [{"jump_attack": k, "n": v} for k, v in beat.most_common(8)],
            "blocked_then_opened_up": sum(1 for j in free if j["result"] == "blocked" and j["opened"])},
            "as_jumper": {"jump_ins": len(ju), "results": dict(Counter(j["result"] for j in ju if j["defender_free"]).most_common())}}


def whiff_punishes(pid, sets, limit=20):
    keys = [x["set_key"] for x in sets]
    if not keys: return {"sets": 0}
    q, p = _in("k", keys)
    try:
        ws = rows(f"""select set_key, round, round_timer, whiffer_id, punisher_id, move, window, distance, result, punish, pressed, best, chance
                      from whiff_windows where set_key in {q} and (whiffer_id=:pid or punisher_id=:pid)""", pid=pid, **p)
    except Exception:
        return {"note": "this snapshot has no whiff_windows (published before 2026-12-03)"}
    mine = [w for w in ws if w["punisher_id"] == pid and w["chance"]]; own = [w for w in ws if w["whiffer_id"] == pid and w["chance"]]
    hit = lambda w: (w["result"] or "").startswith("punished")
    return {"sets": len(keys), "chances": len(mine), "punished": sum(hit(w) for w in mine),
            "missed_by_whiffed_move": dict(Counter(w["move"] for w in mine if not hit(w)).most_common(10)),
            "what_they_did_instead": dict(Counter(w["pressed"] or "nothing" for w in mine if not hit(w)).most_common(8)),
            "own_whiffs_the_opponent_could_punish": len(own), "own_whiffs_punished": sum(hit(w) for w in own),
            "own_whiffed_moves": dict(Counter(w["move"] for w in own).most_common(10)),
            "missed": [w for w in mine if not hit(w)][-limit:]}


def block_punishes(pid, sets, limit=20):
    keys = [x["set_key"] for x in sets]
    if not keys: return {"sets": 0}
    q, p = _in("k", keys)
    try:
        ps = rows(f"""select set_key, round, round_timer, defender_id, attacker_id, move, adv, distance, range, result, action, check_note
                      from punish_windows where set_key in {q} and (defender_id=:pid or attacker_id=:pid)""", pid=pid, **p)
    except Exception:
        return {"note": "this snapshot has no punish_windows (published before 2026-12-03)"}
    mine = [x for x in ps if x["defender_id"] == pid]; given = [x for x in ps if x["attacker_id"] == pid]
    out = {"sets": len(keys)}
    for rg in ("close", "mid"):
        xs = [x for x in mine if x["range"] == rg]
        out[rg] = {"windows": len(xs), "punished": sum((x["result"] or "").startswith("punished") for x in xs),
                   "instead": dict(Counter(x["result"] for x in xs if not (x["result"] or "").startswith("punished")).most_common(6)),
                   "buttons_pressed_instead": dict(Counter(x["action"] for x in xs if x["action"] and not (x["result"] or "").startswith("punished")).most_common(6))}
    out["missed_close"] = [x for x in mine if x["range"] == "close" and not (x["result"] or "").startswith("punished")][-limit:]
    out["unsafe_moves_they_threw_out"] = dict(Counter(x["move"] for x in given).most_common(10))
    out["of_those_punished"] = sum((x["result"] or "").startswith("punished") for x in given)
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


def baseline_compare(pid, recent, base_rows, base_pid=None, keys=KEY_METRICS):
    """Recent window vs a baseline: pooled values, difference, the baseline's per-set spread, and a flag where the recent
    mean sits outside what a window of this size would usually show (|diff| > 2 x per-set sd / sqrt(recent sets))."""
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


def group_stats(group, character=None, band=None, context=None, keys=KEY_METRICS):
    """A baseline group's pooled metrics and per-set spread, without a player: everyone on a character ('character'),
    notable players on a character or overall ('notables'), an MR band ('mr_band'), or every set ('all'). For comparing
    numbers from somewhere else (e.g. the caller's own local sf6.db) with the same definitions."""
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
