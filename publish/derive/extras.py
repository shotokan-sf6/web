"""extras (2026-12-03, for the MCP server): summaries of the two big capture tables, then the raw rows are dropped.

- combo_route_summary: per set, player, character and route: combos, kills, damage, Drive and super spent before, carry,
  side switches (from the tools' combo_routes; damage = the victim's life before minus after).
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
        con.execute("drop table press_outcomes")
    for t, cols in (("jump_ins", "defender_id, set_key"), ("whiff_windows", "punisher_id, set_key"), ("punish_windows", "defender_id, set_key"),
                    ("corner_time", "player_id, set_key"), ("fireball_rushes", "player_id, set_key")):
        if _has(con, t):
            con.execute(f"create index if not exists {t}_by_player on {t} ({cols})")
    return n
