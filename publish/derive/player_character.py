"""player_character: each player's record, per-round stats and spectra split by the character they played.

The Summary's numbers (per_game_json, the column keeps its name) are per round since T-181 (2026-12-22, grill Q4; they were
per game): each is the registry metric of its key (the snapshot's metric_defs: counts per round of the rounds or of their own
base, rates 100 x sum(num) / sum(den)), pooled over the stored counters; `per` = 'round' marks them. lethal_pct is the
registry's lethals_converted / lethal_chances, its counters counted from lethal_chances by the attacker's character in that game
(game_stats has no lethal counters).

Per-round stats come from game_stats (one row per game, with that game's character), so a mid-set character switch
is split correctly. Sets ingested before game_stats existed fall back to their whole-set stats, counted under the
set's character (stats_source 'sets'). Spectra are per set, so they go to the set's character. A set with a character
swap ("Cammy / Mai") counts as a set on each of its characters, so no combined row appears (2026-11-30). Since T-152
(2026-12-19) the characters of a set come from its games: a player who switched mid-set (Chun-Li in game 1, Elena after)
has the set counted on both, while its whole-set numbers (spectra, damage pie, style labels, set_stats fallback) stay on
the set's character, the one played most (tools sets.focus_char / opp_char)."""
import collections, datetime, json, statistics
from common import PROFILE_AXES as AXES, ENDS, spectrum_label, split_chars, profile_line, set_chars, chars_played   # internal spectra stay off profiles

# the Summary's registry keys (T-181): counts per round, rates pooled; counter hits / punish counters per round of the games
# whose capture has the counter flags (the registry's den cf_rounds, T-61)
PR = ("throws", "throw_techs", "anti_airs", "counter_hits", "punish_counters", "raw_drive_rush", "burnouts", "perfect_parries",
      "after_block_attack_pct", "wake_up_attack_pct", "anti_air_pct", "whiff_punish_pct", "lethal_pct")
PG = PR   # older name, kept for importers


def registry(con):
    """{key or alias: metric_defs row as a dict} from the snapshot (copied from the tools' registry); {} without the table."""
    try:
        rs = con.execute("select * from metric_defs").fetchall()
    except Exception:
        return {}
    out = {}
    for r in rs:
        d = dict(r) if hasattr(r, "keys") else dict(zip([c[0] for c in con.execute("select * from metric_defs limit 0").description], r))
        out[d["key"]] = d
        for a in (d.get("aliases") or "").split(","):
            if a.strip(): out.setdefault(a.strip(), d)
    return out


def metric_value(d, t):
    """The tools' metrics.compute on pooled counters t ('rounds' / 'games' the bases): count per round (or its den), rate
    100 x num / den, ratio num / den. None when the base is 0, d is None, a base is under the
    metric's min_n (T-313) or the kind isn't one of the three (a gap)."""
    if not d: return None
    g = lambda k: t.get(k) or 0
    if d["kind"] == "count":
        b = g(d["den"]) if d.get("den") else {"round": g("rounds"), "game": g("games"), "set": t.get("_sets", 1)}[d.get("per") or "round"]
        return g(d["num"]) / b if b else None
    if d.get("min_n") and any(g(d[k]) < d["min_n"] for k in ("den", "den2") if d.get(k)): return None
    if d["kind"] in ("rate", "ratio"):
        return (100 if d["kind"] == "rate" else 1) * g(d["num"]) / g(d["den"]) if g(d["den"]) else None
    return None


def per_round_values(reg, m):
    """{key: value} for PR from summed counters m: counts to 2 decimals, rates whole (the page's %), plus the samples the tiles show."""
    out = {}
    for k in PR:
        d = reg.get(k); v = metric_value(d, m)
        out[k] = None if v is None else round(v, 0 if d["kind"] == "rate" else 2)
    out.update(jump_ins_free=int(m.get("jump_ins_free", 0)), whiff_chances=int(m.get("whiff_chances", 0)), rounds=int(m.get("rounds", 0)), per="round")
    return out


def per_game_value(m, k, games, nd=1):
    """Per game (h2h page, player_profile's opponents line): counter hits / punish counters over the games with counter flags."""
    CF = {"counter_hits": "cf_counter_hits", "punish_counters": "cf_punish_counters"}
    if k in CF and "cf_games" in m:
        return round(m.get(CF[k], 0) / m["cf_games"], nd) if m.get("cf_games") else None
    return round(m.get(k, 0) / games, nd)


def taken_pie(share, dmg=None):
    """{lens: [per-set share, ...]} (+ {lens: total damage}) -> [[lens, pct, damage], ...] for every lens, largest share first.
    With raw damage (taken_dmg) the share is each lens's part of the summed damage, so share and damage always agree
    (2026-12-08); sets without taken_dmg fall back to the mean per-set share. The page groups small slices itself."""
    dmg = {k: v for k, v in (dmg or {}).items() if v > 0}
    if dmg:
        tot = sum(dmg.values())
        return [[k, round(100 * v / tot, 1), int(v)] for k, v in sorted(dmg.items(), key=lambda x: -x[1])]
    sh = sorted(((statistics.mean(v), k) for k, v in share.items() if v), reverse=True)
    tot = sum(v for v, k in sh)
    if not tot: return None
    return [[k, round(100 * v / tot, 1), None] for v, k in sh]


def taken_dmg_add(dmg, metric, value):
    """Add a set_stats 'taken_dmg: <lens>' row to {lens: total} (super / unclear left out, as in the shares)."""
    k = metric.split(": ", 1)[1]
    if k != "Unclear / super": dmg[k] += value or 0


def per_game_for(con, pid, sets, character=None, has_gs=True, reg=None):
    """Per-round numbers (T-181; per game before) and the damage pie over a subset of a player's sets (the Summary's Last 10
    sets / Last 7 days windows, 2026-11-28). Uses game_stats where a set has them (only that character's games when
    `character` is set), else the set's whole-set stats. None when no sets."""
    reg = registry(con) if reg is None else reg
    if not sets: return None
    keys = [s["set_key"] for s in sets]; q = ",".join("?" * len(keys))
    m = collections.defaultdict(float); games = 0; covered = set()
    if has_gs:
        for r in con.execute(f"select set_key, metric, value from game_stats where player_id=? and set_key in ({q})"
                             + (" and character=?" if character else ""), [pid, *keys] + ([character] if character else [])):
            covered.add(r["set_key"])
            if r["metric"] == "games": games += r["value"] or 0
            elif not r["metric"].startswith("taken_"): m[r["metric"]] += r["value"] or 0
    share = collections.defaultdict(list); dmg = collections.defaultdict(float)
    for s in sets:
        for r in con.execute("select metric, value from set_stats where player_id=? and set_key=?", (pid, s["set_key"])):
            if r["metric"].startswith("taken_share:"):
                k = r["metric"].split(": ", 1)[1]
                if k != "Unclear / super": share[k].append(r["value"])
            elif r["metric"].startswith("taken_dmg:"): taken_dmg_add(dmg, r["metric"], r["value"])
            elif s["set_key"] in covered: continue
            elif r["metric"] == "games": games += r["value"] or 0
            elif not r["metric"].startswith("taken_"): m[r["metric"]] += r["value"] or 0
    g = games or sum((s["games_won"] or 0) + (s["games_lost"] or 0) for s in sets) or 1
    lf = lethal_fields(lethal_counts(con, pid, keys, character).values())
    m["lethal_chances"], m["lethals_converted"] = lf["lethal_chances"], lf["lethals_converted"]   # the registry's counters, by character
    pg = per_round_values(reg, m)
    pg.update(lf, games=int(g), sets=len(sets), first=sets[0]["played_date"], last=sets[-1]["played_date"])
    pie = taken_pie(share, dmg)
    if pie: pg["taken_share"] = pie
    return pg


def lethal_counts(con, pid=None, keys=None, character=None):
    """{(player_id, character): [lethal chances, converted, missed confirms, wrong routes]} from lethal_chances (combos where a
    library route would have killed, or that killed; 2026-11-30; miss kinds 2026-12-08: a missed confirm is a lone button other
    than a light or 2MK, a wrong route is a combo that took another route), by the attacker's character in that game. Empty
    when the table is missing."""
    if not _has(con, "lethal_chances"): return {}
    mk = "miss_kind" in [r[1] for r in con.execute("pragma table_info(lethal_chances)")]
    sql = f"""select l.attacker_id, h.attacker_char, count(*), sum(l.converted),
             {"sum(l.miss_kind='missed confirm'), sum(l.miss_kind='wrong route')" if mk else "0, 0"}
             from lethal_chances l join hits h using (hit_id) where 1=1"""
    args = []
    if pid is not None: sql += " and l.attacker_id=?"; args.append(pid)
    if keys is not None: sql += f" and l.set_key in ({','.join('?' * len(keys))})"; args += list(keys)
    if character: sql += " and h.attacker_char=?"; args.append(character)
    out = collections.defaultdict(lambda: [0, 0, 0, 0])
    for a, ch, n, c, mc, wr in con.execute(sql + " group by 1, 2", args):
        v = out[(a, ch)]; v[0] += n; v[1] += c or 0; v[2] += mc or 0; v[3] += wr or 0
    return out


def lethal_fields(counts):
    """lethal_chances / lethals_converted / lethal_missed_confirm / lethal_wrong_route, summed over keys (lethal_pct comes from
    the registry metric over these counters, per_round_values; T-181)."""
    counts = list(counts)
    n = sum(v[0] for v in counts); c = sum(v[1] for v in counts)
    mc = sum(v[2] for v in counts if len(v) > 2); wr = sum(v[3] for v in counts if len(v) > 3)
    return dict(lethal_chances=int(n), lethals_converted=int(c), lethal_missed_confirm=int(mc), lethal_wrong_route=int(wr))


def recent_windows(sets, today):
    """{recent10: last 10 sets, last7: sets in the 7 days before `today`} of a played-order list."""
    week = [s for s in sets if s["played_date"] and (today - datetime.date.fromisoformat(s["played_date"][:10])).days < 7]
    return dict(recent10=sets[-10:], last7=week)


def _has(con, table):
    return bool(con.execute("select 1 from sqlite_master where type='table' and name=?", (table,)).fetchone())


def build(con, cfg):
    has_gs = _has(con, "game_stats")
    games = con.execute("select replay_id, set_key, p1_player_id, p2_player_id, p1_char, p2_char, winner_player_id from games").fetchall()
    # games played and won per (player, character)
    g_n, g_w = collections.Counter(), collections.Counter()
    for g in games:
        for pid, ch in ((g["p1_player_id"], g["p1_char"]), (g["p2_player_id"], g["p2_char"])):
            if pid is None or not ch:
                continue
            g_n[(pid, ch)] += 1
            g_w[(pid, ch)] += int(g["winner_player_id"] == pid)
    # per-game stats: game_stats where present, else the whole set's stats under the set's character
    st = collections.defaultdict(lambda: collections.defaultdict(float)); st_games = collections.Counter(); src = {}
    covered = set()
    if has_gs:
        for r in con.execute("select set_key, replay_id, player_id, character, metric, value from game_stats"):
            covered.add((r["set_key"], r["player_id"]))
            key = (r["player_id"], r["character"])
            if r["metric"] == "games":
                st_games[key] += r["value"] or 0
            elif not r["metric"].startswith("taken_"):
                st[key][r["metric"]] += r["value"] or 0
            src.setdefault(key, "games")
    ps = con.execute("select set_key, player_id, character, won from player_set").fetchall()
    played = set_chars(con)   # characters per game (T-152): a set counts on every character the player played in it
    # played-order sets per (player, character played), for the Last 10 sets / Last 7 days windows (their per-game numbers
    # come from that character's games in game_stats)
    ordered = collections.defaultdict(list); today = datetime.date.today()
    for r in con.execute("""select ps.set_key, ps.player_id, ps.character, ps.played_date, ps.games_won, ps.games_lost from player_set ps
                            order by ps.played_date, (select min(g.played_time) from games g where g.set_key = ps.set_key), ps.set_key"""):
        for ch in chars_played(played, r["set_key"], r["player_id"], r["character"]): ordered[(r["player_id"], ch)].append(r)   # a swap set counts for each character
    for s in ps:
        if (s["set_key"], s["player_id"]) in covered or not s["character"]:
            continue
        key = (s["player_id"], split_chars(s["character"])[0])   # whole-set stats can't be split: the set's first character
        for r in con.execute("select metric, value from set_stats where set_key=? and player_id=?", (s["set_key"], s["player_id"])):
            if r["metric"] == "games":
                st_games[key] += r["value"] or 0
            elif not r["metric"].startswith("taken_"):
                st[key][r["metric"]] += r["value"] or 0
        src[key] = "sets" if src.get(key) is None else ("mixed" if src[key] == "games" else src[key])
    # sets under every character played in them (T-152 Q2); spectra, the damage pie and style labels under the set's character
    sets_n, sets_w = collections.Counter(), collections.Counter(); sp = collections.defaultdict(lambda: collections.defaultdict(list))
    for s in ps:
        for ch in chars_played(played, s["set_key"], s["player_id"], s["character"]):
            key = (s["player_id"], ch)
            sets_n[key] += 1; sets_w[key] += int(s["won"] or 0)
    spw = collections.defaultdict(lambda: collections.defaultdict(list)); spl = collections.defaultdict(lambda: collections.defaultdict(list))
    ev = collections.defaultdict(dict)   # latest set's evidence per (player, character) and axis, like player_profile
    per_set = collections.defaultdict(lambda: collections.defaultdict(dict))   # (player, character) -> set -> {axis: score}, for the profile line
    for r in con.execute("""select sp.set_key, sp.player_id, ps.character, ps.won, sp.axis, sp.score, sp.evidence from spectra sp
                            join player_set ps on ps.set_key = sp.set_key and ps.player_id = sp.player_id where sp.score is not null
                            order by ps.played_date, (select min(g.played_time) from games g where g.set_key = ps.set_key), ps.set_key"""):
        for ch in split_chars(r["character"]):
            key = (r["player_id"], ch)
            sp[key][r["axis"]].append(r["score"]); ev[key][r["axis"]] = r["evidence"]; per_set[key][r["set_key"]][r["axis"]] = r["score"]
            if r["won"] is not None:   # unfinished sets count in the overall spectra only
                (spw if r["won"] else spl)[key][r["axis"]].append(r["score"])
    # damage taken by situation under the set's character (the page's pie): mean of each set's shares
    share = collections.defaultdict(lambda: collections.defaultdict(list))
    dmg = collections.defaultdict(lambda: collections.defaultdict(float))
    for r in con.execute("""select ss.player_id, ps.character, ss.metric, ss.value from set_stats ss
                            join player_set ps on ps.set_key = ss.set_key and ps.player_id = ss.player_id
                            where ss.metric like 'taken_share:%' or ss.metric like 'taken_dmg:%'"""):
        k = r["metric"].split(": ", 1)[1]
        if k == "Unclear / super": continue
        for ch in split_chars(r["character"]):
            if r["metric"].startswith("taken_share:"): share[(r["player_id"], ch)][k].append(r["value"])
            else: dmg[(r["player_id"], ch)][k] += r["value"] or 0
    # style labels per set (tools table style_labels, schema 1.10), for "Herder in 7 of 12 sets"; a renamed label counts under its
    # new name, so a set stored before the rename and one after count together (2026-12-26)
    RENAMED = {"Reversal gambler": "Reversal-happy"}
    labels = collections.defaultdict(lambda: collections.defaultdict(list))
    if con.execute("select 1 from sqlite_master where type='table' and name='style_labels'").fetchone():
        for r in con.execute("""select sl.set_key, sl.player_id, ps.character, sl.label, sl.pair, sl.profile, sl.tell from style_labels sl
                                join player_set ps on ps.set_key = sl.set_key and ps.player_id = sl.player_id"""):
            for ch in split_chars(r["character"]):
                labels[(r["player_id"], ch)][r["set_key"]].append(dict(label=RENAMED.get(r["label"], r["label"]), pair=r["pair"], profile=r["profile"], tell=r["tell"]))
    keys = set(g_n) | set(sets_n)
    lethal = lethal_counts(con)
    reg = registry(con)
    n = 0
    for key in sorted(keys, key=lambda k: (k[0], -g_n[k])):
        pid, ch = key
        m, gms = st[key], st_games[key] or g_n[key] or 1
        lf = lethal_fields([lethal[key]] if key in lethal else [])
        m["lethal_chances"], m["lethals_converted"] = lf["lethal_chances"], lf["lethals_converted"]   # the registry's counters, by character
        pg = per_round_values(reg, m)
        pg.update(lf, games=int(gms))
        pie = taken_pie(share[key], dmg[key])
        if pie: pg["taken_share"] = pie
        pg["windows"] = {k: per_game_for(con, pid, v, ch, has_gs, reg) for k, v in recent_windows(ordered[key], today).items()}
        spectra = []
        for a in AXES:
            v = sp[key].get(a) or []
            if v:
                mean = statistics.mean(v); sc = int(round(mean)); w, l_ = spw[key].get(a) or [], spl[key].get(a) or []
                # lo / hi / per_set / evidence as in player_profile: the Behaviour profile's SpectrumBar shows "range lo-hi over n sets.
                # Latest set: ..." (2026-12-10: missing here, so one character read "range undefined-undefined")
                spectra.append(dict(axis=a, left=ENDS[a][0], right=ENDS[a][1], score=sc, label=spectrum_label(a, sc), mean=round(mean, 2), n=len(v),
                                    lo=min(v), hi=max(v), per_set=v,
                                    evidence=ev[key].get(a) or f"mean of {len(v)} set{'s' if len(v) != 1 else ''} on {ch}",
                                    # won vs lost, for the behavioral profile's "Spectra in won vs lost sets" on one character
                                    mean_win=round(statistics.mean(w), 2) if w else None, n_win=len(w),
                                    mean_loss=round(statistics.mean(l_), 2) if l_ else None, n_loss=len(l_), sd_all=round(statistics.pstdev(v), 2)))
            else:
                spectra.append(dict(axis=a, left=ENDS[a][0], right=ENDS[a][1], score=None, label=None, n=0, evidence="not enough data"))
        line = profile_line(list(per_set[key].values()), list(labels[key].values()))   # 2026-12-17 (T-75): the player page's trait line
        con.execute("insert into player_character values (?,?,?,?,?,?,?,?,?,?,?)",
                    (pid, ch, sets_n[key], sets_w[key], g_n[key], g_w[key], g_n[key] - g_w[key], json.dumps(pg), json.dumps(spectra), src.get(key),
                     json.dumps(line) if line else None))
        n += 1
    return n
