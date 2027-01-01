"""What winning players do: compare the winner and the loser of the same set, stat by stat.

Pairing inside a set keeps the opponent, the matchup and the day the same, so a difference says more than comparing
all winners with all losers. Each pair is weighted by the mean MR weight of its two players (player_set.weight,
see docs/analysis-methods.md), so higher-MR sets count for more. Since T-181 (2026-12-22, Rule 3) each side's value is pooled
the registry's way, with the weights: sum(w x num) / sum(w x den) over the pairs (metrics looked up by key in metric_defs);
winner_higher stays a per-pair count (the weighted share of sets where the winner's own value was higher)."""
from collections import defaultdict
from sqlalchemy import text
from ..db import engine, rows
from .. import metrics as M
from ..cache import cached, register, shared

# The page's curated registry keys (Rule 3; T-181, 2026-12-22, grill Q3): (key, fallback label, page group). Kind, num / den,
# label and which way is better come from metric_defs (app/metrics.py). Before T-181 two hand lists (PER_ROUND, RATES) held
# their own num / den and the values were MR-weighted means of per-set values; now each side is pooled.
TRAITS = [
    ("throws", "Throws landed", "Offense"),
    ("combo_drive_rush_cancel", "Combo Drive Rush cancels (cashing in a hit)", "Offense"),
    ("counter_hits", "Counter hits", "Offense"),            # per round of the games with counter flags (T-61)
    ("punish_counters", "Punish counters", "Offense"),
    ("lethal_pct", "Lethal chances converted", "Offense"),
    ("pressure_drive_rush_cancel", "Pressure Drive Rush cancels (on block)", "Drive"),
    ("raw_drive_rush", "Raw Drive Rushes", "Drive"),
    ("drive_reversals", "Drive Reversals", "Drive"),
    ("burnouts", "Burnouts", "Drive"),
    ("anti_airs", "Anti-airs", "Defense"),
    ("throw_techs", "Throw techs", "Defense"),
    ("perfect_parries", "Perfect parries", "Defense"),
    ("jump_ins_hit", "Jump-ins that hit while free to anti-air", "Defense"),
    ("after_block_hold_pct", "Held block after blocking a string", "Defense"),
    ("after_block_reversal_timing_pct", "Pressed on the first free frame after blocking", "Defense"),
    ("wake_up_hold_pct", "Held block on wake-up", "Defense"),
    ("wake_up_attack_pct", "Pressed a button on wake-up", "Defense"),
    ("wake_up_jump_pct", "Jumped on wake-up", "Defense"),
    ("anti_air_pct", "Jump-ins anti-aired, when free to", "Defense"),
    ("jump_in_stopped_pct", "Jump-ins stopped (anti-air, parry or landing punish), when free to", "Defense"),
    ("decision_presses", "Decision presses per round", "Neutral"),
    ("whiffs_punished", "Own whiffs punished", "Neutral"),
    ("whiff_punish_pct", "Whiff-punish chances converted", "Neutral"),
]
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
    """Only the given set_stats counters. Returns (present, st, flagged): the (set_key, player_id) pairs with any set_stats
    row, {pair: {metric: value or 0}} for the asked metrics, and the pairs with a metric starting with flag_prefix (e.g.
    'taken_share: ', the damage lenses). player_id limits all three to one player. Callers must not change the result:
    during a warm run the variants share one read (T-237)."""
    metrics = tuple(sorted(set(metrics)))
    return shared(("set_stats_for", metrics, flag_prefix, player_id), lambda: _read_set_stats(metrics, flag_prefix, player_id))


def _read_set_stats(metrics, flag_prefix, player_id):
    """From the compact tables behind the set_stats view (publish/derive/compact.py), as plain tuples: the view and one dict per row
    took about four times as long over the whole table (T-237)."""
    with engine().connect() as c:
        who, p = ("", {}) if player_id is None else (" where player_id = :pid", {"pid": player_id})
        pair = {i: (k, pl) for i, k, pl in c.execute(text(f"select id, set_key, player_id from stat_sets{who}"), p)}
        ids = {i: m for i, m in c.execute(text("select id, metric from stat_metrics"))}
        # one player: seek their sets; everyone: one pass over the values in table order
        src = "stat_set_values v" if player_id is None else "stat_sets s cross join stat_set_values v on v.sp = s.id"
        cond = "" if player_id is None else " and s.player_id = :pid"

        def of(want, cols):
            q = ", ".join(str(i) for i, m in ids.items() if want(m)) or "null"
            return c.execute(text(f"select {cols} from {src} where v.metric in ({q}){cond}"), p)

        asked = set(metrics)
        st = defaultdict(dict)
        for sp, m, v in of(lambda m: m in asked, "v.sp, v.metric, v.value"):
            st[pair[sp]][ids[m]] = v or 0
        flagged = {pair[sp] for (sp,) in of(lambda m: m.startswith(flag_prefix), "distinct v.sp")} if flag_prefix else set()
    return set(pair.values()), st, flagged


def _keys():
    """[(key, label, group)]: TRAITS and the damage-taken shares by situation (registry 'share' metrics)."""
    return [(k, l, g) for k, l, g in TRAITS] + [(f"taken_situation_share: {s}", f"Damage taken in {s}", "Damage taken") for s in SITUATIONS]


def _needed():
    """The set_stats counters the traits rows read."""
    out = {"games", "rounds"}
    for k, *_ in _keys():
        out |= set(M.counters(k))
    return out


def _unit(d):
    """The page's unit: counts per round; rates and shares as a 0-1 share (the page shows them as %)."""
    return "per round" if d["kind"] == "count" else "share"


def _scaled(d, v):
    return None if v is None else (v / 100 if d["kind"] in ("rate", "share") else v)


def _in_pool(d, c):
    """Whether one side's counters can enter the metric: the base counter (den; a count without one: rounds) is stored and above 0
    (shares: any set with set_stats rows)."""
    if d["kind"] == "share":
        return True
    b = d.get("den") or ("rounds" if d["kind"] == "count" else None)
    return bool(c.get(b)) if b else True


def _pool(d, sides):
    """[(counters, weight)] -> the metric's value pooled with the MR weights: sum(w x num) / sum(w x den) (shares: the weighted
    mean), scaled for the page. A metric's min_n is counted on the stored counters, not the weighted ones (T-313)."""
    if d.get("min_n") and not M.enough(d, {k: sum(c.get(k) or 0 for c, _ in sides) for k in (d.get("den"), d.get("den2")) if k}):
        return None
    d, tot = dict(d, min_n=None), defaultdict(float)
    for c, w in sides:
        for x in [d.get("num"), d.get("den"), "rounds", "games"]:
            if x: tot[x] += w * (c.get(x) or 0)
        tot["_sets"] += w
    return _scaled(d, M.value(d, tot))


def _better(d):
    return {"lower": True, "higher": False}.get(d.get("better"))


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
        W, L = dict(W, rounds=W.get("rounds") or rd), dict(L, rounds=L.get("rounds") or rd)
        out.append(dict(set_key=s["set_key"], weight=(s["wf"] + s["wo"]) / 2, W=W, L=L, games=W["games"], rounds=rd, w=s["w"], l=loser,
                        sW=sp.get((s["set_key"], s["w"]), {}), sL=sp.get((s["set_key"], loser), {})))
    return out


def _row(key, label, group, P):
    """One registry metric, winners against losers of the same sets: each side pooled over the pairs where both sides store the
    base counter (MR-weighted, T-181), and winner_higher, the weighted share of those pairs (ties left out) where the winner's own
    value in the set was higher (a per-pair sign count, not a mean)."""
    d = M.get(key)
    if not d:
        return None
    use = [p for p in P if _in_pool(d, p["W"]) and _in_pool(d, p["L"])]
    if not use:
        return None
    mw, ml = _pool(d, [(p["W"], p["weight"]) for p in use]), _pool(d, [(p["L"], p["weight"]) for p in use])
    if mw is None or ml is None:
        return None
    one = [(M.value(d, dict(p["W"], _sets=1)), M.value(d, dict(p["L"], _sets=1)), p["weight"]) for p in use]
    one = [x for x in one if x[0] is not None and x[1] is not None]
    dec = [x for x in one if x[0] != x[1]]
    hi = sum(w for a, b, w in dec if a > b) / (sum(w for _, _, w in dec) or 1) if dec else None
    return dict(metric=key, label=label, group=group, unit=_unit(d), n=len(use), ties=len(one) - len(dec),
                winner=round(mw, 3), loser=round(ml, 3), diff=round(mw - ml, 3),
                winner_higher=None if hi is None else round(hi, 3), lower_is_better=_better(d))


def _spectrum_row(metric, label, group, vals, unit):
    """Spectra (scores, not registry metrics): MR-weighted means of the set scores. vals: [(winner, loser, weight)]"""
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
                winner_higher=None if hi is None else round(hi, 3), lower_is_better=None)


def _label(key, default):
    """The registry label without its ' (%)' suffix (the page adds the unit)."""
    return (M.label(key, default) or default).replace(" (%)", "")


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
    out = [_row(k, _label(k, l), g, P) for k, l, g in _keys()]
    axes = sorted({a for p in P for a in p["sW"]} | {a for p in P for a in p["sL"]})
    for ax in axes:
        out.append(_spectrum_row(f"spectrum: {ax}", f"{ax} (higher = {HIGH_END[ax]})" if ax in HIGH_END else ax, "Spectra", [(p["sW"].get(ax), p["sL"].get(ax), p["weight"]) for p in P], "score 1-5"))
    out = [r for r in out if r]
    arch = rows("""select archetype, count(*) as n, sum(won) as wins, sum(weight) as w, sum(won * weight) as ww
                   from player_set where archetype is not null and won is not null group by archetype order by n desc""")
    for a in arch:
        a["win_rate"] = round(a["wins"] / a["n"], 3) if a["n"] else None
        w, ww = a.pop("w"), a.pop("ww")
        a["weighted_win_rate"] = round(ww / w, 3) if w else None
    return dict(view=view, me=me, pairs=len(P), rows=out, archetypes=arch)


def _my_traits(me):
    """The configured player's stats in the sets they won against the sets they lost (not paired: each side pooled over those
    sets with their MR weights, T-181; before it a weighted mean of per-set values). 'winner' / 'loser' hold the won-sets /
    lost-sets values; winner_higher is None."""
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
    RC = M.round_counts()
    S = []
    for s in sets:
        W = st.get(s["set_key"], {})
        if W.get("games"):
            S.append(dict(s, W=dict(W, rounds=W.get("rounds") or RC.get(s["set_key"]) or 1), sW=sp.get(s["set_key"], {})))
    won, lost = [s for s in S if s["won"]], [s for s in S if not s["won"]]

    def row(key, label, group):
        d = M.get(key)
        if not d:
            return None
        a_ = [x for x in won if _in_pool(d, x["W"])]; b_ = [x for x in lost if _in_pool(d, x["W"])]
        va, vb = _pool(d, [(x["W"], x["w"]) for x in a_]), _pool(d, [(x["W"], x["w"]) for x in b_])
        if va is None or vb is None:
            return None
        return dict(metric=key, label=label, group=group, unit=_unit(d), n=len(a_) + len(b_), ties=0, n_won=len(a_), n_lost=len(b_),
                    winner=round(va, 3), loser=round(vb, 3), diff=round(va - vb, 3), winner_higher=None, lower_is_better=_better(d))

    def srow(ax):
        f = lambda g: [(x["sW"][ax], x["w"]) for x in g if x["sW"].get(ax) is not None]
        a_, b_ = f(won), f(lost)
        if not a_ or not b_:
            return None
        va = sum(v * w for v, w in a_) / (sum(w for _, w in a_) or 1); vb = sum(v * w for v, w in b_) / (sum(w for _, w in b_) or 1)
        return dict(metric=f"spectrum: {ax}", label=f"{ax} (higher = {HIGH_END[ax]})" if ax in HIGH_END else ax, group="Spectra",
                    unit="score 1-5", n=len(a_) + len(b_), ties=0, n_won=len(a_), n_lost=len(b_), winner=round(va, 3), loser=round(vb, 3),
                    diff=round(va - vb, 3), winner_higher=None, lower_is_better=None)

    out = [row(k, _label(k, l), g) for k, l, g in _keys()]
    out += [srow(ax) for ax in sorted({a for s in S for a in s["sW"]})]
    return dict(view="me", me=me, pairs=len(S), won=len(won), lost=len(lost), rows=[r for r in out if r], archetypes=[])


for _o, _v in enumerate(("all", "others", "me")):   # warmed after startup and after each publish (app/cache.py), after the MR bands defaults
    register(f"traits {_v}", lambda _v=_v: traits(_v), order=20 + _o)
