from ..db import rows, one
from .sets import played_at
from ..util import loads

FLAG_LABELS = {"admin": "Boss Hog", "notable": "Notable player", "og": "OG", "display_name": "Also known as", "fightrise": "FightRise", "nfc": "Newbie Fight Club", "exdojo": "E.X. Dojo", "azfgc": "AZFGC", "clown": "one and done \\ rage quit", "ca": "Canada", "do": "Dominican Republic", "fr": "France", "mx": "Mexico", "jp": "Japan", "kr": "South Korea", "no": "Norway", "gb": "United Kingdom", "us": "United States"}   # flag -> badge text; unknown flags show as written


def _has_flags():
    return bool(rows("select 1 from sqlite_master where type='table' and name='player_flags'"))


def flags_by_player():
    """{player_id: [{flag, label, note}]} from player_flags (snapshots before 2026-11-26 have none).
    Order: the site admin's Boss Hog first, then country / group flags (alphabetical), OG, the notable star last, so badges
    read the same on every page."""
    out = {}
    if _has_flags():
        for r in rows("select player_id, flag, note from player_flags order by flag != 'admin', flag = 'notable', flag = 'og', flag"):
            out.setdefault(r["player_id"], []).append({"flag": r["flag"], "label": FLAG_LABELS.get(r["flag"], r["flag"]), "note": r["note"]})
    return out

PROFILE_JSON = ("characters", "reviews_json", "spectra_json", "per_game_json", "opp_did_json", "habit_windows_json")   # habit_windows: schema 1.3+


def search(q, limit=20):
    like = f"%{q.strip().lower()}%"
    return rows("""
        select p.player_id, p.name, p.cfn_id, p.sets, p.latest_band_label, p.characters,
               (select group_concat(distinct n.name) from player_names n where n.player_id=p.player_id and lower(n.name)<>lower(p.name)) as other_names
        from player_profile p
        where lower(p.name) like :like or p.cfn_id = :exact
           or p.player_id in (select player_id from player_names where lower(name) like :like)
        order by (lower(p.name) = :exactl) desc, p.sets desc, p.name limit :limit""",
                like=like, exact=q.strip(), exactl=q.strip().lower(), limit=limit)


def player_archetypes():
    """{player_id: [{character, archetype, ...}]} (snapshot 1.6+, 2026-12-03), the character with the most sets first."""
    out = {}
    try:
        for r in rows("""select player_id, character, archetype, computed, secondary, score, sets, sets_won, sets_decided, evidence, override_reason
                         from player_archetype order by player_id, sets desc"""):
            out.setdefault(r["player_id"], []).append(r)
    except Exception:
        pass
    return out


def list_all():
    r = rows("""select player_id, name, cfn_id, sets, sets_won, games_won, games_lost, characters, latest_mr, latest_league,
                       latest_band_label, archetype, last_date
                from player_profile order by lower(name)""")
    pa = player_archetypes()
    for p in r:   # archetype = the set style seen most often; player_archetype = the pooled one on their main character (10+ sets)
        a = pa.get(p["player_id"])
        p["player_archetype"] = a[0]["archetype"] if a else None
        p["player_archetype_char"] = a[0]["character"] if a else None
    return r


def latest_character(pid):
    """The character of the player's newest reviewed game, per game, so a set with a character switch gives the one played last."""
    r = rows("""select case when g.p1_player_id=:pid then g.p1_char else g.p2_char end as ch
                from games g join player_set ps on ps.set_key=g.set_key and ps.player_id=:pid
                where :pid in (g.p1_player_id, g.p2_player_id)
                order by coalesce(g.played_time, ps.played_date) desc, g.game_no desc limit 1""", pid=pid)
    return r[0]["ch"] if r else None


def profile(pid):
    p = one("select * from player_profile where player_id=:pid", pid=pid)
    if not p:
        return None
    for k in PROFILE_JSON:
        p[k.replace("_json", "")] = loads(p.pop(k, None), [] if k == "characters" else {})
    p["other_names"] = [r["name"] for r in rows("select distinct name from player_names where player_id=:pid and lower(name)<>lower(:n)", pid=pid, n=p["name"])]
    p["flags"] = flags_by_player().get(pid, [])
    p["player_archetypes"] = player_archetypes().get(pid, [])
    try:   # snapshots before schema 1.2 have no player_character table
        p["by_character"] = rows("""select character, sets, sets_won, games, games_won, games_lost, per_game_json, spectra_json, stats_source,
                                    profile_line_json from player_character where player_id=:pid order by games desc, character""", pid=pid)
    except Exception:   # schema before 1.10: no profile_line_json (2026-12-17, T-75); before 1.2: no player_character
        try:
            p["by_character"] = rows("""select character, sets, sets_won, games, games_won, games_lost, per_game_json, spectra_json, stats_source
                                        from player_character where player_id=:pid order by games desc, character""", pid=pid)
        except Exception:
            p["by_character"] = []
    for c in p["by_character"]:
        c["per_game"] = loads(c.pop("per_game_json"), {}); c["spectra"] = loads(c.pop("spectra_json"), [])
        c["profile_line"] = loads(c.pop("profile_line_json", None), None)   # the trait line on this character: {traits, tell, labels, text, sets}
        # each character's latest MR (MR is per character; the header shows one per character, 2026-12-08)
        last = rows("""select ps.mr, ps.league from player_set ps where ps.player_id=:pid and ps.character=:ch and ps.mr is not null
                       order by coalesce((select max(g.played_time) from games g where g.set_key = ps.set_key), ps.played_date) desc limit 1""",
                    pid=pid, ch=c["character"])
        c["latest_mr"], c["latest_league"] = (last[0]["mr"], last[0]["league"]) if last else (None, None)
    p["latest_character"] = latest_character(pid)
    # Opponents of the most recent sets, newest first (one link per opponent)
    p["top_opponents"] = rows("""select ps.opp_id as player_id, pp.name, count(*) as sets, sum(ps.won) as wins,
        max(coalesce((select min(g.played_time) from games g where g.set_key = ps.set_key), ps.played_date)) as last_played
        from player_set ps join players pp on pp.player_id=ps.opp_id where ps.player_id=:pid
        group by ps.opp_id order by last_played desc, pp.name limit 8""", pid=pid)
    # each link's score: games won-lost in the most recent set against that opponent (2026-11-28)
    for o in p["top_opponents"]:
        last = rows("""select ps.games_won, ps.games_lost, ps.won from player_set ps where ps.player_id=:pid and ps.opp_id=:oid
                       order by coalesce((select min(g.played_time) from games g where g.set_key = ps.set_key), ps.played_date) desc limit 1""",
                    pid=pid, oid=o["player_id"])
        o["last_games_won"], o["last_games_lost"], o["last_won"] = (last[0]["games_won"], last[0]["games_lost"], last[0]["won"]) if last else (None, None, None)
    return p


def archetypes(pid):
    return {
        "summary": rows("select archetype, sets, wins, losses from player_archetype_summary where player_id=:pid order by sets desc", pid=pid),
        "spectra_by_result": rows("select axis, mean_win, n_win, mean_loss, n_loss, mean_all, sd_all from player_spectra_by_result where player_id=:pid", pid=pid),
        "deviations": rows("select from_archetype, to_archetype, context, n from player_deviation where player_id=:pid order by n desc", pid=pid),
        "timeline": rows("""select ps.set_key, ps.played_date, ps.archetype, ps.lean, ps.read_confidence, ps.won, ps.is_deviation, ps.lost_game1,
                                   ps.character, ps.opp_archetype, ps.band_label, o.name as opponent, ps.opp_id, ps.games_won, ps.games_lost
                            from player_set ps join players o on o.player_id=ps.opp_id
                            where ps.player_id=:pid
                            order by """ + played_at('ps') + """, ps.set_key""", pid=pid),
    }


SET_FILTERS = {"opponent": "ps.opp_id = :opponent", "character": "(' / ' || ps.character || ' / ') like ('% / ' || :character || ' / %')",   # also a swap set "Cammy / Mai"
               "review": "ps.review = :review",
               "context": "ps.context = :context", "band": "ps.band = :band", "date_from": "ps.played_date >= :date_from",
               "date_to": "ps.played_date <= :date_to"}


def sets(pid, **f):
    where = ["ps.player_id = :pid"]
    params = {"pid": pid}
    for k, cond in SET_FILTERS.items():
        if f.get(k) not in (None, ""):
            where.append(cond); params[k] = f[k]
    if f.get("result") in ("won", "lost"):
        where.append("ps.won = :won"); params["won"] = 1 if f["result"] == "won" else 0
    return rows(f"""
        select ps.set_key, ps.played_date, ps.context, ps.format, ps.review, ps.character, ps.opp_character, ps.opp_id,
               o.name as opponent, ps.games_won, ps.games_lost, ps.won, ps.mr, ps.league, ps.band_label,
               opp.mr as opp_mr, opp.league as opp_league, opp.band_label as opp_band_label,
               ps.archetype, ps.read_confidence, case when ss.p1_id = ps.player_id then ss.game_scores else ss.game_scores_p2 end as game_scores, ss.has_prediction, ss.prediction_verdict, ss.prediction_correct
        from player_set ps
        join players o on o.player_id = ps.opp_id
        join set_summary ss on ss.set_key = ps.set_key
        left join player_set opp on opp.set_key = ps.set_key and opp.player_id = ps.opp_id
        where {' and '.join(where)}
        order by {played_at('ps')} desc, ps.set_key desc""", **params)


def _mr_change(my_mr, opp_mr, won):
    """sfbuff's MR formula (Elo, K = 16): used when the snapshot has no stored change for a game (older sources)."""
    return round(16 * ((1 if won else 0) - 1 / (1 + 10 ** ((opp_mr - my_mr) / 400.0))))


def mr_history(pid, date_from=None, date_to=None, character=None):
    """The player's MR over time from reviewed ranked games: one point per game with the MR before it and after it.
    MR is per character, so each point carries its character. The change after a game is the tools' stored
    p1/p2_mr_change (observed from the next game in the set, or calculated for the last one) when the source has it,
    else sfbuff's formula. Games without an MR on both sides (below Master, unranked) are left out."""
    cols = {r["name"] for r in rows("select name from pragma_table_info('games')")}
    chg = ("case when g.p1_player_id = :pid then g.p1_mr_change else g.p2_mr_change end" if "p1_mr_change" in cols else "null")
    src = "g.mr_change_source" if "mr_change_source" in cols else "null"
    r = rows(f"""
        select g.replay_id, g.set_key, g.game_no, s.played_date, g.played_time,
               case when g.p1_player_id = :pid then g.p1_char else g.p2_char end as character,
               case when g.p1_player_id = :pid then g.p1_mr else g.p2_mr end as mr,
               case when g.p1_player_id = :pid then g.p2_mr else g.p1_mr end as opp_mr,
               case when g.p1_player_id = :pid then g.p2_player_id else g.p1_player_id end as opp_id,
               g.winner_player_id = :pid as won, {chg} as change, {src} as source
        from games g join sets s on s.set_key = g.set_key
        where s.ranked = 1 and (g.p1_player_id = :pid or g.p2_player_id = :pid)""", pid=pid)
    names = {x["player_id"]: x["name"] for x in rows("select player_id, name from players")}
    out = []
    for x in r:
        if not x["mr"] or not x["opp_mr"] or x["mr"] <= 0 or x["opp_mr"] <= 0:
            continue
        t = x["played_time"] or ""
        x["at"] = t if len(t) > 8 else f"{x['played_date']} {t or '00:00'}"
        if x["change"] is None:
            x["change"] = _mr_change(x["mr"], x["opp_mr"], x["won"]); x["source"] = "calculated"
        x["mr_after"] = x["mr"] + x["change"]
        x["opponent"] = names.get(x["opp_id"])
        x["won"] = bool(x["won"])
        out.append(x)
    out.sort(key=lambda x: (x["at"], x["set_key"], x["game_no"]))
    chars = sorted({x["character"] for x in out}, key=lambda c: min(i for i, y in enumerate(out) if y["character"] == c))
    if character:
        out = [x for x in out if x["character"] == character]
    if date_from:
        out = [x for x in out if x["at"][:10] >= date_from]
    if date_to:
        out = [x for x in out if x["at"][:10] <= date_to]
    return out, chars


def win_rates(pid, context=None):
    """Game win rates per character the player used: against the opponent's MR (100-point bands, from the MR the
    opponent carried into that game; games without an opponent MR are left out of that table) and against each
    opponent character. Per game, so a character switch inside a set is split correctly. `context`: 'ranked' keeps
    ranked sets only; default is every reviewed game. `by_opponent` (2026-11-28): head to head per opponent player, with
    the games and the sets ([set_key, won], won null for an unfinished set) the character was used in, so a page can
    combine characters without counting a set twice."""
    q = """
        select case when g.p1_player_id = :pid then g.p1_char else g.p2_char end as character,
               case when g.p1_player_id = :pid then g.p2_char else g.p1_char end as opp_char,
               case when g.p1_player_id = :pid then g.p2_mr else g.p1_mr end as opp_mr,
               g.winner_player_id = :pid as won, s.ranked as ranked, g.set_key,
               case when g.p1_player_id = :pid then g.p2_player_id else g.p1_player_id end as opp_id, o.name as opp_name,
               ps.won as set_won, (select min(g2.played_time) from games g2 where g2.set_key = g.set_key) as set_time
        from games g join sets s on s.set_key = g.set_key
        left join players o on o.player_id = (case when g.p1_player_id = :pid then g.p2_player_id else g.p1_player_id end)
        left join player_set ps on ps.set_key = g.set_key and ps.player_id = :pid
        where (g.p1_player_id = :pid or g.p2_player_id = :pid) and g.winner_player_id is not null"""
    games = rows(q, pid=pid)
    if context == "ranked":
        games = [x for x in games if x["ranked"] == 1]

    def row(key, xs):
        w = sum(1 for x in xs if x["won"])
        return {**key, "games": len(xs), "won": w, "lost": len(xs) - w, "win_pct": round(100 * w / len(xs)) if xs else None}

    out = []
    for ch in sorted({x["character"] for x in games if x["character"]}, key=lambda c: -sum(1 for x in games if x["character"] == c)):
        mine = [x for x in games if x["character"] == ch]
        bands = {}
        for x in mine:
            if x["opp_mr"] and x["opp_mr"] > 0:
                lo = int(x["opp_mr"]) // 100 * 100
                bands.setdefault(lo, []).append(x)
        opp = {}
        for x in mine:
            opp.setdefault(x["opp_char"] or "Unknown", []).append(x)
        out.append({
            **row({"character": ch}, mine),
            "by_mr": [row({"band": f"{lo}-{lo + 99}", "mr_from": lo}, xs) for lo, xs in sorted(bands.items())],
            "mr_games": sum(len(xs) for xs in bands.values()),
            "by_opponent_character": sorted((row({"opp_character": c}, xs) for c, xs in opp.items()),
                                           key=lambda r: (-r["games"], r["opp_character"])),
            "by_opponent": _by_opponent(mine, row),
        })
    return out


def _by_opponent(games, row):
    """Head to head per opponent player: games won-lost, and the sets ([set_key, won]) with sets won / lost counted
    from the decided ones. Sorted by name, A-Z (2026-11-28; the page pages them 25 at a time)."""
    opp = {}
    for x in games:
        if x["opp_id"] is not None:
            opp.setdefault(x["opp_id"], []).append(x)
    out = []
    for oid, xs in opp.items():
        sets = {}
        for x in xs:
            sets[x["set_key"]] = (x["set_won"], x["set_time"] or "")
        r = row({"opp_id": oid, "name": xs[0]["opp_name"] or "?"}, xs)
        r["sets"] = [[k, v[0]] for k, v in sorted(sets.items(), key=lambda kv: kv[1][1])]
        r["sets_won"] = sum(1 for v, _ in sets.values() if v == 1); r["sets_lost"] = sum(1 for v, _ in sets.values() if v == 0)
        r["last_played"] = max(v[1] for v in sets.values())
        out.append(r)
    return sorted(out, key=lambda r: (r["name"].casefold(), r["opp_id"]))
