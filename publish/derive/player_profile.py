"""player_profile, player_archetype_summary, player_spectra_by_result, player_deviation.

Aggregates every set a player is in. Sentences are built from the numbers only (same approach as
the tools repo's profiles_from_db.py)."""
import collections, datetime, json, re, statistics
from common import PROFILE_AXES as AXES, ENDS, spectrum_label, confidence_for, split_chars   # set-only spectra stay off profiles
from .player_character import taken_pie, taken_dmg_add, per_game_for, recent_windows, lethal_counts, lethal_fields, per_game_value

# What a spectrum extreme leaves open, and how opponents use it (2026-12-08: names the player, never "they"; the page
# shows these as "What opponents can exploit", so the player reads them as what to tighten). {n} = the player's name.
RULES = {
    ("Temperament (defense)", 1): "{n} acts on reversal timing after blocking and on wake-up: frame traps, meaties and block-then-punish on the reversal",
    ("Temperament (defense)", 2): "{n}'s first action after blocking is often on reversal timing: short-gap frame traps catch it",
    ("Temperament (defense)", 4): "{n} waits and blocks: throws, and plus strings that take Drive",
    ("Temperament (defense)", 5): "{n} almost never presses on defense: walk-up throws, with shimmies only after a tech",
    ("Temperament (offense)", 1): "{n} presses again straight after a blocked attack: block, then the fastest button or a perfect parry in the gap",
    ("Temperament (offense)", 5): "{n}'s offense waits after a blocked attack: a fast button or walk-up throw takes the turn back",
    ("Adaptability", 1): "{n} keeps doing what has already been punished: the same punish works again",
    ("Adaptability", 2): "{n} is slow to drop what gets punished: repeating what worked keeps working",
    ("Adaptability", 5): "{n} adjusts between games: a new option each game works better than repeating the one that worked",
    ("Risk tolerance", 4): "{n} takes more risks than most: blocking first, then punishing the reversal, Drive Impact or jump",
    ("Risk tolerance", 5): "{n} gambles (reversals, Drive Impact, raw Drive Rush, jumps): blocking, baiting and punishing the gambles",
    ("Risk tolerance", 1): "{n} takes few risks: throws and Drive pressure open {n} up more than big reads",
    ("Initiative", 1): "{n} waits for the opponent: small steps toward the corner work better than pressing into {n}'s pokes",
    ("Initiative", 4): "{n} walks forward a lot: standing at poke range to whiff-punish or counter-poke the walk-in",
    ("Initiative", 5): "{n} comes forward: holding space with pokes and anti-airs, and whiff-punishing the approach",
    ("Composure", 4): "{n} gets busier after taking damage: blocking first right after a big combo lands",
    ("Composure", 5): "{n} presses more after a big hit or a lost round: patience and blocking right after landing damage",
    ("Variety", 1): "{n}'s after-block and wake-up choices are scripted: reading the default and punishing it hard",
    ("Variety", 2): "{n} leans on one or two defensive defaults: finding them early and calling them out",
    ("Resource use", 1): "{n} sits on Drive and super: respecting the reversal and parry, and not gambling into full meter",
    ("Resource use", 5): "{n} spends Drive freely: blocking the pressure, making {n} spend, and cornering {n} at burnout",
    ("Cash-in", 1): "{n} spends Drive and super before landing anything (rushes, parries, OD into block): letting {n} spend, blocking, and punishing the empty gauge",
    ("Cash-in", 5): "{n}'s Drive and super go into combos that land: denying the first hit, and respecting a full gauge once {n} confirms",
    ("Space", 1): "{n} gives ground and spends rounds cornered: plus strings and throws keep {n} there; cover the jump out",
    ("Space", 5): "{n} takes ground and keeps opponents cornered: not walking back into the wall, and spending Drive or a reversal to get out",
}
SKIP_PATTERNS = ("first action after blocking",)


def build(con, cfg):
    me = (con.execute("select value from settings where key='me'").fetchone() or [None])[0]
    players = {r["player_id"]: r for r in con.execute("select * from players")}
    ps_all = collections.defaultdict(list)
    # played order: date, then the set's first game time (set keys are replay IDs, so they don't sort by time)
    for r in con.execute("""select ps.* from player_set ps
                            order by ps.played_date, (select min(g.played_time) from games g where g.set_key = ps.set_key), ps.set_key"""):
        ps_all[r["player_id"]].append(r)
    n = 0
    for pid, sets in ps_all.items():
        p = players.get(pid)
        if not p:
            continue
        keys = [s["set_key"] for s in sets]
        ph = ",".join("?" * len(keys))
        won = sum(s["won"] or 0 for s in sets); gw = sum(s["games_won"] or 0 for s in sets); gl = sum(s["games_lost"] or 0 for s in sets)
        chars = collections.Counter(c for s in sets for c in split_chars(s["character"]))   # a swap set counts for each character
        # rank shown for the player: each character's most recent rated set, then the highest MR among them (a player
        # trying a new character keeps their main's rank); with no MR on any character, the most recent rated set
        by_char = {}
        for s in sets:
            if s["mr"] or s["league"]:
                for c in split_chars(s["character"]): by_char[c] = s
        rated = [s for s in by_char.values() if s["mr"]]
        latest = max(rated, key=lambda s: s["mr"]) if rated else next((s for s in reversed(sets) if s["mr"] or s["league"]), sets[-1])
        reviews = collections.Counter(s["review"] for s in sets)

        st = collections.defaultdict(float); games = 0
        for r in con.execute(f"select metric, value from set_stats where player_id=? and set_key in ({ph})", [pid, *keys]):
            if r["metric"] == "games": games += r["value"]
            elif not r["metric"].startswith("taken_"): st[r["metric"]] += r["value"]
        games = games or (gw + gl) or 1
        pg = lambda m: round(st.get(m, 0) / games, 1)
        pct = lambda a, b: round(100 * st.get(a, 0) / st[b]) if st.get(b) else None
        ab, wu = pct("after_block_attack", "after_block_n"), pct("wake_up_attack", "wake_up_n")
        per_game = dict(throws=pg("throws"), throw_techs=pg("throw_techs"), anti_airs=pg("anti_airs"), counter_hits=per_game_value(st, "counter_hits", games),
                        punish_counters=per_game_value(st, "punish_counters", games), raw_drive_rush=pg("raw_drive_rush"), burnouts=pg("burnouts"),
                        perfect_parries=pg("perfect_parries"), after_block_attack_pct=ab, wake_up_attack_pct=wu,
                        anti_air_pct=pct("jump_ins_anti_aired", "jump_ins_free"), jump_ins_free=int(st.get("jump_ins_free", 0)),
                        whiff_punish_pct=pct("whiff_punishes", "whiff_chances"), whiff_chances=int(st.get("whiff_chances", 0)), games=int(games))
        per_game.update(lethal_fields(lethal_counts(con, pid, keys).values()))

        # what opponents did to them
        os_ = collections.defaultdict(float)
        for s in sets:
            for r in con.execute("select metric, value from set_stats where player_id=? and set_key=?", (s["opp_id"], s["set_key"])):
                if r["metric"] != "games": os_[r["metric"]] += r["value"]
        opg = lambda m: round(os_.get(m, 0) / games, 1)
        _ch = [per_game_value(os_, k, games) for k in ("counter_hits", "punish_counters")]   # T-61: games with counter flags only
        opp_did = dict(counter_hits_taken=None if None in _ch else round(sum(_ch), 1), anti_aired=opg("anti_airs"), thrown=opg("throws"))

        # spectra: overall and by result
        won_by_set = {s["set_key"]: s["won"] for s in sets}
        sp = collections.defaultdict(list); spw = collections.defaultdict(list); spl = collections.defaultdict(list); ev = collections.defaultdict(list)
        for r in con.execute(f"select set_key, axis, score, evidence from spectra where player_id=? and set_key in ({ph})", [pid, *keys]):
            if not r["score"]: continue
            sp[r["axis"]].append(r["score"]); ev[r["axis"]].append(r["evidence"])
            if won_by_set.get(r["set_key"]) is not None:   # unfinished sets count in the overall spectra only
                (spw if won_by_set[r["set_key"]] else spl)[r["axis"]].append(r["score"])
        spectra = []
        for a in AXES:
            v = sp[a]
            if not v:
                spectra.append(dict(axis=a, left=ENDS[a][0], right=ENDS[a][1], score=None, label=None, n=0, evidence="not enough data", per_set=[])); continue
            m = statistics.mean(v); s_ = int(round(m))
            spectra.append(dict(axis=a, left=ENDS[a][0], right=ENDS[a][1], score=s_, label=spectrum_label(a, s_), mean=round(m, 2),
                                lo=min(v), hi=max(v), n=len(v), evidence=ev[a][-1], per_set=v))
            mw = statistics.mean(spw[a]) if spw[a] else None; ml = statistics.mean(spl[a]) if spl[a] else None
            con.execute("insert into player_spectra_by_result values (?,?,?,?,?,?,?,?)",
                        (pid, a, mw and round(mw, 2), len(spw[a]), ml and round(ml, 2), len(spl[a]), round(m, 2), round(statistics.pstdev(v), 2)))

        # archetype
        arch_sets = [s for s in sets if s["archetype"]]
        cnt = collections.Counter(s["archetype"] for s in arch_sets)
        top, top_n = (None, 0)
        if cnt:
            mx = max(cnt.values()); top = next(s["archetype"] for s in reversed(arch_sets) if cnt[s["archetype"]] == mx); top_n = cnt[top]
        lean = next((s["lean"] for s in reversed(arch_sets) if s["archetype"] == top and s["lean"]), None)
        if lean and any(ch.isdigit() for ch in lean): lean = None
        conf = "Low" if len(arch_sets) < 2 else "High" if len(arch_sets) >= 4 and top_n / len(arch_sets) >= 0.75 else "Medium"
        devs = [s for s in arch_sets if s["is_deviation"]]
        for a, k in cnt.items():
            w = sum(1 for s in arch_sets if s["archetype"] == a and s["won"] == 1)
            l_ = sum(1 for s in arch_sets if s["archetype"] == a and s["won"] == 0)
            con.execute("insert into player_archetype_summary values (?,?,?,?,?)", (pid, a, k, w, l_))
        dev_ctx = collections.Counter()
        for s in devs:
            if s["won"] is not None: dev_ctx[(top, s["archetype"], "won" if s["won"] else "lost")] += 1
            if s["lost_game1"]: dev_ctx[(top, s["archetype"], "after losing game 1")] += 1
            if s["opp_archetype"]: dev_ctx[(top, s["archetype"], f"vs {s['opp_archetype']}")] += 1
            if len(chars) > 1: dev_ctx[(top, s["archetype"], f"on {s['character']}")] += 1
        con.executemany("insert into player_deviation values (?,?,?,?,?)", [(pid, f, t, c, k) for (f, t, c), k in dev_ctx.items()])

        # habits
        hab = collections.defaultdict(lambda: [0, 0])
        for r in con.execute(f"select kind, habit, times from habits where player_id=? and set_key in ({ph})", [pid, *keys]):
            if any(x in r["habit"] for x in SKIP_PATTERNS): continue
            k = (r["kind"], r["habit"]); hab[k][0] += 1; hab[k][1] += r["times"] or 0
        def top_h(kind, n=4):
            xs = sorted(((v[0], v[1], h) for (k, h), v in hab.items() if k == kind), reverse=True)[:n]
            return "; ".join(h + ((f" ({t}×" + (f" in {s} sets" if s > 1 else "") + ")") if t and "×" not in h else (f" (in {s} sets)" if s > 1 else "")) for s, t, h in xs)
        derived = []
        if (opp_did["counter_hits_taken"] or 0) >= 5: derived.append(f"got counter-hit {opp_did['counter_hits_taken']}× a game")
        if opp_did["anti_aired"] >= 1.5: derived.append(f"anti-aired {opp_did['anti_aired']}× a game")
        if opp_did["thrown"] >= 1.5 and per_game["throw_techs"] < opp_did["thrown"] / 2: derived.append(f"thrown {opp_did['thrown']}× a game, teching {per_game['throw_techs']}")
        if per_game["burnouts"] >= 0.5 and not any(h.startswith("Burn") for (k, h) in hab if k == "Leak"): derived.append(f"burned out {per_game['burnouts']}× a game")
        if (ab or 0) >= 40: derived.append(f"attacks first after blocking {ab}% of the time")
        leaks = "; ".join(x for x in [top_h("Leak"), "; ".join(derived)] if x)

        # the same strengths / leaks over recent windows (all time is the columns above)
        def window(sub):
            if not sub: return None
            ks = [s["set_key"] for s in sub]; q = ",".join("?" * len(ks))
            h = collections.defaultdict(lambda: [0, 0])
            for r in con.execute(f"select kind, habit, times from habits where player_id=? and set_key in ({q})", [pid, *ks]):
                if any(x in r["habit"] for x in SKIP_PATTERNS): continue
                h[(r["kind"], r["habit"])][0] += 1; h[(r["kind"], r["habit"])][1] += r["times"] or 0
            def top(kind, n=4):
                xs = sorted(((v[0], v[1], hb) for (k, hb), v in h.items() if k == kind), reverse=True)[:n]
                return "; ".join(hb + ((f" ({t}×" + (f" in {c} sets" if c > 1 else "") + ")") if t and "×" not in hb else (f" (in {c} sets)" if c > 1 else "")) for c, t, hb in xs)
            m = collections.defaultdict(float); o = collections.defaultdict(float); g = 0
            for s in sub:
                for r in con.execute("select metric, value from set_stats where player_id=? and set_key=?", (pid, s["set_key"])):
                    if r["metric"] == "games": g += r["value"]
                    elif not r["metric"].startswith("taken_"): m[r["metric"]] += r["value"]
                for r in con.execute("select metric, value from set_stats where player_id=? and set_key=?", (s["opp_id"], s["set_key"])):
                    if r["metric"] != "games": o[r["metric"]] += r["value"]
            g = g or sum((s["games_won"] or 0) + (s["games_lost"] or 0) for s in sub) or 1
            _ch = [per_game_value(o, k, g) for k in ("counter_hits", "punish_counters")]   # T-61: games with counter flags only
            ch = 0 if None in _ch else round(sum(_ch), 1); aa = round(o["anti_airs"] / g, 1); th = round(o["throws"] / g, 1)
            tt = round(m["throw_techs"] / g, 1); bo = round(m["burnouts"] / g, 1)
            abw = round(100 * m["after_block_attack"] / m["after_block_n"]) if m["after_block_n"] else None
            d = []
            if ch >= 5: d.append(f"got counter-hit {ch}× a game")
            if aa >= 1.5: d.append(f"anti-aired {aa}× a game")
            if th >= 1.5 and tt < th / 2: d.append(f"thrown {th}× a game, teching {tt}")
            if bo >= 0.5 and not any(hb.startswith("Burn") for (k, hb) in h if k == "Leak"): d.append(f"burned out {bo}× a game")
            if (abw or 0) >= 40: d.append(f"attacks first after blocking {abw}% of the time")
            won_ = sum(s["won"] or 0 for s in sub)
            return dict(sets=len(sub), won=won_, lost=sum(1 for s in sub if s["won"] == 0), first=sub[0]["played_date"], last=sub[-1]["played_date"],
                        games=int(g), strengths=top("Strength"), leaks="; ".join(x for x in [top("Leak"), "; ".join(d)] if x))
        today = datetime.date.today()
        week = [s for s in sets if s["played_date"] and (today - datetime.date.fromisoformat(s["played_date"][:10])).days < 7]
        windows = dict(recent10=window(sets[-10:]), last7=window(week), all=dict(sets=len(sets), won=won, lost=sum(1 for s in sets if s["won"] == 0),
                       first=sets[0]["played_date"], last=sets[-1]["played_date"], games=int(games), strengths=top_h("Strength"), leaks=leaks))
        # the same windows per character (by the set's character, as for the spectra), for the page's character filter
        if len(chars) > 1:
            windows["by_character"] = {ch: dict(recent10=window(cs[-10:]), last7=window([s for s in week if ch in split_chars(s["character"])]), all=window(cs))
                                       for ch in chars if ch for cs in [[s for s in sets if ch in split_chars(s["character"])]]}

        # damage taken
        share = collections.defaultdict(list); dmg = collections.defaultdict(float)
        for r in con.execute(f"select metric, value from set_stats where player_id=? and set_key in ({ph}) and (metric like 'taken_share:%' or metric like 'taken_dmg:%')", [pid, *keys]):
            if r["metric"].startswith("taken_dmg:"): taken_dmg_add(dmg, r["metric"], r["value"]); continue
            k = r["metric"].split(": ", 1)[1]
            if k != "Unclear / super": share[k].append(r["value"])
        pie = taken_pie(share, dmg)   # damage taken by situation, for the page's pie
        if pie: per_game["taken_share"] = pie
        # Per game average and the pie over the Last 10 sets / Last 7 days (all time is the numbers above)
        has_gs = bool(con.execute("select 1 from sqlite_master where type='table' and name='game_stats'").fetchone())
        per_game["windows"] = {k: per_game_for(con, pid, v, None, has_gs) for k, v in recent_windows(sets, today).items()}

        # summary + how to beat
        opps = sorted({s["opp_id"] for s in sets})
        names = [players[o]["name"] for o in opps if o in players]
        vs = ", ".join(names) if len(names) <= 3 else f"{len(names)} opponents"
        # per-game numbers, attack-first rates and damage taken are tiles / a pie on the page, so the summary leaves them out
        summ = f"{top or 'Unread'} {chars.most_common(1)[0][0]} player{' (' + lean + ')' if lean else ''}. Played {vs}."
        ext = [x for x in spectra if x["score"] in (1, 5)]
        if ext: summ += " Stands out on: " + ", ".join(f"{x['axis']} ({x['label'].lower()})" for x in ext) + "."
        tips = [RULES[(x["axis"], x["score"])].format(n=p["name"]) for x in spectra if (x["axis"], x["score"]) in RULES]
        notes = []
        # newest reviews first, so the notes describe how they play now
        reads = con.execute(f"""select r.counter_note from reads r join sets s on s.set_key = r.set_key
                                where r.player_id=? and r.set_key in ({ph})
                                order by s.played_date desc, (select min(g.played_time) from games g where g.set_key = r.set_key) desc""", [pid, *keys]).fetchall()
        for (cn,) in reads:
            cn = (cn or "").strip()
            cn = re.sub(r"^(How to beat (this|them|him|her): |What costs (you|him|her|them)( in this set)?: )", "", cn)
            for frag in [f.strip().rstrip(".") for f in re.split(r";\s(?![^()]*\))", cn)]:   # points are ';'-separated (commas stay inside a point)
                frag = re.sub(r"^(What costs (you|him|her|them)( in this set)?|How to beat (this|them|him|her)): ", "", frag)
                if frag and frag not in notes: notes.append(frag)
        # stored as JSON lists (the page shows them as bullets): tips from their spectrum extremes, then notes from their newest reviews
        beat = json.dumps(dict(tips=[x[:1].upper() + x[1:] for x in tips[:4]],
                               notes_label=(f"What cost {p['name']}" if p["name"] == me else "From the reviews") if notes else None,
                               notes=[x[0].upper() + x[1:] for x in notes[:5]]))

        con.execute("insert into player_profile values (?,?,?,?,?, ?,?,?,?,?,?, ?,?,?,?, ?, ?,?,?,?,?,?, ?,?,?,?,?, ?,?,?,?)", (
            pid, p["name"], p["cfn_id"], p["region"], json.dumps(chars.most_common()),
            len(sets), won, gw, gl, sets[0]["played_date"], sets[-1]["played_date"],
            latest["mr"], latest["league"], latest["band"], latest["band_label"], json.dumps(dict(reviews)),
            top, top_n, lean, conf, round(len(devs) / len(arch_sets), 2) if arch_sets else None, len(devs),
            summ, top_h("Strength"), leaks, top_h("Pattern", 3), beat,
            json.dumps(spectra), json.dumps(per_game), json.dumps(opp_did), json.dumps(windows)))
        n += 1
    return n
