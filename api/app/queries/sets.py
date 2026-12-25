import json
from ..db import rows, one
from ..util import loads

DOCS = ("story", "story_games", "set_gameplan", "tournament", "findings", "fixes", "training", "punish", "habits", "archetypes")
# extra tournament write-ups from the other player's side are stored as "tournament_<player>"
is_doc = lambda name: name in DOCS or name.startswith("tournament_")


def played_at(a):
    """SQL for when a set was played, as 'YYYY-MM-DD HH:MM' from its last game (2026-12-10). games.played_time is a full
    'YYYY-MM-DD HH:MM', a bare 'HH:MM' (older sets: the set's played_date is the day) or null (falls back to the date alone,
    which sorts after the timed sets of that day when newest is first). Comparing the raw column mixed the formats."""
    return (f"coalesce((select max(case when length(g.played_time) >= 16 then substr(g.played_time, 1, 16) "
            f"when g.played_time like '__:__' then {a}.played_date || ' ' || g.played_time end) "
            f"from games g where g.set_key = {a}.set_key), {a}.played_date)")


# T-158 (2026-12-20): readers see one figure, block punishes (close range); the ranged (mid) block punish counters stay
# internal (the tools keep them; reviews name them only as a leak), so a set's stats leave them out.
INTERNAL_COUNTERS = {"punish_windows_mid", "punishes_landed_mid", "punish_windows_mid_mv", "punishes_landed_mid_mv",
                     "unsafe_blocked", "unsafe_at_range", "unsafe_at_range_punished", "lights_thrown",   # T-159 / T-160 (2026-12-20)
                     "carry_flags", "carry_rounds"}   # T-157 (2026-12-21): the corner carry check


def detail(set_key):
    s = one("""select ss.*, a.name as p1_name, b.name as p2_name from set_summary ss
               join players a on a.player_id=ss.p1_id join players b on b.player_id=ss.p2_id where ss.set_key=:k""", k=set_key)
    if not s:
        return None
    k = set_key
    players = rows("""select ps.*, p.name from player_set ps join players p on p.player_id=ps.player_id where ps.set_key=:k""", k=k)
    for p in players:
        pid = p["player_id"]
        p["spectra"] = rows("select axis, score, label, evidence from spectra where set_key=:k and player_id=:pid", k=k, pid=pid)
        try:   # the set's style labels as the tools stored them (schema 1.10, 2026-12-17); older snapshots: the page computes them
            p["style_labels"] = rows("select label, pair, strength, tell from style_labels where set_key=:k and player_id=:pid order by rank", k=k, pid=pid)
        except Exception:
            p["style_labels"] = None
        p["read"] = one("select archetype, lean, confidence, evidence, counter_note, risk_tolerance, temperament from reads where set_key=:k and player_id=:pid", k=k, pid=pid)
        p["habits"] = rows("select kind, area, habit, seen, times, fix, confidence, source from habits where set_key=:k and player_id=:pid order by habit_row", k=k, pid=pid)
        p["stats"] = {r["metric"]: r["value"] for r in rows("select metric, value from set_stats where set_key=:k and player_id=:pid", k=k, pid=pid)
                      if r["metric"] not in INTERNAL_COUNTERS}
        p["baseline"] = _baseline(k, pid)
        # per game: {replay_id: {metric: value}} (game_stats; sets ingested before it existed have none), for the set tabs' game filter
        p["game_stats"] = {}
        if one("select 1 as x from sqlite_master where type in ('table', 'view') and name='game_stats'"):
            for r in rows("select replay_id, metric, value from game_stats where set_key=:k and player_id=:pid", k=k, pid=pid):
                if r["metric"] not in INTERNAL_COUNTERS: p["game_stats"].setdefault(r["replay_id"], {})[r["metric"]] = r["value"]
    docs = {r["dataset"]: loads(r["rows"], []) for r in rows("select dataset, rows from review_docs where set_key=:k", k=k) if is_doc(r["dataset"])}
    return {
        "summary": s,
        "games": rows("""select replay_id, game_no, played_time, p1_player_id, p2_player_id, p1_char, p2_char, p1_control, p2_control,
                                p1_mr, p2_mr, p1_rank, p2_rank, winner_player_id, round_score, round_winners
                         from games where set_key=:k order by game_no""", k=k),
        "players": players,
        "predictions": [dict(r, body=loads(r.pop("body_json"), {})) for r in rows("select * from predictions where set_key=:k order by idx", k=k)],
        "docs": docs,
        "hits": rows("select * from hits where set_key=:k order by replay_id, round, round_timer desc", k=k),
        "events": rows("select * from events where set_key=:k", k=k),
        "resources": rows("select * from resources where set_key=:k", k=k),
        "parries": rows("select * from parries where set_key=:k", k=k),
        "lethal_chances": rows("select l.*, h.kd_adv as route_taken_oki from lethal_chances l left join hits h on h.hit_id = l.hit_id where l.set_key=:k order by l.replay_id, l.round, l.round_timer desc", k=k)
        if one("select 1 as x from sqlite_master where type='table' and name='lethal_chances'") else [],
        # 2026-12-04: throw attempts (normal throws) and what came of each, for the Offense / Defense tab's throw section
        "throw_attempts": rows("select replay_id, round, round_timer, player_id, outcome, damage from throw_attempts where set_key=:k", k=k)
        if one("select 1 as x from sqlite_master where type='table' and name='throw_attempts'") else [],
        # 2026-12-13 (tools docs/situations.md): pokes for the Neutral tab, oki and pressure strings for the Offense tab
        **{name: (rows(f"select * from {name} where set_key=:k order by replay_id, round, " + order, k=k)
                  if one("select 1 as x from sqlite_master where type='table' and name=:n", n=name) else [])
           for name, order in (("pokes", "round_timer desc"), ("oki_strings", "string_no, idx"), ("pressure_strings", "string_no, idx"))},
    }


def _baseline(k, pid):
    """The configured player's set against their own previous 7 days (player_baseline, written by the tools); [] otherwise."""
    if not one("select 1 as x from sqlite_master where type='table' and name='player_baseline'"):
        return []
    return rows("""select metric, label, value, baseline, n_sets, delta, delta_score, window_days from player_baseline
                   where set_key=:k and player_id=:pid order by metric""", k=k, pid=pid)


def all_sets():
    """Every set, newest first (for browsing without a player)."""
    return rows(f"""select ss.set_key, ss.played_date, ss.context, ss.format, ss.review, ss.p1_id, ss.p2_id, a.name as p1_name, b.name as p2_name,
                          ss.p1_char, ss.p2_char, ss.p1_games, ss.p2_games, ss.winner_id, ss.game_scores,
                          ss.p1_mr, ss.p2_mr, ss.p1_league, ss.p2_league, ss.has_prediction, ss.prediction_correct
                   from set_summary ss join players a on a.player_id=ss.p1_id join players b on b.player_id=ss.p2_id
                   order by {played_at('ss')} desc, ss.set_key desc""")


def recent(limit=12):
    """Latest reviewed sets: by the day (not the time, 2026-12-09) each set was first reviewed (sets.reviewed_at, from tools 2026-11-26), then by
    when it was played, to the minute (played_at, 2026-12-10: same-day sets used to fall back to set-key order), then review time.
    Older snapshots without reviewed_at fall back to the played date."""
    has = any(r["name"] == "reviewed_at" for r in rows("select name from pragma_table_info('sets')"))
    rev = "s.reviewed_at" if has else "null"
    return rows(f"""select ss.set_key, ss.played_date, {rev} as reviewed_at, ss.context, ss.review, ss.p1_id, ss.p2_id, a.name as p1_name, b.name as p2_name,
                          ss.p1_char, ss.p2_char, ss.p1_games, ss.p2_games, ss.winner_id
                   from set_summary ss join players a on a.player_id=ss.p1_id join players b on b.player_id=ss.p2_id
                   left join sets s on s.set_key = ss.set_key
                   order by substr(coalesce({rev}, ss.played_date), 1, 10) desc, {played_at('ss')} desc, {rev} desc, ss.set_key desc limit :n""", n=limit)


def by_replay(replay_id):
    """The set a replay (one game) belongs to: {replay_id, set_key, game_no, played_time}, or None. Replay IDs are
    matched without case or surrounding spaces."""
    return one("""select g.replay_id, g.set_key, g.game_no, g.played_time from games g
                  join set_summary ss on ss.set_key = g.set_key
                  where upper(g.replay_id) = upper(:r)""", r=(replay_id or "").strip())
