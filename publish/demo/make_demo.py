"""Make a synthetic source database in the sf6.db layout: made-up players, sets and stats.

  python make_demo.py demo_source.db [--seed 7]

Used by the tests, CI and `docker run ... --demo`. Contains no real player data."""
import json, os, random, sqlite3, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import AXES   # the real axis list, so the demo fills every spectrum the site shows

NAMES = ["Ryuko", "Bluefox", "Okidoki", "Footsie_Fan", "Pokemaster", "WakeupDP", "ShimmyKing", "HotPoop", "DriveRusher", "Zoneout"]
CHARS = ["Cammy", "Ryu", "Ken", "Guile", "Juri", "Mai", "Blanka", "JP", "Luke", "Marisa"]
ARCH = ["Aggressive", "Defensive", "Fundamentalist", "Balanced"]
LABEL = {1: "Very", 2: "Leans", 3: "Middle", 4: "Leans", 5: "Very"}
METRICS = ["throws", "throw_techs", "anti_airs", "counter_hits", "punish_counters", "raw_drive_rush", "burnouts", "perfect_parries",
           "after_block_attack", "after_block_n", "wake_up_attack", "wake_up_n", "drive_reversals"]
LENSES = ["Pressed at mid range", "Walked in", "Jumped", "Blocking, opened up", "Pressed in their pressure / on wake-up", "Unsafe move punished"]
# hit confirm windows as the tools write them (shotokan/confirm.py, T-313), numbers made up. 77 and 'demo basis' stand for what must
# not reach the snapshot: the measured and calculated numbers behind a window, why one was used, the advantage on block
CONFIRM_WINDOWS = [   # char, button, follow-up ('' = a cancel), window, to see it, link leniency, press window, source, n, confirmable, why
    ("Cammy", "5LP", "", 13, 13, None, None, "measured", 400, 0, "under 15f"),
    ("Cammy", "5MP", "", 18, 18, None, None, "calculated", 40, 1, None),
    ("Cammy", "5MP", "2LP", 19, 31, 2, 6, "calculated", 12, 1, None),
    ("Cammy", "5MP", "5MK", 14, 26, 1, 5, "calculated", 9, 0, "under 15f"),
    ("Cammy", "2MK", "", 16, 16, None, None, "measured", 900, 0, "a cancelable 2MK is not confirmed on one hit"),
    ("Cammy", "5HK", "", 16, 16, None, None, "measured", 150, 1, "hits more than once: not in the numbers"),
    ("Juri", "5HP", "", 18, 18, None, None, "measured", 300, 1, None),
    ("Juri", "4HK", "", None, None, None, None, None, 2, 0, "hits more than once: not in the numbers"),
    ("Juri", "6HP", "", None, None, None, None, None, 2, 0, "no window: active frames")]
# the hit confirm counters per game: kind -> (hits, followed up, blocks, followed up); few blocked light strings, so that number stays empty
CONFIRMS = {"cancel": (4, 1, 6, 0), "drc": (4, 1, 6, 1), "drc2mk": (5, 4, 5, 3), "light": (3, 2, 0, 0), "link": (4, 3, 4, 1)}
HABITS = [("Strength", "Offense", "Throws landed"), ("Strength", "Neutral", "Anti-airs on reaction"), ("Strength", "Offense", "Counter hits in pressure"),
          ("Leak", "Neutral", "Buttons at mid range got beaten"), ("Leak", "Defense", "Pressing after blocked strings"), ("Leak", "Drive", "Burns out and loses the round"),
          ("Leak", "Neutral", "Jumps into anti-airs")]

DDL = """
create table players (player_id integer primary key, cfn_id text, name text, first_seen text, last_seen text);
create table player_names (player_id integer, name text, first_seen text, last_seen text);
create table player_flags (player_id integer, flag text, note text, added text, primary key (player_id, flag));
create table settings (key text primary key, value text);
create table sets (set_key text primary key, played_date text, ranked integer, format text, review text, focus_player_id integer, opp_player_id integer,
  focus_char text, opp_char text, focus_games integer, opp_games integer, winner_player_id integer, focus_mr_start integer, games_missing integer, note text,
  dashboard text, analyzer text, ingested_at text);
create table games (replay_id text, set_key text, game_no integer, played_time text, p1_player_id integer, p2_player_id integer, p1_char text, p2_char text,
  p1_control text, p2_control text, p1_mr integer, p2_mr integer, winner_player_id integer, round_score text, round_winners text, capture_file text,
  p1_lp integer, p2_lp integer, p1_rank text, p2_rank text);
create table hits (hit_id text, set_key text, replay_id text, round integer, round_timer integer, attacker_id integer, victim_id integer, attacker_char text,
  victim_char text, damage integer, starter text, hits_in_combo integer, hit_kind text, anti_air integer, situation text, lens text, victim_state text,
  victim_move text, note text, drive_spent real, super_spent real, drive_gained real, drive_damage real, knockdown text, kd_adv integer, corner_dist real, victim_drive_after real);
create table events (event_id text, set_key text, replay_id text, round integer, round_timer integer, player_id integer, type text, note text);
create table resources (set_key text, replay_id text, round integer, player_id integer, drive_rush real, drive_parry real, drive_impact real, drive_reversal real,
  od_specials real, drive_other real, drive_total real, super_bars real, supers text, burnouts integer, drive_end real, super_end real, gain_hit real, gain_block real,
  parry_regain real, loss_block real, loss_hit real, loss_hit_drive_impact real, loss_hit_punish_counter real, drive_rush_cancel real);
create table parries (set_key text, replay_id text, round integer, round_timer integer, player_id integer, frames integer, drive_before real, cost real,
  hits_parried integer, regained real, net real, perfect integer, next text);
create table timings (timing_id text, set_key text, replay_id text, round integer, round_timer integer, player_id integer, event text, action text, frames_until integer);
create table set_stats (set_key text, player_id integer, metric text, value real);
create table reads (set_key text, player_id integer, character text, archetype text, lean text, confidence text, evidence text, counter_note text,
  risk_tolerance text, temperament text, source text);
create table spectra (set_key text, player_id integer, axis text, score integer, label text, evidence text);
create table habits (habit_row integer primary key, set_key text, player_id integer, kind text, area text, habit text, seen text, times integer, fix text,
  confidence text, source text);
create table usage (set_key text, replay_id text, player_id integer, move text, n integer);
create table review_docs (set_key text, dataset text, rows text, updated text);
"""


def main(out, seed=7):
    R = random.Random(seed)
    con = sqlite3.connect(out); con.executescript("".join(f"drop table if exists {t};" for t in
        "players player_names settings sets games hits events resources parries timings set_stats reads spectra habits usage review_docs".split()) + DDL)
    con.execute("insert into settings values ('me', ?)", (NAMES[0],))
    base = {}
    for i, n in enumerate(NAMES, 1):
        con.execute("insert into players values (?,?,?,?,?)", (i, None, n, "2026-10-01", "2026-11-15"))
        con.execute("insert into player_names values (?,?,?,?)", (i, n, "2026-10-01", "2026-11-15"))
        base[i] = dict(char=CHARS[i - 1], mr=None if i in (9, 10) else R.choice([1350, 1480, 1550, 1650, 1720, 1850, 1950, 2050]),
                       league="Diamond" if i in (9, 10) else None, arch=R.choice(ARCH), spec={a: R.randint(1, 5) for a in AXES})
    hrow = 0
    for k in range(40):
        a = 1 if k % 2 == 0 else R.randint(2, 10)
        b = R.choice([x for x in range(1, 11) if x != a])
        pa, pb = base[a], base[b]
        skill = lambda p: (p["mr"] or 1300) + R.randint(-150, 150)
        wins = []
        while max(wins.count(a), wins.count(b)) < 2:   # FT2: play until someone has 2 games
            wins.append(a if skill(pa) >= skill(pb) else b)
        ga, gb = wins.count(a), wins.count(b)
        winner = a if ga > gb else b
        ids = [f"D{k:03d}G{g}" for g in range(1, len(wins) + 1)]
        key = "_".join(ids); date = f"2026-{10 + k // 25:02d}-{1 + k % 25:02d}"
        review = "Quick" if k % 5 else "Full"
        con.execute("insert into sets values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (key, date, 1, "FT2", review, a, b, pa["char"], pb["char"], ga, gb, winner,
                                                                                    pa["mr"], 0, None, None, "demo", None))
        for g, (rid, w) in enumerate(zip(ids, wins), 1):
            con.execute("insert into games values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (rid, key, g, None, a, b, pa["char"], pb["char"], "Classic", "Modern",
                        pa["mr"], pb["mr"], w, "2-1" if w == a else "1-2", "P1, P2, P1" if w == a else "P2, P1, P2", None, None, None,
                        f"{pa['mr']} MR" if pa["mr"] else pa["league"], f"{pb['mr']} MR" if pb["mr"] else pb["league"]))
            for h in range(R.randint(10, 18)):
                att = R.choice([a, b]); vic = b if att == a else a
                con.execute("insert into hits (hit_id, set_key, replay_id, round, round_timer, attacker_id, victim_id, damage, starter, hits_in_combo, hit_kind, anti_air, situation, lens) values (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                            (f"{rid}-{h}", key, rid, R.randint(1, 3), R.randint(5, 99), att, vic, R.randint(300, 3500), R.choice(["2MK", "5HP", "Throw", "j.HK", "5MP"]),
                             R.randint(1, 6), R.choice(["clean hit", "counter hit", "punish counter", "throw"]), int(R.random() < 0.1),
                             R.choice(["neutral", "pressure", "oki", "punish"]), R.choice(LENSES)))
        doc_arch = []
        for pid, p, opp in ((a, pa, b), (b, pb, a)):
            games = len(wins)
            for m in METRICS:
                con.execute("insert into set_stats values (?,?,?,?)", (key, pid, m, R.randint(0, 6) * games if not m.endswith("_n") else 12 * games))
            con.execute("insert into set_stats values (?,?,?,?)", (key, pid, "games", games))
            # T-181: the rounds base and the economy counters (tools shotokan/economy.py) behind the registry's pooled metrics
            for m_, v_ in (("rounds", 3 * games), ("decision_presses", R.randint(20, 40) * games), ("set_decision_presses", 60 * games),
                           ("econ_drive_spent", R.randint(3, 9) * games), ("econ_rounds_lost", games), ("econ_lost_full_super", R.randint(0, games)),
                           ("econ_dealt_all", 5000 * games), ("econ_dealt: neutral", R.randint(500, 2500) * games)):
                con.execute("insert into set_stats values (?,?,?,?)", (key, pid, m_, v_))
            for k_, v_ in CONFIRMS.items():   # hit confirms (T-313): the counters behind the confirm_* metrics; Juri has no 2MK that cancels and no links
                if p["char"] == "Juri" and k_ in ("drc2mk", "link"): v_ = (0, 0, 0, 0)
                for s_, x_ in zip(("hit_n", "hit_c", "blk_n", "blk_c"), v_):
                    con.execute("insert into set_stats values (?,?,?,?)", (key, pid, f"hc_{k_}_{s_}", x_ * games))
            for l in LENSES:
                con.execute("insert into set_stats values (?,?,?,?)", (key, pid, f"taken_share: {l}", round(R.random() / 3, 2)))
            arch = p["arch"] if R.random() < 0.75 else R.choice(ARCH)
            con.execute("insert into reads values (?,?,?,?,?,?,?,?,?,?,?)", (key, pid, p["char"], arch, "demo lean", R.choice(["Low", "Medium", "High"]),
                        "synthetic evidence", "How to beat this: block their early presses and frame-trap them; anti-air their jumps.", None, None, "demo"))
            sp = [dict(axis=ax, score=max(1, min(5, p["spec"][ax] + R.choice([-1, 0, 0, 1]))), evidence="synthetic") for ax in AXES]
            for x in sp: x["label"] = f"{LABEL[x['score']]} (demo)"
            if k == 0:   # like some real Full reviews: spectra only inside the review write-up, not in the spectra table
                doc_arch.append(dict(player=NAMES[pid - 1], spectra=sp))
            else:
                for x in sp:
                    con.execute("insert into spectra values (?,?,?,?,?,?)", (key, pid, x["axis"], x["score"], x["label"], x["evidence"]))
            for kind, area, habit in R.sample(HABITS, 3):
                hrow += 1
                con.execute("insert into habits values (?,?,?,?,?,?,?,?,?,?,?)", (hrow, key, pid, kind, area, habit, "G1 R1 @80", R.randint(1, 6), "demo fix", "Medium", "demo"))
        if doc_arch:
            con.execute("insert into review_docs values (?,?,?,?)", (key, "archetypes", json.dumps(doc_arch), date))
        if review == "Full":
            pred_w = a if R.random() < 0.6 else b
            verdict = "Right" if pred_w == winner else "Wrong"
            con.execute("insert into review_docs values (?,?,?,?)", (key, "prediction", json.dumps([{
                "written_at": f"{date}T10:00:00", "predicted": f"{NAMES[pred_w - 1]} wins 2-1 (Low confidence)",
                "actual": f"{NAMES[winner - 1]} wins {max(ga, gb)}-{min(ga, gb)}", "verdict": verdict,
                "what_happened": "Synthetic demo set.", "lessons": "Demo data."}]), date))
            con.execute("insert into review_docs values (?,?,?,?)", (key, "story_games", json.dumps([
                {"game_id": rid, "game_no": i + 1, "summary": "A synthetic game for the demo.", "turning_point": "Round 2 anti-air."} for i, rid in enumerate(ids)]), date))
    con.execute("insert into player_flags values (1, 'notable', 'demo flag', '2026-11-26')")
    # player archetypes (tools/player_archetype.py; 2026-12-03): one per player on their character, with a reviewer's call on player 2
    con.execute("create table player_archetypes (player_id integer, character text, archetype text, secondary text, score real, sets integer, "
                "sets_won integer, sets_decided integer, scores text, evidence text, computed_at text, primary key (player_id, character))")
    con.execute("create table player_archetype_override (player_id integer, character text, archetype text, reason text, added text, primary key (player_id, character))")
    PA = ["Rushdown", "Footsies Enjoyer", "Space controller", "Counter-puncher", "Observer", "Wall", "Maniac", "Zoner", "Grappler", "Balanced"]
    for i in range(1, 11):
        con.execute("insert into player_archetypes values (?,?,?,?,?,?,?,?,?,?,?)",
                    (i, base[i]["char"], PA[i - 1], None, 0.6, 6, 3, 6, "{}", "synthetic demo evidence", "2026-11-30T12:00:00"))
    con.execute("insert into player_archetype_override values (2, ?, 'Zoner', 'demo reviewer call', '2026-11-30')", (base[2]["char"],))
    # the metrics registry as the tools write it (tools repo shotokan/metrics.py; refresh: copy sf6.db metric_defs to metric_defs.json)
    md = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "metric_defs.json"), encoding="utf-8"))
    con.execute("drop table if exists metric_defs")
    con.execute("create table metric_defs (key TEXT PRIMARY KEY, label TEXT, grp TEXT, kind TEXT, num TEXT, den TEXT, per TEXT, better TEXT, meaning TEXT, since TEXT, aliases TEXT, internal INTEGER, num2 TEXT, den2 TEXT, min_n INTEGER)")
    con.executemany("insert into metric_defs values (:key,:label,:grp,:kind,:num,:den,:per,:better,:meaning,:since,:aliases,:internal,:num2,:den2,:min_n)",
                    [dict(dict(num2=None, den2=None, min_n=None), **dict(d, internal=d.get("internal") or 0)) for d in md])   # internal: T-181 (metrics.INTERNAL); num2, den2, min_n: T-313
    con.execute("drop table if exists confirm_windows")
    con.execute("create table confirm_windows (patch TEXT, char TEXT, button TEXT, move_id INTEGER, kind TEXT, follow_up TEXT, confirm_window INTEGER, observation_window INTEGER, "
                "leniency INTEGER, press_window INTEGER, source TEXT, measured_window INTEGER, formula_window INTEGER, basis TEXT, n INTEGER, confirmable INTEGER, why TEXT, "
                "block_adv INTEGER, PRIMARY KEY (patch, char, button, kind, follow_up))")
    con.executemany("insert into confirm_windows values ('20261217',?,?,?,?,?,?,?,?,?,?,77,77,'demo basis',?,?,?,77)",
                    [(c, b, 600 + i, "link" if to else "cancel", to, w, o, le, pw, src, n, ok, why) for i, (c, b, to, w, o, le, pw, src, n, ok, why) in enumerate(CONFIRM_WINDOWS)])
    # what the windows and the counters are made from: never in a snapshot (publish.py NEVER)
    con.execute("drop table if exists confirm_obs"); con.execute("create table confirm_obs (set_key TEXT, player_id INTEGER, char TEXT, move_id INTEGER, obs TEXT)")
    con.execute("drop table if exists confirm_chances"); con.execute("create table confirm_chances (set_key TEXT, replay_id TEXT, player_id INTEGER, button TEXT, hit INTEGER)")
    con.execute("insert into confirm_obs values ('D000G1', 1, 'Cammy', 600, '{}')"); con.execute("insert into confirm_chances values ('D000G1', 'D000G1', 1, '5MP', 1)")
    # the capture queue as the tools write it (tools shotokan/intake/wanted.py; 2026-12-15). note and last_error are private:
    # publish.py copies only its allowlist. One recorded row points at a demo game; the coosco list must not reach the snapshot.
    con.execute("create table capture_queue (replay_id TEXT PRIMARY KEY, list TEXT, pos INTEGER, player TEXT, uploaded_at TEXT, battle_type TEXT, "
                "note TEXT, priority INTEGER DEFAULT 5, status TEXT DEFAULT 'wanted', attempts INTEGER DEFAULT 0, last_error TEXT, added_at TEXT, updated_at TEXT)")
    con.execute("create index ix_capture_queue_status on capture_queue(status, priority, list, pos)")
    # the second demo game is still 'wanted' here, as when it was recorded on another PC and nothing synced the queue:
    # publish.py marks it recorded because it is a game in sf6.db (live on the site)
    game1, game2 = [r[0] for r in con.execute("select replay_id from games order by replay_id limit 2")]
    qrows = [(game1, "ids_ryuko_2026-12-10.txt", 1, "Ryuko", "2026-12-09 20:00", "ranked", "demo note", 1, "recorded", 0, None),
             (game2, "ids_ryuko_2026-12-10.txt", 2, "Ryuko", "2026-12-09 19:55", "ranked", "demo note", 1, "wanted", 0, None)]
    qrows += [(f"QDEMO{i:04d}", "ids_ryuko_2026-12-10.txt", i + 2, "Ryuko", f"2026-12-09 19:{50 - i:02d}", "ranked", "demo note", 1, "wanted", 0, None) for i in range(1, 4)]
    qrows += [(f"QBLUE{i:04d}", "ids_bluefox_2026-12-12.txt", i, "Bluefox", f"2026-12-11 18:{i:02d}", "ranked", "demo note", 5, st, att, err)
              for i, (st, att, err) in enumerate([("wanted", 0, None), ("failed", 2, "C:\\demo\\private path"), ("expired", 1, "No such replays"), ("dropped", 0, None)], 1)]
    qrows += [("QCOOS0001", "ids_coosco_session_2026-12-12.txt", 1, "Okidoki", "2026-12-11 17:00", "custom_room", "demo note", 5, "wanted", 0, None)]
    con.executemany("insert into capture_queue values (?,?,?,?,?,?,?,?,?,?,?,'2026-12-12T10:00:00','2026-12-12T11:00:00')", qrows)
    con.commit(); con.close()
    print("demo source written:", out)


if __name__ == "__main__":
    a = sys.argv
    main(a[1] if len(a) > 1 else "demo_source.db", int(a[a.index("--seed") + 1]) if "--seed" in a else 7)
