"""MR bands: how players differ by skill band (docs/pages/mr-bands.md).

The unit is a player-set: one player in one reviewed set, banded by their MR at that set (player_set.band, set at
publish from docs/analysis-methods.md). Since T-181 (2026-12-22, Rule 3) a band's value is pooled the registry's way: the
stored counters summed over the band's player-sets, then the metric's num / den (counts per round, rates 100 x sum(num) /
sum(den)); before it was the mean of per-set values, which let short sets count as much as long ones. The spread beside it is
the median of the band's players' own pooled values (each player's player-sets in the band pooled first), with n
player-sets and the players. A player-set enters a metric when it stores the metric's base counter (its den, else its num).
MR unknown player-sets are left out and counted. `view=others` leaves out the configured player (settings 'me'), whose sets
are most of the data."""
import json
from collections import defaultdict
from statistics import mean, median, pstdev
from ..db import rows, meta_value
from .. import metrics as M
from ..cache import cached, register
from .traits import me_id, HIGH_END, set_stats_for

# (key, fallback label, page group): the page's curated list of registry keys (Rule 3: a page picks which metrics to show;
# kind, num / den and label come from metric_defs, app/metrics.py). The old local kind / source columns went with T-181: the
# 'value' rows (Drive / OD / super bars, press share, the damage-dealt shares, lost rounds with full super) are registry
# metrics with stored counters now (tools shotokan/economy.py). A key the snapshot's registry lacks shows no values.
METRICS = [
    ("decision_presses_pr", "Decision presses per round", "Button economy"),
    ("dmg_per_press", "Damage per decision press", "Button economy"),
    ("press_share", "Share of the set's decision presses (%)", "Button economy"),
    ("damage_dealt_pr", "Damage dealt per round", "Button economy"),
    ("raw_drive_rush", "Raw Drive Rushes", "Drive economy"),
    ("pressure_drive_rush_cancel", "Pressure Drive Rush cancels (on block)", "Drive economy"),
    ("combo_drive_rush_cancel", "Combo Drive Rush cancels (on hit)", "Drive economy"),
    ("drive_reversals", "Drive Reversals", "Drive economy"),
    ("burnouts", "Burnouts", "Drive economy"),
    ("drive_spent_pr", "Drive bars spent per round", "Drive economy"),
    ("od_pr", "Drive bars on OD specials per round", "Drive economy"),
    ("drive_lost_block_pr", "Drive bars lost blocking per round", "Drive economy"),
    ("drive_gain_block_pr", "Drive bars gained on the opponent's block per round", "Drive economy"),
    ("super_pr", "Super bars spent per round", "Drive economy"),
    ("lost_round_full_super", "Lost rounds ended with 3 super bars (%)", "Drive economy"),
    ("throws", "Throws landed", "Offense, pressure and oki"),
    ("tech_whiff_punishes", "Throw techs punished (shimmy punishes)", "Offense, pressure and oki"),
    ("throw_tech_punish_pct", "Throw techs punished, when free to (%)", "Offense, pressure and oki"),
    ("throw_whiff_punishes", "Whiffed throws punished", "Offense, pressure and oki"),
    ("oki_frame_trap_pct", "Oki follow-ups that frame trap (%)", "Offense, pressure and oki"),
    ("oki_gapped_pct", "Oki follow-ups with a gap (%)", "Offense, pressure and oki"),
    ("oki_frame_trap_hit_pct", "Oki frame traps that hit (%)", "Offense, pressure and oki"),
    ("pressure_frame_trap_pct", "Pressure follow-ups that frame trap (%)", "Offense, pressure and oki"),
    ("pressure_gapped_pct", "Pressure follow-ups with a gap (%)", "Offense, pressure and oki"),
    ("pressure_frame_trap_hit_pct", "Pressure frame traps that hit (%)", "Offense, pressure and oki"),
    ("counter_hits", "Counter hits", "Offense, pressure and oki"),
    ("punish_counters", "Punish counters", "Offense, pressure and oki"),
    ("dealt_neutral", "Damage dealt in neutral (%)", "Offense, pressure and oki"),
    ("dealt_pressure", "Damage dealt in pressure (%)", "Offense, pressure and oki"),
    ("dealt_oki", "Damage dealt on oki (%)", "Offense, pressure and oki"),
    ("dealt_punish", "Damage dealt from punishes (%)", "Offense, pressure and oki"),
    ("anti_airs", "Anti-airs", "Defense"),
    ("throw_techs", "Throw techs", "Defense"),
    ("own_tech_whiffs_punished", "Own throw techs punished", "Defense"),
    ("perfect_parries", "Perfect parries", "Defense"),
    ("after_block_hold", "Held block after blocking a string (%)", "Defense"),
    ("after_block_attack_f0", "Pressed on the first free frame after blocking (%)", "Defense"),
    ("press_into_plus_pct", "Pressed after blocking a plus move (%)", "Defense"),
    ("press_into_plus_hit_pct", "Presses into plus that got hit (%)", "Defense"),
    ("press_after_minus_pct", "Pressed after blocking a minus move (%)", "Defense"),
    ("press_after_minus_won_pct", "Presses after minus that hit first (%)", "Defense"),
    ("wake_up_hold", "Held block on wake-up (%)", "Defense"),
    ("wake_up_attack", "Pressed a button on wake-up (%)", "Defense"),
    ("punish_close", "Block punishes: windows punished, stand-still (%)", "Defense"),
    ("anti_air_rate", "Jump-ins anti-aired, when free to (%)", "Defense"),
    ("jump_in_stopped", "Jump-ins stopped (anti-air, parry or landing punish), when free to (%)", "Defense"),
    ("jump_ins_hit", "Jump-ins that hit while free to anti-air", "Defense"),
    ("jump_ins_blocked", "Jump-ins blocked while free to anti-air", "Defense"),
    ("whiff_punish_rate", "Whiff-punish chances converted (%)", "Neutral"),
    ("poke_hit_pct", "Pokes that hit (%)", "Neutral"),
    ("poke_got_hit_pct", "Pokes that got hit (%)", "Neutral"),
    ("neutral_light_hit_pct", "Lights in neutral that hit (%)", "Neutral"),
    ("neutral_cancellable_hit_pct", "Cancellable normals in neutral that hit (%)", "Neutral"),
    ("whiffs_punished", "Own whiffs punished", "Neutral"),
    ("lethal_rate", "Lethal chances converted (%)", "Offense"),
    ("lethal_super_unspent", "Missed lethals with the super unspent", "Offense"),
    ("damage_taken_pr", "Damage taken per round", "Defense"),
]
LENSES = ["Counter-hit at mid range", "Walked in", "Hit walking back", "Hit standing still", "Thrown walking forward", "Thrown walking back", "Thrown standing still", "Jumped in on (no anti-air)", "Jumped", "Blocking, opened up", "Challenging pressure",
          "Challenging okizeme", "Pressed after turn ended", "Own offense beaten by an invincible reversal", "Own offense beaten by a wake-up button",
          "Unsafe move punished", "Drive Rush / Impact checked",   # T-146 (2026-12-20): the reversal lens split in two
          "Whiff punished", "Whiffed throw punished", "Throw tech punished",   # T-254 (2026-12-26): whiff punishes exclude throws
          "Neutral skip"]
SMALL = 15   # fewer player-sets than this: the page dims the band
CONTEXTS = ("ranked", "other", "all")   # ranked sets / everything else (casual, custom room, local, tournament, unknown) / both



def _style(a):
    """A read's set style; a hand-written "Footsies Enjoyer" (the player-archetype name) counts as Fundamentalist."""
    a = (a or "").strip()
    if a.startswith(("Fundamentalist", "Footsies Enjoyer")): return "Fundamentalist"
    return a.split()[0].strip(",/") if a else "Unread"

def context_ok(ctx, want):
    """player_set.context against a filter value: 'ranked', 'other' (not ranked) or 'all'."""
    if want in (None, "", "all"):
        return True
    return (ctx == "ranked") == (want == "ranked")


def _bands():
    b = json.loads(meta_value("bands") or "[]")
    order = [x for x in b if x["id"] == "diamond_below"] + [x for x in b if x["id"] not in ("diamond_below", "unknown")]
    return order


def _stats(vals):
    """Spectra (scores, not registry metrics): the mean of the scores, the median and n."""
    vals = [v for v in vals if v is not None]
    if not vals:
        return None
    m = round(mean(vals), 2)
    return {"value": m, "mean": m, "median": round(median(vals), 2), "n": len(vals)}


def _specs():
    """[(key, definition or None, counters it reads)] for METRICS and the lenses, resolved once per call (2026-12-17: a
    per-row registry lookup re-checked the snapshot file 300k times)."""
    out = []
    for key in [k for k, _l, _g in METRICS] + [f"taken_share: {x}" for x in LENSES]:
        d = M.get(key)
        out.append((key, d, M.counters(key) if d else []))
    return out


def _cell(d, members, st, lensed=None):
    """A band's cell for one metric: pooled over its player-sets that store the metric's base counter, and the median of the
    players' own pooled values. members: [(player_id, (set_key, player_id))]. None when no player-set has the counter."""
    if d is None:
        return None
    base = M.base_of(d)
    need = [x for x in (d.get("num"), d.get("den"), d.get("num2"), d.get("den2")) if x] + (["rounds"] if d["kind"] == "count" and not d.get("den") else [])
    tot, per = defaultdict(float), defaultdict(lambda: defaultdict(float))
    n = 0
    for pid, k in members:
        s = st.get(k)
        if not s or (k not in lensed if lensed is not None else base not in s):   # lenses: a set with any lens row (0 shares aren't stored)
            continue
        n += 1
        for c in need:
            tot[c] += s.get(c, 0); per[pid][c] += s.get(c, 0)
        tot["_sets"] += 1; per[pid]["_sets"] += 1
    if not n:
        return None
    v = M.value(d, tot)
    pv = [x for x in (M.value(d, t) for t in per.values()) if x is not None]
    if v is None:
        return None
    return {"value": round(v, 2), "mean": round(v, 2), "median": round(median(pv), 2) if pv else None, "n": n, "players": len(per),
            "_players": pv}


@cached   # per snapshot (app/cache.py); the common variants are warmed in the background after startup and each publish
def mr_bands(view="all", context="all"):
    bands = _bands()
    ids = [b["id"] for b in bands]
    me = me_id() if view == "others" else None
    ps = rows("select set_key, player_id, opp_id, band, archetype, won, context from player_set")
    ps = [p for p in ps if context_ok(p["context"], context)]
    unknown = sum(1 for p in ps if p["band"] == "unknown")
    ps = [p for p in ps if p["band"] in ids and (me is None or p["player_id"] != me)]
    specs = _specs()
    # only the set_stats counters this page reads (2026-12-17: the table holds ~850 metrics, 2.8M rows), plus which
    # player-sets have damage lenses
    need = {"rounds", "games"}
    for _k, _d, cs in specs:
        need |= set(cs)
    _present, st, lensed = set_stats_for(need, flag_prefix="taken_share: ")

    by_band = defaultdict(list)
    for p in ps:
        by_band[p["band"]].append(p)

    def table(keys, lenses=False):
        out = []
        sp = {k: d for k, d, _c in specs}
        for key, label, group in keys:
            row = {"key": key, "label": label, "group": group, "bands": {}}
            for b in ids:
                row["bands"][b] = _cell(sp.get(key), [(p["player_id"], (p["set_key"], p["player_id"])) for p in by_band.get(b, [])], st,
                                        lensed if lenses else None)
            out.append(row)
        return out

    metrics = table([(k, M.label(k, l), g) for k, l, g in METRICS])
    lenses = table([(f"taken_share: {x}", x, "Damage taken (% of damage taken)") for x in LENSES], lenses=True)
    for r in lenses:   # the page's keys for the lens rows (before T-181: lens:<name>)
        r["key"] = "lens:" + r["key"].split(": ", 1)[1]

    spec = defaultdict(lambda: defaultdict(list))
    keyset = {(p["set_key"], p["player_id"]): p["band"] for p in ps}
    for r in rows("select set_key, player_id, axis, score from spectra"):
        b = keyset.get((r["set_key"], r["player_id"]))
        if b and r["score"] is not None:
            spec[r["axis"]][b].append(r["score"])
    spectra = [{"key": f"spectrum:{ax}", "label": ax, "high_end": HIGH_END.get(ax), "group": "Spectra",
                "bands": {b: _stats(spec[ax].get(b, [])) for b in ids}} for ax in HIGH_END]

    arche = {}
    for b in ids:
        c = defaultdict(int)
        for p in by_band.get(b, []):
            c[_style(p["archetype"])] += 1
        tot = sum(c.values())
        wins = defaultdict(lambda: [0, 0])
        for p in by_band.get(b, []):
            a = _style(p["archetype"])
            if p["won"] is not None:
                wins[a][1] += 1; wins[a][0] += 1 if p["won"] else 0
        arche[b] = [{"archetype": a, "n": n, "pct": round(100 * n / tot) if tot else None,
                     "win_pct": round(100 * wins[a][0] / wins[a][1]) if wins[a][1] else None} for a, n in sorted(c.items(), key=lambda x: -x[1])]

    # biggest differences between neighbouring MR bands (both with SMALL+ player-sets), in units of the metric's spread
    diffs = []
    allrows = metrics + spectra
    for r in allrows:   # the spread: players' own pooled values in every band (spectra: the set scores)
        allv = [x for b in ids for x in ((r["bands"].get(b) or {}).get("_players") or [])] if not r["key"].startswith("spectrum:") else \
            [x for b in ids for x in spec[r["label"]].get(b, [])]
        allv = [x for x in allv if x is not None]
        sd = pstdev(allv) if len(allv) > 2 else 0
        if not sd:
            continue
        mr_ids = [i for i in ids if i != "diamond_below"]   # Under Master is a league group, not a step on the MR ladder (2026-12-09)
        for a, b in zip(mr_ids, mr_ids[1:]):
            x, y = r["bands"].get(a), r["bands"].get(b)
            if x and y and x["n"] >= SMALL and y["n"] >= SMALL:
                diffs.append({"key": r["key"], "label": r["label"], "group": r["group"], "from": a, "to": b,
                              "from_mean": x["value"], "to_mean": y["value"], "effect": round((y["value"] - x["value"]) / sd, 2),
                              "n_from": x["n"], "n_to": y["n"]})
    diffs.sort(key=lambda d: -abs(d["effect"]))

    for r in metrics + lenses:   # the per-player values were for the spread only
        for c in r["bands"].values():
            if c: c.pop("_players", None)
    return {"bands": [{**b, "player_sets": len(by_band.get(b["id"], [])),
                       "players": len({p["player_id"] for p in by_band.get(b["id"], [])})} for b in bands],
            "pooled": True,   # T-181: band values pooled num / den (Rule 3); median = the players' own pooled values
            "unknown_left_out": unknown, "small": SMALL, "view": view, "context": context or "all",
            "metrics": metrics, "lenses": lenses, "spectra": spectra, "archetypes": arche, "biggest_differences": diffs[:12]}


# warmed after startup and after each publish (app/cache.py): the page's default and the MCP tool (ranked) first, then the
# player pages' band medians (all), then the same without the configured player
for _o, (_v, _c) in enumerate((("all", "ranked"), ("all", "all"), ("others", "ranked"), ("others", "all"))):
    register(f"mr_bands {_v} {_c}", lambda _v=_v, _c=_c: mr_bands(_v, _c), order=10 + 20 * (_v == "others") + _o)
