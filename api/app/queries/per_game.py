"""Per round average for one player over a filtered window, computed live from the snapshot (2026-12-12; per game until
T-181, 2026-12-22, grill Q4).

The player page's Per round section normally reads the numbers built at publish (publish/derive/player_character.py
per_game_for). This module computes the same fields when the page adds a filter publish doesn't precompute: the
opponent's character ("my Mai against Ryu"). Each number is the registry metric of its key (snapshot metric_defs,
app/metrics.py value(): counts per round, rates pooled), the same keys and rounding as per_round_values in publish; lethal_pct
over the lethal_chances rows of the kept games. The module keeps its name (the route is /players/{id}/per-game).

The opponent's character is matched per game where game_stats exist (the opponent's own row for that game carries the
character they played), so a mid-set character switch splits correctly. Sets reviewed before game_stats existed fall
back to the set's opponent character and whole-set stats, as publish does.
"""
import datetime
from collections import defaultdict
from statistics import mean

from ..db import rows
from .. import metrics as M
from .stats import select_sets, _in

# the Summary's registry keys, as publish/derive/player_character.py PR (T-181)
PR = ("throws", "throw_techs", "anti_airs", "counter_hits", "punish_counters", "raw_drive_rush", "burnouts", "perfect_parries",
      "after_block_attack_pct", "wake_up_attack_pct", "anti_air_pct", "whiff_punish_pct", "lethal_pct")
CF = {"counter_hits": "cf_counter_hits", "punish_counters": "cf_punish_counters"}


def per_round_values(m):
    """{key: value} for PR from summed counters m (counts to 2 decimals, rates whole), plus the tiles' samples."""
    out = {}
    for k in PR:
        d = M.get(k); v = M.value(d, m) if d else None
        out[k] = None if v is None else round(v, 0 if d["kind"] == "rate" else 2)
    out.update(jump_ins_free=int(m.get("jump_ins_free", 0)), whiff_chances=int(m.get("whiff_chances", 0)), rounds=int(m.get("rounds", 0)))
    if out["rounds"]:
        out["per"] = "round"
    return out


def per_game_value(m, k, games, nd=1):
    """Per game (the head-to-head page): counter hits / punish counters over the games with counter flags (T-61)."""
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


def _games_by_set(pid, keys):
    """{set_key: [(my character, opponent's character, won 1 / 0 / None)]} per game in order, from games (tools T-152)."""
    if not keys:
        return {}
    ink, kp = _in("k", keys)
    out = defaultdict(list)
    for g in rows(f"""select set_key, p1_player_id as a, p2_player_id as b, p1_char as ca, p2_char as cb, winner_player_id as w
                      from games where set_key in {ink} order by set_key, game_no""", **kp):
        if pid not in (g["a"], g["b"]):
            continue
        me, op = (g["ca"], g["cb"]) if g["a"] == pid else (g["cb"], g["ca"])
        out[g["set_key"]].append((me, op, None if g["w"] is None else int(g["w"] == pid)))
    return out


def _matches(gs, character, opp_character):
    """The games of one set (from _games_by_set) the filters keep."""
    return [x for x in gs if (not character or (x[0] or "").lower() == character.lower())
            and (not opp_character or (x[1] or "").lower() == opp_character.lower())]


def sets_by_game(pid, character=None, opp_character=None):
    """(the player's sets with at least one game on `character` against `opp_character`, {set_key: games of the set}): the
    characters are each game's own (tools T-152: a player can switch mid-set), so a set where the opponent played Chun-Li
    for one game and Elena after is found under both. Sets whose games have no characters match on the set's labels."""
    every = select_sets(pid)
    gbs = _games_by_set(pid, [s["set_key"] for s in every])
    lab = {s["set_key"] for s in select_sets(pid, character, opp_character=opp_character)}
    out = []
    for s in every:
        gs = gbs.get(s["set_key"]) or []
        if any(x[0] and x[1] for x in gs):
            if _matches(gs, character, opp_character): out.append(s)
        elif s["set_key"] in lab:
            out.append(s)
    return out, gbs


def opponent_characters(pid, character=None):
    """[{character, sets}] the player has faced (on `character` when given), most sets first; by the characters played in
    each game (T-152), so a set counts under every opponent character met in it."""
    n = defaultdict(int)
    sets, gbs = sets_by_game(pid, character)
    for s in sets:
        gs = [x for x in gbs.get(s["set_key"]) or [] if x[0] and x[1]]
        met = {x[1] for x in _matches(gs, character, None)} if gs else {x.strip() for x in (s["opp_character"] or "").split("/") if x.strip()}
        for c in met:
            n[c] += 1
    return [{"character": c, "sets": k} for c, k in sorted(n.items(), key=lambda x: (-x[1], x[0]))]


def per_game(pid, character=None, opp_character=None, window="all", today=None):
    """Per-game numbers, the damage pie and the record over the player's sets on `character` (optional) against
    `opp_character` (optional), in a window: all, recent10 (the last 10 matching sets) or last7 (the 7 days before today).
    None when no set matches."""
    sets, gbs = sets_by_game(pid, character, opp_character)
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
        # one row per player and game (every game has a 'games' counter); the counters are summed in SQL below (T-236: loading
        # them all was 1.1 million rows for a player with 1,250 games, 10+ s on the server)
        gs = rows(f"select set_key, replay_id, player_id, character from game_stats where metric='games' and replay_id in {inr}", **rp)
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
    if keep:
        kin, kpp = _in("g", sorted(keep))
        for r in rows(f"""select metric, sum(value) as value from game_stats where player_id=:p and replay_id in {kin}
                          and not (metric >= 'taken_' and metric < 'taken`') group by metric""", p=pid, **kpp):
            if r["metric"] == "games": games += r["value"] or 0
            else: m[r["metric"]] += r["value"] or 0
    share = defaultdict(list); dmg = defaultdict(float)
    # the damage pie's rows for every set; the other counters only for sets without game_stats
    st = rows(f"""select set_key, metric, value from set_stats where player_id=:p and set_key in {ink}
                  and metric >= 'taken_' and metric < 'taken`'""", p=pid, **kp)
    bare = [k for k in keys if k not in covered]
    if bare:
        bin_, bp = _in("b", bare)
        st += rows(f"""select set_key, metric, value from set_stats where player_id=:p and set_key in {bin_}
                       and not (metric >= 'taken_' and metric < 'taken`')""", p=pid, **bp)
    for r in st:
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
    m["lethal_chances"], m["lethals_converted"] = n, int(c)   # the registry's counters (lethal_pct), from the kept games
    pg = per_round_values(m)
    pg.update(games=int(g), sets=len(sets), first=sets[0]["played_date"], last=sets[-1]["played_date"], lethal_chances=n, lethals_converted=int(c),
              lethal_missed_confirm=sum(x["miss_kind"] == "missed confirm" for x in lc),
              lethal_wrong_route=sum(x["miss_kind"] == "wrong route" for x in lc))
    pie = _taken_pie(share, dmg)
    if pie: pg["taken_share"] = pie
    # games by each game's characters for a set with a switch (T-152 Q3); every other set counts its stored score (which
    # includes games missing from the database)
    gwl = [0, 0]
    for s in sets:
        gs = [x for x in gbs.get(s["set_key"]) or [] if x[0] and x[1]]
        if len({x[:2] for x in gs}) > 1:   # a mid-set switch: only the games the filters keep
            for x in _matches(gs, character, opp_character):
                if x[2] is not None: gwl[0 if x[2] else 1] += 1
        else:
            gwl[0] += s["games_won"] or 0; gwl[1] += s["games_lost"] or 0
    pg["record"] = {"sets": len(sets), "won": sum(1 for s in sets if s["won"] == 1), "lost": sum(1 for s in sets if s["won"] == 0),
                    "games_won": gwl[0], "games_lost": gwl[1]}
    return pg
