"""extras (2026-12-03, for the MCP server): summaries of the two big capture tables, then the raw rows are dropped.

- combo_route_summary: per set, player, character and route: combos, kills, damage, Drive and super spent before, carry,
  side switches (from the tools' combo_routes; damage = the victim's life before minus after).
- round_openers (2026-12-09): each player's first decision press of a round (round timer 95+) and the opponent's.
- defense_presses (2026-12-08): the wake-up and after-block presses one by one (for the MCP defense_choices tool).
- press_summary: per set, player, character, situation (ctx), move and outcome: decision presses and their net damage (from
  the tools' press_outcomes, capture_extras.py). Throw presses on wake-up or after blocking are throw techs, as in
  full_review_decision_presses.py.
jump_ins, whiff_windows, punish_windows, corner_time and fireball_rushes ship as copied. Each part is skipped when the
source has no such table."""


def _has(con, t):
    return bool(con.execute("select 1 from sqlite_master where type='table' and name=?", (t,)).fetchone())


def build(con, cfg):
    n = 0
    if _has(con, "combo_routes"):
        con.execute("""insert into combo_route_summary
            select set_key, attacker_id, attacker_char, route, count(*), sum(coalesce(killed, 0)),
                   sum(max(0, coalesce(victim_hp_before, 0) - coalesce(victim_hp_after, 0))),
                   sum(coalesce(drive_before, 0)), sum(coalesce(super_before, 0)), sum(coalesce(carry, 0)), sum(coalesce(side_switch, 0))
            from combo_routes where route is not null group by set_key, attacker_id, attacker_char, route""")
        n += con.execute("select count(*) from combo_route_summary").fetchone()[0]
        con.execute("drop table combo_routes")
    if _has(con, "press_outcomes"):
        con.execute("""insert into press_summary
            select set_key, player_id, character, ctx,
                   case when move = 'Throw attempt' and ctx in ('wake-up', 'after blocking') then 'Throw tech' else move end,
                   outcome, count(*), sum(coalesce(damage, 0))
            from press_outcomes group by 1, 2, 3, 4, 5, 6""")
        n += con.execute("select count(*) from press_summary").fetchone()[0]
        # 2026-12-04: offensive throw attempts (not techs: wake-up and after-block throw presses are techs) for the set page's Throws section
        con.execute("drop table if exists throw_attempts")
        con.execute("""create table throw_attempts as select set_key, replay_id, round, round_timer, player_id, outcome, damage
                       from press_outcomes where move = 'Throw attempt' and ctx not in ('wake-up', 'after blocking')""")
        con.execute("create index if not exists ix_throw_attempts_set on throw_attempts (set_key)")
        # 2026-12-08: wake-up and after-block presses one by one, for the MCP's defense_choices (reversal outcomes by move,
        # button timing outcomes); joined to timings by replay, round, timer and move
        con.execute("drop table if exists defense_presses")
        con.execute("""create table defense_presses as select set_key, replay_id, round, round_timer, player_id, character, ctx, move, outcome, damage
                       from press_outcomes where ctx in ('wake-up', 'after blocking')""")
        con.execute("create index if not exists ix_defense_presses on defense_presses (player_id, set_key)")
        # 2026-12-09: round openers, each player's first decision press of a round in its first ~4 seconds (round timer 95+),
        # with the opponent's opener in the same round (for the MCP's round_openers and the player page)
        con.execute("drop table if exists round_openers")
        con.execute("""create table round_openers as
            with ranked as (
                select p.set_key, p.replay_id, p.round, p.round_timer, p.player_id, p.character, p.move, p.outcome, p.damage,
                       row_number() over (partition by p.replay_id, p.round, p.player_id order by p.round_timer desc, p.rowid) rn
                from press_outcomes p where p.round_timer >= 95),
            firsts as (select * from ranked where rn = 1)
            select f.set_key, f.replay_id, f.round, f.round_timer, f.player_id, f.character, f.move, f.outcome, f.damage,
                   case when f.player_id = s.focus_player_id then s.opp_player_id else s.focus_player_id end opp_id, o.move opp_move
            from firsts f join sets s on s.set_key = f.set_key
            left join firsts o on o.replay_id = f.replay_id and o.round = f.round and o.player_id != f.player_id""")
        con.execute("create index if not exists ix_round_openers on round_openers (player_id, set_key)")
        con.execute("create index if not exists ix_round_openers_opp on round_openers (opp_id, set_key)")
        con.execute("drop table press_outcomes")
    for t, cols in (("jump_ins", "defender_id, set_key"), ("whiff_windows", "punisher_id, set_key"), ("punish_windows", "defender_id, set_key"),
                    ("corner_time", "player_id, set_key"), ("fireball_rushes", "player_id, set_key")):
        if _has(con, t):
            con.execute(f"create index if not exists {t}_by_player on {t} ({cols})")
    return n
