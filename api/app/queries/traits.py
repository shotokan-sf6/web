"""What winning players do: compare the winner and the loser of the same set, stat by stat.

Pairing inside a set keeps the opponent, the matchup and the day the same, so a difference says more than comparing
all winners with all losers. Each pair is weighted by the mean MR weight of its two players (player_set.weight,
see docs/analysis-methods.md), so higher-MR sets count for more."""
from collections import defaultdict
from ..db import rows
from .. import metrics as M
from ..cache import cached, register

PER_ROUND = [  # (metric, label, group, lower_is_better); per round since 2026-12-10 (was per game), labels from the metrics registry
    ("throws", "Throws landed", "Offense", False),
    ("combo_drive_rush_cancel", "Combo Drive Rush cancels (cashing in a hit)", "Offense", False),
    ("pressure_drive_rush_cancel", "Pressure Drive Rush cancels (on block)", "Drive", None),
    ("raw_drive_rush", "Raw Drive Rushes", "Drive", None),
    ("drive_reversals", "Drive Reversals", "Drive", None),
    ("burnouts", "Burnouts", "Drive", True),
    ("anti_airs", "Anti-airs", "Defense", False),
    ("throw_techs", "Throw techs", "Defense", False),
    ("perfect_parries", "Perfect parries", "Defense", False),
    ("jump_ins_hit", "Jump-ins that hit while free to anti-air", "Defense", True),
    ("whiffs_punished", "Own whiffs punished", "Neutral", True),
]
RATES = [  # (numerator, denominator, fallback label, group): the label comes from the registry (M.rate_label) when the snapshot has it
    # counter hits / punish counters: per round of the games whose capture has the counter flags (T-61, 2026-12-16)
    ("cf_counter_hits", "cf_rounds", "Counter hits", "Offense"),
    ("cf_punish_counters", "cf_rounds", "Punish counters", "Offense"),
    ("after_block_hold", "after_block_n", "Held block after blocking a string", "Defense"),
    ("after_block_attack_f0", "after_block_n", "Pressed on the first free frame after blocking", "Defense"),
    ("wake_up_hold", "wake_up_n", "Held block on wake-up", "Defense"),
    ("wake_up_attack", "wake_up_n", "Pressed a button on wake-up", "Defense"),
    ("wake_up_jump", "wake_up_n", "Jumped on wake-up", "Defense"),
    ("decision_presses", "press_rounds", "Decision presses per round", "Neutral"),
    ("jump_ins_anti_aired", "jump_ins_free", "Jump-ins anti-aired, when free to", "Defense"),
    ("jump_ins_stopped", "jump_ins_free", "Jump-ins stopped (anti-air, parry or landing punish), when free to", "Defense"),
    ("whiff_punishes", "whiff_chances", "Whiff-punish chances converted", "Neutral"),
    ("lethals_converted", "lethal_chances", "Lethal chances converted", "Offense"),
]
PER_ROUND_DEN = ("press_rounds", "cf_rounds")   # RATES over these bases read per round, not as a share
SITUATIONS = ["neutral", "pressure", "oki", "punish", "defense"]
# 2026-12-17 (T-71; tools/spectra.py, publish/common.py): Composure and Adaptability dropped, Press value and Cash-in folded into
# Button economy / Drive spending as qualifiers, Neutral renamed Jumping, Poke volume added, new Temperament ends
HIGH_END = {"Temperament (defense)": "delay timing", "Temperament (offense)": "respects minus", "Risk tolerance": "high risk",
            "Initiative": "proactive", "Drive spending": "spends",
            "Space": "takes ground", "Jumping": "airborne", "Offense mix": "throws",
            "Defense method": "parries", "Button economy": "busy", "Poke volume": "poke-heavy",
            "Footwork rhythm": "glider", "Direction": "retreater",
            "Neutral posture": "upright", "Gap-closing": "dashes / rushes in", "Escape": "back-dasher"}
INTERNAL = {"Space", "Drive spending"}   # internal spectra: set pages only, left out of player averages (profiles, trends)
SET_ONLY = INTERNAL


def set_stats_for(metrics, flag_prefix=None, player_id=None):
    """Only the given set_stats counters (2026-12-17: the table holds ~850 metrics and 2.8M rows; reading all of it was
    most of the MR bands and traits time). Returns (present, st, flagged): the (set_key, player_id) pairs with any
    set_stats row, {pair: {metric: value or 0}} for the asked metrics, and the pairs with a metric starting with
    flag_prefix (e.g. 'taken_share: ', the damage lenses). player_id limits all three to one player."""
    who, p = ("", {}) if player_id is None else (" and player_id = :pid", {"pid": player_id})
    present, flagged = set(), set()
    lo = flag_prefix or ""
    hi = flag_prefix[:-1] + chr(ord(flag_prefix[-1]) + 1) if flag_prefix else ""
    # one pass over the (set_key, player_id, metric) index; the range is metric like 'prefix%', case-sensitive
    for r in rows(f"select set_key, player_id, max(metric >= :lo and metric < :hi) as f from set_stats where 1{who} "
                  "group by set_key, player_id", lo=lo, hi=hi, **p):
        present.add((r["set_key"], r["player_id"]))
        if r["f"]:
            flagged.add((r["set_key"], r["player_id"]))
    q = {f"m{i}": m for i, m in enumerate(sorted(set(metrics)))}
    st = defaultdict(dict)
    if q:
        # in table order, not through the metric index: fewer page reads here, and the order the old full read had
        for r in rows(f"select set_key, player_id, metric, value from set_stats not indexed "
                      f"where metric in ({', '.join(':' + k for k in q)}){who}", **q, **p):
            st[(r["set_key"], r["player_id"])][r["metric"]] = r["value"] or 0
    return present, st, flagged


def _needed():
    """The set_stats counters the traits rows read."""
    return ({"games", "rounds"} | {m for m, *_ in PER_ROUND} | {x for a, b, *_ in RATES for x in (a, b)}
            | {f"taken_situation_share: {s}" for s in SITUATIONS})


def me_id():
    """The configured player (settings 'me' in the snapshot), or None."""
    r = rows("select p.player_id from settings s join players p on p.name = s.value where s.key = 'me'")
    if not r:
        r = rows("select n.player_id from settings s join player_names n on n.name = s.value where s.key = 'me'")
    return r[0]["player_id"] if r else None


def _pairs():
    sets = rows("""select s.set_key, s.focus_player_id as f, s.opp_player_id as o, s.winner_player_id as w,
                          coalesce(pf.weight, 1) as wf, coalesce(po.weight, 1) as wo
                   from sets s
                   left join player_set pf on pf.set_key = s.set_key and pf.player_id = s.focus_player_id
                   left join player_set po on po.set_key = s.set_key and po.player_id = s.opp_player_id
                   where s.winner_player_id is not null""")
    present, st, _ = set_stats_for(_needed())
    sp = defaultdict(dict)
    for r in rows("select set_key, player_id, axis, score from spectra where score is not null"):
        sp[(r["set_key"], r["player_id"])][r["axis"]] = r["score"]
    RC = M.round_counts()
    out = []
    for s in sets:
        loser = s["o"] if s["w"] == s["f"] else s["f"]
        kw, kl = (s["set_key"], s["w"]), (s["set_key"], loser)
        if kw not in present or kl not in present:   # both players need set_stats rows
            continue
        W, L = st.get(kw, {}), st.get(kl, {})
        if not W.get("games"):
            continue
        rd = W.get("rounds") or RC.get(s["set_key"]) or 1   # stored 'rounds' counter, else counted from games
        out.append(dict(set_key=s["set_key"], weight=(s["wf"] + s["wo"]) / 2, W=W, L=L, games=W["games"], rounds=rd, w=s["w"], l=loser,
                        sW=sp.get((s["set_key"], s["w"]), {}), sL=sp.get((s["set_key"], loser), {})))
    return out


def _row(metric, label, group, vals, unit, better=None):
    """vals: [(winner, loser, weight)]"""
    vals = [v for v in vals if v[0] is not None and v[1] is not None]
    if not vals:
        return None
    tw = sum(w for _, _, w in vals) or 1
    mw = sum(a * w for a, _, w in vals) / tw
    ml = sum(b * w for _, b, w in vals) / tw
    dec = [v for v in vals if v[0] != v[1]]
    hi = sum(w for a, b, w in dec if a > b) / (sum(w for _, _, w in dec) or 1) if dec else None
    return dict(metric=metric, label=label, group=group, unit=unit, n=len(vals), ties=len(vals) - len(dec),
                winner=round(mw, 3), loser=round(ml, 3), diff=round(mw - ml, 3),
                winner_higher=None if hi is None else round(hi, 3), lower_is_better=better)


@cached   # per snapshot (app/cache.py); every view is warmed in the background after startup and each publish
def traits(view="all"):
    """view: 'all' (every decided set), 'others' (sets without the configured player) or 'me' (the configured
    player's own won sets against their lost sets)."""
    me = me_id()
    if view == "me":
        return _my_traits(me)
    P = _pairs()
    if view == "others" and me is not None:
        P = [p for p in P if me not in (p["w"], p["l"])]
    out = []
    for m, label, group, better in PER_ROUND:
        out.append(_row(m, M.label(m, label), group, [(p["W"].get(m, 0) / p["rounds"], p["L"].get(m, 0) / p["rounds"], p["weight"]) for p in P], "per round", better))
    for a, b, label, group in RATES:
        out.append(_row(a, M.rate_label(a, b, label), group, [(p["W"].get(a, 0) / p["W"][b] if p["W"].get(b) else None,
                                           p["L"].get(a, 0) / p["L"][b] if p["L"].get(b) else None, p["weight"]) for p in P],
                        "per round" if b in PER_ROUND_DEN else "share"))
    for s in SITUATIONS:
        k = f"taken_situation_share: {s}"
        out.append(_row(k, f"Damage taken in {s}", "Damage taken", [(p["W"].get(k, 0), p["L"].get(k, 0), p["weight"]) for p in P], "share", True))
    axes = sorted({a for p in P for a in p["sW"]} | {a for p in P for a in p["sL"]})
    for ax in axes:
        out.append(_row(f"spectrum: {ax}", f"{ax} (higher = {HIGH_END[ax]})" if ax in HIGH_END else ax, "Spectra", [(p["sW"].get(ax), p["sL"].get(ax), p["weight"]) for p in P], "score 1-5"))
    out = [r for r in out if r]
    arch = rows("""select archetype, count(*) as n, sum(won) as wins, sum(weight) as w, sum(won * weight) as ww
                   from player_set where archetype is not null and won is not null group by archetype order by n desc""")
    for a in arch:
        a["win_rate"] = round(a["wins"] / a["n"], 3) if a["n"] else None
        w, ww = a.pop("w"), a.pop("ww")
        a["weighted_win_rate"] = round(ww / w, 3) if w else None
    return dict(view=view, me=me, pairs=len(P), rows=out, archetypes=arch)


def _my_traits(me):
    """The configured player's stats in the sets they won against the sets they lost (not paired: each side is the
    MR-weighted mean over those sets). 'winner' / 'loser' hold the won-sets / lost-sets means; winner_higher is None."""
    if me is None:
        return dict(view="me", me=None, pairs=0, won=0, lost=0, rows=[], archetypes=[])
    sets = rows("""select s.set_key, s.winner_player_id = :me as won, coalesce(ps.weight, 1) as w
                   from sets s left join player_set ps on ps.set_key = s.set_key and ps.player_id = :me
                   where s.winner_player_id is not null and :me in (s.focus_player_id, s.opp_player_id)""", me=me)
    _present, st2, _ = set_stats_for(_needed(), player_id=me)
    st = {k: v for (k, _p), v in st2.items()}
    sp = defaultdict(dict)
    for r in rows("select set_key, axis, score from spectra where player_id = :me and score is not null", me=me):
        sp[r["set_key"]][r["axis"]] = r["score"]
    S = [dict(s, W=st.get(s["set_key"], {}), sW=sp.get(s["set_key"], {})) for s in sets if st.get(s["set_key"], {}).get("games")]
    won, lost = [s for s in S if s["won"]], [s for s in S if not s["won"]]

    def mean(group, f):
        v = [(f(s), s["w"]) for s in group]
        v = [x for x in v if x[0] is not None]
        tw = sum(w for _, w in v)
        return (sum(a * w for a, w in v) / tw if tw else None), len(v)

    def row(metric, label, group, f, unit, better=None):
        a, na = mean(won, f)
        b, nb = mean(lost, f)
        if a is None or b is None:
            return None
        return dict(metric=metric, label=label, group=group, unit=unit, n=na + nb, ties=0, n_won=na, n_lost=nb,
                    winner=round(a, 3), loser=round(b, 3), diff=round(a - b, 3), winner_higher=None, lower_is_better=better)

    out = []
    RC = M.round_counts()
    for m, label, group, better in PER_ROUND:
        out.append(row(m, M.label(m, label), group, lambda s, m=m: s["W"].get(m, 0) / (s["W"].get("rounds") or RC.get(s["set_key"]) or 1), "per round", better))
    for a_, b_, label, group in RATES:
        out.append(row(a_, M.rate_label(a_, b_, label), group, lambda s, a_=a_, b_=b_: (s["W"].get(a_, 0) / s["W"][b_]) if s["W"].get(b_) else None,
                       "per round" if b_ in PER_ROUND_DEN else "share"))
    for sit in SITUATIONS:
        k = f"taken_situation_share: {sit}"
        out.append(row(k, f"Damage taken in {sit}", "Damage taken", lambda s, k=k: s["W"].get(k, 0), "share", True))
    for ax in sorted({a for s in S for a in s["sW"]}):
        out.append(row(f"spectrum: {ax}", f"{ax} (higher = {HIGH_END[ax]})" if ax in HIGH_END else ax, "Spectra",
                       lambda s, ax=ax: s["sW"].get(ax), "score 1-5"))
    return dict(view="me", me=me, pairs=len(S), won=len(won), lost=len(lost), rows=[r for r in out if r], archetypes=[])


for _o, _v in enumerate(("all", "others", "me")):   # warmed after startup and after each publish (app/cache.py), after the MR bands defaults
    register(f"traits {_v}", lambda _v=_v: traits(_v), order=20 + _o)
