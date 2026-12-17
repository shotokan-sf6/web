"""Per game average for one player over a filtered window, computed live from the snapshot (2026-12-12).

The player page's Per game section normally reads the numbers built at publish (publish/derive/player_character.py
per_game_for). This module computes the same fields when the page adds a filter publish doesn't precompute: the
opponent's character ("my Mai against Ryu"). Keep the fields and the arithmetic in step with per_game_for.

The opponent's character is matched per game where game_stats exist (the opponent's own row for that game carries the
character they played), so a mid-set character switch splits correctly. Sets reviewed before game_stats existed fall
back to the set's opponent character and whole-set stats, as publish does.
"""
import datetime
from collections import defaultdict
from statistics import mean

from ..db import rows
from .stats import select_sets, _in

PG = ("throws", "throw_techs", "anti_airs", "counter_hits", "punish_counters", "raw_drive_rush", "burnouts", "perfect_parries")
# counter hits / punish counters per game only over games whose capture has the counter flags (T-61, 2026-12-16): the
# stored cf_* counters over cf_games; a snapshot from before them (no cf_games) falls back to the old counters per game
CF = {"counter_hits": "cf_counter_hits", "punish_counters": "cf_punish_counters"}


def per_game_value(m, k, games, nd=1):
    if k in CF and "cf_games" in m:
        return round(m.get(CF[k], 0) / m["cf_games"], nd) if m.get("cf_games") else None
    return round(m.get(k, 0) / games, nd)
WINDOWS = ("all", "recent10", "last7")


def _split(s):
    return [c.strip().lower() for c in (s or "").split("/") if c.strip()]


def _taken_pie(share, dmg):
    dmg = {k: v for k, v in dmg.items() if v > 0}
    if dmg:
        tot = sum(dmg.values())
        return [[k, round(100 * v / tot, 1), int(v)] for k, v in sorted(dmg.items(), key=lambda x: -x[1])]
    sh = sorted(((mean(v), k) for k, v in share.items() if v), reverse=True)
    tot = sum(v for v, _ in sh)
    return [[k, round(100 * v / tot, 1), None] for v, k in sh] if tot else None


def opponent_characters(pid, character=None):
    """[{character, sets}] the player has faced (on `character` when given), most sets first."""
    n = defaultdict(int)
    for s in select_sets(pid, character):
        for c in {x.strip() for x in (s["opp_character"] or "").split("/") if x.strip()}:
            n[c] += 1
    return [{"character": c, "sets": k} for c, k in sorted(n.items(), key=lambda x: (-x[1], x[0]))]


def per_game(pid, character=None, opp_character=None, window="all", today=None):
    """Per-game numbers, the damage pie and the record over the player's sets on `character` (optional) against
    `opp_character` (optional), in a window: all, recent10 (the last 10 matching sets) or last7 (the 7 days before today).
    None when no set matches."""
    sets = select_sets(pid, character, opp_character=opp_character)
    if window == "recent10":
        sets = sets[-10:]
    elif window == "last7":
        today = today or datetime.date.today()
        sets = [s for s in sets if s["played_date"] and (today - datetime.date.fromisoformat(s["played_date"][:10])).days < 7]
    if not sets:
        return None
    keys = [s["set_key"] for s in sets]
    ink, kp = _in("k", keys)
    # games the filter keeps: the player's character in that game, and the opponent's character in that game
    # by replay_id, the first column of game_stats' primary key (a set_key filter alone scans the whole table)
    try:   # snapshots without game_stats (older ones, the demo) use whole-set stats, as publish does
        rids = [r["replay_id"] for r in rows(f"select replay_id from games where set_key in {ink}", **kp)]
        inr, rp = _in("r", rids)
        gs = rows(f"select set_key, replay_id, player_id, character, metric, value from game_stats where replay_id in {inr}", **rp)
    except Exception:
        gs = []
    opp_of = {s["set_key"]: s["opp_id"] for s in sets}
    char_in = defaultdict(dict)   # replay_id -> {player_id: character}
    for r in gs:
        char_in[r["replay_id"]][r["player_id"]] = r["character"]
    keep = set()
    for r in gs:
        if r["player_id"] != pid:
            continue
        rid, sk = r["replay_id"], r["set_key"]
        if character and (r["character"] or "").lower() != character.lower():
            continue
        if opp_character and (char_in[rid].get(opp_of[sk]) or "").lower() != opp_character.lower():
            continue
        keep.add(rid)
    m = defaultdict(float); games = 0; covered = {r["set_key"] for r in gs if r["player_id"] == pid}
    for r in gs:
        if r["player_id"] != pid or r["replay_id"] not in keep:
            continue
        if r["metric"] == "games":
            games += r["value"] or 0
        elif not r["metric"].startswith("taken_"):
            m[r["metric"]] += r["value"] or 0
    share = defaultdict(list); dmg = defaultdict(float)
    for r in rows(f"select set_key, metric, value from set_stats where player_id=:p and set_key in {ink}", p=pid, **kp):
        mt = r["metric"]
        if mt.startswith("taken_share:"):
            k = mt.split(": ", 1)[1]
            if k != "Unclear / super": share[k].append(r["value"])
        elif mt.startswith("taken_dmg:"):
            k = mt.split(": ", 1)[1]
            if k != "Unclear / super": dmg[k] += r["value"] or 0
        elif r["set_key"] in covered:
            continue
        elif mt == "games":
            games += r["value"] or 0
        elif not mt.startswith("taken_"):
            m[mt] += r["value"] or 0
    g = games or sum((s["games_won"] or 0) + (s["games_lost"] or 0) for s in sets) or 1
    pct = lambda a, b: round(100 * m.get(a, 0) / m[b]) if m.get(b) else None
    pg = {k: per_game_value(m, k, g) for k in PG}
    pg.update(after_block_attack_pct=pct("after_block_attack", "after_block_n"), wake_up_attack_pct=pct("wake_up_attack", "wake_up_n"),
              anti_air_pct=pct("jump_ins_anti_aired", "jump_ins_free"), jump_ins_free=int(m.get("jump_ins_free", 0)),
              whiff_punish_pct=pct("whiff_punishes", "whiff_chances"), whiff_chances=int(m.get("whiff_chances", 0)), games=int(g),
              sets=len(sets), first=sets[0]["played_date"], last=sets[-1]["played_date"])
    # lethals by the attacker's character, in the kept games (whole sets where no game_stats)
    lsql = f"""select h.replay_id, h.set_key, h.attacker_char, l.converted, l.miss_kind from lethal_chances l join hits h using (hit_id)
               where l.attacker_id=:p and l.set_key in {ink}"""
    try:
        lc = rows(lsql, p=pid, **kp)
    except Exception:   # snapshots without miss_kind / lethal_chances
        lc = []
    lc = [x for x in lc if (x["replay_id"] in keep if x["set_key"] in covered else True)
          and (not character or (x["attacker_char"] or "").lower() == character.lower())]
    n = len(lc); c = sum(x["converted"] or 0 for x in lc)
    pg.update(lethal_pct=round(100 * c / n) if n else None, lethal_chances=n, lethals_converted=int(c),
              lethal_missed_confirm=sum(x["miss_kind"] == "missed confirm" for x in lc),
              lethal_wrong_route=sum(x["miss_kind"] == "wrong route" for x in lc))
    pie = _taken_pie(share, dmg)
    if pie: pg["taken_share"] = pie
    pg["record"] = {"sets": len(sets), "won": sum(1 for s in sets if s["won"] == 1), "lost": sum(1 for s in sets if s["won"] == 0),
                    "games_won": sum(s["games_won"] or 0 for s in sets), "games_lost": sum(s["games_lost"] or 0 for s in sets)}
    return pg
