"""SHOTOKAN MCP server (2026-12-03): read-only tools over the published snapshot, for invited users' AI clients.

Mounted by main.py at /mcp (Streamable HTTP, stateless, JSON responses) when SHOTOKAN_MCP_TOKENS points to a token file.
Every tool calls the same route function the website's API uses, so an MCP answer always matches the site. Access is a
per-person bearer token (mcp_auth.py; tokens managed with deploy/mcp_token.py). Data is not anonymized: access is
invite-only. Plan for OAuth: docs/mcp.md."""
import html as H, logging, re
from fastapi import HTTPException
from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations
from .mcp_auth import current_label
from .routers import players as RP, sets as RS, head_to_head as RH, matchups as RM, analysis as RA, reports as RR, characters as RC, meta as RMETA, rankings as RK
from .queries import reports as QR, capture_queue as CQ
from .util import wrap

log = logging.getLogger("shotokan.mcp")

INSTRUCTIONS = """SHOTOKAN: reviewed Street Fighter 6 sets (replay captures analysed frame by frame) and what they say about players.
Start with search_players (a name or CFN ID) to get a player_id, then get_player / get_player_sets / get_set.
Terms: a set is a match between two players (ranked FT2 or a custom-room block); a player archetype is pooled over 10+ sets on one
character (Rushdown, Observer, Counter-puncher, Wall, Maniac, Footsies Enjoyer, Space controller, Zoner, Grappler, Throw-heavy, Balanced;
"A / B" when the player sits between two); a set style is how someone played one set (Aggressive, Balanced, Defensive, Fundamentalist). Spectra are 1-5 scores between two opposite
ends. Timestamps are written G1 R2 @77 (game, round, round timer). The data is about real players; it is shared with you by invitation,
so don't republish it."""

mcp = MCPServer(name="SHOTOKAN", title="SHOTOKAN SF6 replay reviews", instructions=INSTRUCTIONS, version="1.0")
RO = ToolAnnotations(readOnlyHint=True, idempotentHint=True, openWorldHint=False)   # every tool only reads the snapshot


def http_app():
    """The Streamable HTTP app (POST /mcp): stateless and JSON responses, so any worker can answer any request. The Host check
    is for servers bound to localhost; this one sits behind nginx with bearer tokens."""
    return mcp.streamable_http_app(streamable_http_path="/mcp", json_response=True, stateless_http=True,
                                   transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False))


def _call(name, fn, *a, **k):
    """Run a route function; log who called what; turn HTTP errors into a plain error the client can show."""
    log.info("mcp tool=%s user=%s args=%s", name, current_label(), {**dict(enumerate(a)), **k})
    try:
        return fn(*a, **k)
    except HTTPException as e:
        return {"error": e.detail, "status": e.status_code}


@mcp.tool(annotations=RO)
def search_players(query: str, limit: int = 10) -> dict:
    """Find players by name, past name or CFN ID. Returns player_id, name, CFN ID, characters and set counts."""
    return _call("search_players", RP.search, query, min(max(limit, 1), 50))


@mcp.tool(annotations=RO)
def list_players(flag: str | None = None, character: str | None = None, archetype: str | None = None, limit: int = 50) -> dict:
    """Players with reviewed sets, most sets first. Filters: flag (e.g. 'notable', 'us', 'jp', 'exdojo', 'fightrise', 'nfc', 'azfgc'),
    a character they play, or a player archetype. Each row has player_archetype (on their main character) and flags."""
    log.info("mcp list_players filters flag=%s character=%s archetype=%s", flag, character, archetype)
    r = _call("list_players", RP.players)
    rows = r.get("data", [])
    if flag: rows = [p for p in rows if any(f["flag"] == flag for f in p.get("flags", []))]
    if character: rows = [p for p in rows if any((c[0] if isinstance(c, list) else c) == character for c in p.get("characters") or [])]
    if archetype: rows = [p for p in rows if (p.get("player_archetype") or "").lower() == archetype.lower()]
    rows = sorted(rows, key=lambda p: -(p.get("sets") or 0))
    return {**r, "data": rows[:min(max(limit, 1), 200)], "total": len(rows)}


@mcp.tool(annotations=RO)
def get_player(player_id: int) -> dict:
    """A player's profile: record, characters, rank, player archetypes per character, usual set style, spectra, per-game averages,
    damage taken by situation, strengths and leaks, flags, recent opponents."""
    return _call("get_player", RP.profile, player_id)


@mcp.tool(annotations=RO)
def get_player_set_styles(player_id: int) -> dict:
    """A player's set styles (one per set): counts with wins and losses, spectra in won vs lost sets, when they change style, and
    the set-by-set timeline."""
    return _call("get_player_set_styles", RP.archetypes, player_id)


@mcp.tool(annotations=RO)
def get_player_sets(player_id: int, opponent_id: int | None = None, character: str | None = None, result: str | None = None,
                    context: str | None = None, date_from: str | None = None, date_to: str | None = None, page: int = 1) -> dict:
    """A player's sets from their side, newest first, 25 a page, with totals. result: 'won' or 'lost'; context: 'ranked' or 'other';
    dates as YYYY-MM-DD. Use get_set with a set_key for the full review."""
    return _call("get_player_sets", RP.sets, player_id, opponent=opponent_id, character=character, result=result, review=None,
                 context=context, band=None, date_from=date_from, date_to=date_to, page=page, per_page=25)


@mcp.tool(annotations=RO)
def get_player_mr(player_id: int, character: str | None = None, date_from: str | None = None, date_to: str | None = None) -> dict:
    """MR over time from reviewed ranked games (one point per game), optionally for one character or a date range."""
    return _call("get_player_mr", RP.mr, player_id, date_from=date_from, date_to=date_to, character=character)


@mcp.tool(annotations=RO)
def get_player_winrates(player_id: int, ranked_only: bool = False) -> dict:
    """Game win rates per character played: by the opponent's MR band and by opponent character, plus head to head per opponent."""
    return _call("get_player_winrates", RP.winrates, player_id, context="ranked" if ranked_only else None)


@mcp.tool(annotations=RO)
def get_set(set_key: str) -> dict:
    """One set in full: games and rounds, both players, the review (story, habits, reads, gameplans, fixes) where written, the
    blind prediction and its grade, stats, spectra and damage taken."""
    return _call("get_set", RS.detail, set_key)


@mcp.tool(annotations=RO)
def find_set_by_replay(replay_id: str) -> dict:
    """Which set a replay ID (one game, e.g. 9UR8PYY8X) belongs to, and its game number."""
    return _call("find_set_by_replay", RS.replay, replay_id.strip().upper())


@mcp.tool(annotations=RO)
def list_sets(query: str | None = None, result: str | None = None, context: str | None = None, page: int = 1) -> dict:
    """Every reviewed set, newest first, 25 a page; with query (a player name or CFN ID) that player's sets, or the candidate players
    when the name matches several."""
    return _call("list_sets", RS.list_sets, q=query, player=None, result=result, review=None, context=context, page=page, per_page=25)


@mcp.tool(annotations=RO)
def head_to_head(player_a_id: int, player_b_id: int) -> dict:
    """Two players against each other: every set between them, the record, and their per-game stats side by side."""
    return _call("head_to_head", RH.h2h, player_a_id, player_b_id)


@mcp.tool(annotations=RO)
def character_matchups(band: str | None = None, ranked_only: bool = False) -> dict:
    """Game win rates of every character against every other in the reviewed sets, optionally for one MR band (see site_info for bands)."""
    return _call("character_matchups", RM.matchups, band=band, context="ranked" if ranked_only else "all")


@mcp.tool(annotations=RO)
def list_characters() -> dict:
    """Characters with combo data (efficient, side-switch and lethal routes found in the reviewed sets)."""
    return _call("list_characters", RC.characters)


@mcp.tool(annotations=RO)
def get_character(slug: str) -> dict:
    """One character's combo sheet: most-used and most efficient routes, lethal routes, Drive Impact and jump-in combos. slug like 'cammy'."""
    return _call("get_character", RC.character, slug.strip().lower())


@mcp.tool(annotations=RO)
def archetypes(band: str | None = None, ranked_only: bool = True) -> dict:
    """Player archetypes (who is which, 10+ sets per character) and set styles: share, win rates, head to head, spectra by style."""
    return _call("archetypes", RA.archetypes, band=band, context="ranked" if ranked_only else "all")


@mcp.tool(annotations=RO)
def winning_traits(view: str = "all") -> dict:
    """What winning players do: the winner and loser of each set compared stat by stat (MR-weighted). view: 'all' or 'others'
    (sets without the site owner)."""
    return _call("winning_traits", RA.traits, view="others" if view == "others" else "all")


@mcp.tool(annotations=RO)
def mr_bands(ranked_only: bool = True) -> dict:
    """Stats by MR band: how play changes from below 1400 MR up to 2100+ (per-game rates, spectra, set styles, damage taken)."""
    return _call("mr_bands", RA.mr_bands, view="all", context="ranked" if ranked_only else "all")


@mcp.tool(annotations=RO)
def observations(topic: str | None = None) -> dict:
    """Dated written findings (obs-NNNN): what winners do, what struggling players do, and model changes. topic: Winning,
    Struggling, Model change or Other."""
    return _call("observations", RA.observations, topic=topic)


@mcp.tool(annotations=RO)
def list_reports(player_id: int | None = None) -> dict:
    """Written coaching and progress reports (title, summary, date, players), optionally for one player."""
    return _call("list_reports", RR.reports, player=player_id)


@mcp.tool(annotations=RO)
def get_report(report_id: str) -> dict:
    """One report as plain text (the HTML page with tags removed)."""
    r = _call("get_report", RR.report, report_id)
    if "error" in r: return r
    html = QR.html(report_id) or ""
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
    text = re.sub(r"<br\s*/?>|</(p|li|h[1-6]|tr|div)>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"[ \t]+", " ", re.sub(r"\n\s*\n+", "\n\n", text)).strip()
    return {**r, "text": H.unescape(text)}


@mcp.tool(annotations=RO)
def site_info() -> dict:
    """Snapshot info (when the data was published), counts of players / sets / games / hits, MR band definitions, recent sets."""
    return _call("site_info", RMETA.meta)


# ---- Report tools (2026-12-03): the data behind the coaching reports (api/app/queries/stats.py) --------------------------------
from .queries import stats as ST, players as QPL

WINDOW = ("Window filters (all optional): character, date_from / date_to (YYYY-MM-DD), context ('ranked' or 'other'), "
          "opponent_character, last_n_sets (the newest N after the other filters). Rates are per round unless the name ends in _pct.")


def _player(player_id):
    p = QPL.profile(player_id)
    return {"player_id": p["player_id"], "name": p["name"], "cfn_id": p.get("cfn_id")} if p else None


def _sets(tool, player_id, character=None, date_from=None, date_to=None, context=None, opponent_character=None, last_n_sets=None):
    log.info("mcp tool=%s user=%s player=%s character=%s from=%s to=%s context=%s opp_char=%s last_n=%s", tool, current_label(), player_id,
             character, date_from, date_to, context, opponent_character, last_n_sets)
    who = _player(player_id)
    if not who: return None, None, {"error": "player not found", "status": 404}
    sets = ST.select_sets(player_id, character, date_from, date_to, context, opponent_character, last_n_sets)
    win = {"player": who, "character": character, "date_from": date_from, "date_to": date_to, "context": context,
           "opponent_character": opponent_character, "last_n_sets": last_n_sets, "sets": len(sets),
           "first": sets[0]["played_date"] if sets else None, "last": sets[-1]["played_date"] if sets else None}
    return who, sets, win


@mcp.tool(annotations=RO)
def player_stats(player_id: int, character: str | None = None, date_from: str | None = None, date_to: str | None = None,
                 context: str | None = None, opponent_character: str | None = None, last_n_sets: int | None = None) -> dict:
    """Pooled per-round stats over a window of a player's sets, with the opponents' numbers over the same sets: button economy
    (decision presses, damage per press, press share), counter hits, throws and techs, anti-air rate, perfect parries, Drive Rush
    classes, burnouts, after-block and wake-up choices, punish and whiff-punish rates, the punish starter check (punish_starter_optimal_pct,
    punish_damage_gap and their window bands _46 / _710 / _11), light confirms (ch_light_confirm_pct, pc_light_confirm_pct,
    clean_light_confirm_pct: ground lights turned into a combo when the route library had one, by counter hit / punish counter /
    clean hit, flagged captures only; ch_route_pct: counter-hit-only routes taken), lethals, corner time, Drive and super spent,
    and damage taken by situation. Window filters (all optional): character, date_from / date_to (YYYY-MM-DD), context ('ranked' or 'other'), opponent_character, last_n_sets (the newest N after the other filters). Rates are per round unless the name ends in _pct."""
    who, sets, win = _sets("player_stats", player_id, character, date_from, date_to, context, opponent_character, last_n_sets)
    if who is None: return win
    return {"window": win, **ST.pool(player_id, sets)}


@mcp.tool(annotations=RO)
def compare_players(player_a_id: int, player_b_id: int, character_a: str | None = None, character_b: str | None = None,
                    date_from: str | None = None, date_to: str | None = None, context: str | None = None) -> dict:
    """Two players side by side over their own sets (not only sets against each other): every key metric for A and B and the
    difference (A minus B), plus each player's opponents' numbers. Good for button economy and style comparisons."""
    wa = _sets("compare_players", player_a_id, character_a, date_from, date_to, context)
    wb = _sets("compare_players", player_b_id, character_b, date_from, date_to, context)
    if wa[0] is None: return wa[2]
    if wb[0] is None: return wb[2]
    a, b = ST.pool(player_a_id, wa[1]), ST.pool(player_b_id, wb[1])
    return {"a": {"window": wa[2], "sets": a.get("sets"), "rounds": a.get("rounds")}, "b": {"window": wb[2], "sets": b.get("sets"), "rounds": b.get("rounds")},
            "rows": ST.compare(a, b) if a.get("me") and b.get("me") else [], "a_opponents": a.get("opponents_vs_me"), "b_opponents": b.get("opponents_vs_me"),
            "a_taken_by_situation": a.get("taken_by_situation"), "b_taken_by_situation": b.get("taken_by_situation")}


@mcp.tool(annotations=RO)
def compare_to_baseline(player_id: int, character: str | None = None, recent_sets: int = 10, recent_from: str | None = None,
                        recent_to: str | None = None, baseline: str = "own", context: str | None = None) -> dict:
    """A player's recent sets against a baseline. Recent = the newest `recent_sets` (default 10) or recent_from / recent_to.
    baseline: 'own' (the player's own earlier sets), 'character' (everyone else on the same character), 'mr_band' (everyone in
    the player's recent MR band), or 'notables' (notable players on the same character). Each metric has the recent value,
    the baseline, the difference, the baseline's per-set spread, and a flag when the change is bigger than a window this size
    usually shows. Only reviewed sets count; small windows are hints."""
    if recent_from or recent_to:
        who, recent, win = _sets("compare_to_baseline", player_id, character, recent_from, recent_to, context)
    else:
        who, recent, win = _sets("compare_to_baseline", player_id, character, None, None, context, None, recent_sets)
    if who is None: return win
    if not recent: return {"window": win, "note": "no recent sets match"}
    rk = {x["set_key"] for x in recent}
    char = character or __import__("collections").Counter(x["character"] for x in recent).most_common(1)[0][0]
    if baseline == "own":
        base = [x for x in ST.select_sets(player_id, character, None, None, context) if x["set_key"] not in rk and x["played_date"] <= recent[0]["played_date"]]
        a, b, rows_ = ST.baseline_compare(player_id, recent, base, base_pid=player_id)
        desc = f"{who['name']}'s own {len(base)} earlier sets" + (f" on {character}" if character else "")
    else:
        if baseline == "character":
            base = ST._group_sets(character=char, exclude_pid=player_id, context=context); desc = f"everyone else on {char}"
        elif baseline == "mr_band":
            bands = __import__("collections").Counter(x["band"] for x in recent if x["band"])
            band = bands.most_common(1)[0][0] if bands else None
            if not band: return {"window": win, "note": "the recent sets have no MR band (opponents or player without MR)"}
            base = ST._group_sets(band=band, exclude_pid=player_id, context=context); desc = f"everyone else in MR band {band}"
        elif baseline == "notables":
            base = ST._group_sets(character=char, pids=ST.notable_ids() - {player_id}, context=context); desc = f"notable players on {char}"
        else:
            return {"error": "baseline must be own, character, mr_band or notables"}
        a, b, rows_ = ST.baseline_compare(player_id, recent, base)
    return {"window": win, "baseline": {"what": desc, "sets": b.get("sets"), "players": b.get("players"), "rounds": b.get("rounds")},
            "recent": {"sets": a.get("sets"), "rounds": a.get("rounds"), "record": f"{a.get('sets_won')}-{a.get('sets_lost')}", "mr_median": a.get("mr_median")},
            "rows": rows_, "flagged": [r for r in rows_ if r["flag"]], "recent_taken_by_situation": a.get("taken_by_situation")}


@mcp.tool(annotations=RO)
def wins_vs_losses(player_id: int, character: str | None = None, date_from: str | None = None, date_to: str | None = None,
                   context: str | None = None) -> dict:
    """A player's numbers in won sets against lost sets (same window filters), plus what their opponents did differently and
    where the damage they took came from in each. Shows what decides that player's sets."""
    who, sets, win = _sets("wins_vs_losses", player_id, character, date_from, date_to, context)
    if who is None: return win
    return {"window": win, **ST.wins_vs_losses(player_id, sets)}


@mcp.tool(annotations=RO)
def damage_breakdown(player_id: int, character: str | None = None, date_from: str | None = None, date_to: str | None = None,
                     context: str | None = None, opponent_character: str | None = None, last_n_sets: int | None = None) -> dict:
    """Where a player's damage comes from and where they get hit: damage dealt by starter, hit kind and situation; damage taken
    by situation (counter-hit at mid range, walked in, opened up on block...) and by the opponents' starters; counter hits left
    as single hits (unconverted). Window filters (all optional): character, date_from / date_to (YYYY-MM-DD), context ('ranked' or 'other'), opponent_character, last_n_sets (the newest N after the other filters). Rates are per round unless the name ends in _pct."""
    who, sets, win = _sets("damage_breakdown", player_id, character, date_from, date_to, context, opponent_character, last_n_sets)
    if who is None: return win
    return {"window": win, **ST.damage_breakdown(player_id, sets)}


@mcp.tool(annotations=RO)
def lethals(player_id: int, character: str | None = None, date_from: str | None = None, date_to: str | None = None,
            context: str | None = None, last_n_sets: int | None = None) -> dict:
    """Lethal chances: combos where a route the character has landed would have killed, converted or missed, with the route
    taken and the route that would have killed (its damage vs the opponent's life), newest first; plus the opponents' rate."""
    who, sets, win = _sets("lethals", player_id, character, date_from, date_to, context, None, last_n_sets)
    if who is None: return win
    return {"window": win, **ST.lethals(player_id, sets)}


@mcp.tool(annotations=RO)
def drive_economy(player_id: int, character: str | None = None, date_from: str | None = None, date_to: str | None = None,
                  context: str | None = None, last_n_sets: int | None = None) -> dict:
    """Drive and super: bars spent per round on Drive Rush, OD, Drive Impact and Drive Parry, Drive lost blocking and to hits,
    the three Drive Rush classes, burnouts, super spent, and fireball Drive Rush value where the character has a fireball."""
    who, sets, win = _sets("drive_economy", player_id, character, date_from, date_to, context, None, last_n_sets)
    if who is None: return win
    p = ST.pool(player_id, sets)
    keys = ["drive_bars_spent", "drive_rush_bars", "od_bars", "drive_impact_bars", "drive_parry_bars", "drive_lost_blocking", "drive_lost_to_hits",
            "raw_drive_rush", "pressure_drive_rush_cancel", "combo_drive_rush_cancel", "burnouts", "super_bars_spent", "drive_reversals", "perfect_parries"]
    return {"window": win, "rounds": p.get("rounds"), "me": {k: (p.get("me") or {}).get(k) for k in keys},
            "opponents": {k: (p.get("opponents_vs_me") or {}).get(k) for k in keys}, "fireball_rushes": ST.fireball_rushes(player_id, sets)}


@mcp.tool(annotations=RO)
def move_usage(player_id: int, character: str, date_from: str | None = None, date_to: str | None = None, context: str | None = None) -> dict:
    """How often a player uses each move per round on one character, against everyone's average on that character (ratio > 1 =
    more than usual). Moves are the analyzer's names (e.g. 'Nightshade Pulse', 'BAS_JUMP_F' for forward jumps)."""
    who, sets, win = _sets("move_usage", player_id, character, date_from, date_to, context)
    if who is None: return win
    return {"window": win, **ST.move_usage(player_id, sets, character)}


@mcp.tool(annotations=RO)
def special_strengths(player_id: int, character: str | None = None, date_from: str | None = None, date_to: str | None = None,
                      context: str | None = None, opponent_character: str | None = None, last_n_sets: int | None = None) -> dict:
    """Which strength (L / M / H / OD) of each special a player uses, by situation: anti-air (pressed against a jump), wake-up,
    after blocking, neutral, pressure / oki, air, and in combos. Many specials are a different tool in each strength (a light DP
    is usually the anti-air version), so this shows the player's habit per special; with a character, the character-wide mix is
    added for comparison. Strengths are read from the inputs (since 2026-12-09). Window filters as in player_stats."""
    who, sets, win = _sets("special_strengths", player_id, character, date_from, date_to, context, opponent_character, last_n_sets)
    if who is None: return win
    return {"window": win, **ST.special_strengths(player_id, sets, character)}


@mcp.tool(annotations=RO)
def round_openers(player_id: int, character: str | None = None, date_from: str | None = None, date_to: str | None = None,
                  context: str | None = None, opponent_character: str | None = None, last_n_sets: int | None = None) -> dict:
    """Round starts: the player's first button of each round (within its first ~4 seconds) and the opponents' first buttons
    against them, with how each went (landed, blocked, got hit, net damage). most_common_share_pct says how predictable the
    opener is. A first press can be a reaction to the opponent's first move, so treat it as a tendency, not a fixed choice.
    Window filters as in player_stats."""
    who, sets, win = _sets("round_openers", player_id, character, date_from, date_to, context, opponent_character, last_n_sets)
    if who is None: return win
    return {"window": win, **ST.round_openers(player_id, sets)}


@mcp.tool(annotations=RO)
def anti_airs(player_id: int, character: str | None = None, date_from: str | None = None, date_to: str | None = None,
              context: str | None = None, opponent_character: str | None = None, last_n_sets: int | None = None,
              by_direction: bool = False, by_context: bool = False) -> dict:
    """Jump-ins at the player while they were free to act: the anti-air rate (ground anti-airs, air-to-airs and trades, as on the
    site), the rate by starting distance (squares), what the player pressed on the jumps that got through,
    what they anti-aired with, the jump attacks that hit or were blocked, and how the player's own jump-ins fared. Forward and
    neutral jumps are combined; by_direction=true adds a split (only when the user asks for it). by_context=true splits both
    sides by what came right before the jump (out_of_pressure: the jumper had just left blockstun; own_pressure: the defender
    had, with the gap in frames; knockdown; throw or throw tech; neutral): use it when the question is when or why jumps get
    through, e.g. jumps out of a blocked string. answers says what the player did about the jumps they were free for (stopped, parried, misinput,
    throw, other button, late, not ready ...), how often they were not ready by situation, and after_their_own_button: the jumps during the player's own button by the frames left
    to answer them (no time, 1-6, 7-14, 15+; the no-time ones would take inhuman reaction time, so they are not missed anti-airs), with the time their DPs take to input.
    at_their_own_fireball: the jumps at the player's own fireball by the frames it left them (no time, 1-7, 8 or more; no time is again inhuman reaction time), one fireball in neutral and a fireball
    trap apart, and the jumpers the fireball itself hit (not anti-airs: on neither side of anti_air_pct). Window filters (all optional): character, date_from / date_to (YYYY-MM-DD), context ('ranked' or 'other'), opponent_character, last_n_sets (the newest N after the other filters). Rates are per round unless the name ends in _pct."""
    who, sets, win = _sets("anti_airs", player_id, character, date_from, date_to, context, opponent_character, last_n_sets)
    if who is None: return win
    return {"window": win, **ST.anti_airs(player_id, sets, by_direction, by_context)}


@mcp.tool(annotations=RO)
def defense_choices(player_id: int | None = None, group: str | None = None, character: str | None = None, date_from: str | None = None,
                    date_to: str | None = None, context: str | None = None, opponent_character: str | None = None,
                    last_n_sets: int | None = None) -> dict:
    """What a player (or a group) does with each free wake-up and each free moment after blocking: invincible reversal, hold,
    Drive Parry, normal button by timing (reversal 0-1 frames, quick delay 2-4, safe delay 5-9, reactive delay 10-15, late 16-29), throw tech, jumps, backdash, air option.
    wakeup_ev: each wake-up option (block, throw tech, invincible reversal by frame data, armor / counter, not-invincible special or super,
    Drive Reversal, Drive Parry, backdash, jumps, instant / delayed air option, wake-up normal) against the opponent's oki choice
    (meaty, throw, covered), with the net damage per wake-up over 3 s after the option's Drive / super cost.
    Plus each reversal move's results (landed, blocked, parried, punished, net damage per use) and each button timing's
    results (landed, blocked, got hit, net damage per press) and the most used reversal-timing buttons. Give player_id, or group
    'notables' / 'character' / 'all' (with character to narrow it) for a baseline. Window filters (all optional): character, date_from / date_to (YYYY-MM-DD), context ('ranked' or 'other'), opponent_character, last_n_sets (the newest N after the other filters). Rates are per round unless the name ends in _pct."""
    if player_id is not None:
        who, sets, win = _sets("defense_choices", player_id, character, date_from, date_to, context, opponent_character, last_n_sets)
        if who is None: return win
        return {"window": win, **ST.defense_choices({(s["set_key"], player_id) for s in sets}, character)}
    log.info("mcp tool=defense_choices user=%s group=%s character=%s from=%s to=%s", current_label(), group, character, date_from, date_to)
    if group == "notables": base = ST._group_sets(character=character, pids=ST.notable_ids(), context=context)
    elif group in ("character", "all"):
        if group == "character" and not character: return {"error": "group 'character' needs a character"}
        base = ST._group_sets(character=character, context=context)
    else:
        return {"error": "give player_id, or group 'notables', 'character' or 'all'"}
    if context == "other": base = [x for x in base if x["context"] != "ranked"]
    if date_from: base = [x for x in base if (x["played_date"] or "") >= date_from]
    if date_to: base = [x for x in base if (x["played_date"] or "") <= date_to]
    win = {"group": group, "character": character, "date_from": date_from, "date_to": date_to, "context": context}
    return {"window": win, **ST.defense_choices({(x["set_key"], x["player_id"]) for x in base}, character)}


@mcp.tool(annotations=RO)
def whiff_punishes(player_id: int, character: str | None = None, date_from: str | None = None, date_to: str | None = None,
                   context: str | None = None, last_n_sets: int | None = None) -> dict:
    """Whiff-punish chances (the opponent's whiffed button recovered for 15+ frames with the player free and in reach): punished
    or missed, which whiffs were missed and what the player did instead; and the player's own punishable whiffs."""
    who, sets, win = _sets("whiff_punishes", player_id, character, date_from, date_to, context, None, last_n_sets)
    if who is None: return win
    return {"window": win, **ST.whiff_punishes(player_id, sets)}


@mcp.tool(annotations=RO)
def block_punishes(player_id: int, character: str | None = None, date_from: str | None = None, date_to: str | None = None,
                   context: str | None = None, last_n_sets: int | None = None) -> dict:
    """Block punishes: moves the player blocked at close range that were -5 or worse (unsafe on block), how many were punished and
    what happened instead (held, pressed but didn't connect, Drive Parry, jumped); and the unsafe moves the player threw out.
    Ranged (mid-range) windows are tracked internally and not returned (T-158, 2026-12-20): never add them to block punishes. Every move is named with
    its character ("Ryu 3HP", "Cammy 2HP"). punish_starters (2026-12-16): for the windows the player punished, the starter used
    vs the best available (highest-value library route that starts within the window and reaches, at the Drive / super the player
    spent): optimal_pct, damage_gap_per_punish, the same by window (-4 to -6, -7 to -10, -11 or worse), the starters used per band
    and the biggest misses as G R @timer with the set key. Quote a punished move as "<character> <move> (<advantage>)".
    Windows (2026-12-18): `block_punishes.windows` / `punished_pct` count stand-still windows (a starter reaches from where the player stood),
    `windows_with_movement` / `punished_pct_with_movement` the windows a starter reaches after walking, dashing or Drive Rushing
    in first; `windows_rule` says which a snapshot has. Always say which one you quote."""
    who, sets, win = _sets("block_punishes", player_id, character, date_from, date_to, context, None, last_n_sets)
    if who is None: return win
    return {"window": win, **ST.block_punishes(player_id, sets)}


@mcp.tool(annotations=RO)
def combo_routes(player_id: int, character: str | None = None, starter: str | None = None, date_from: str | None = None,
                 date_to: str | None = None, context: str | None = None) -> dict:
    """The combo routes a player actually used: by starter (combos, average damage) and the most used routes with kills, average
    damage, Drive and super they had before, carry and side switches. starter filters to one first button (e.g. '5HK').
    Compare with get_character for the character's most efficient routes."""
    who, sets, win = _sets("combo_routes", player_id, character, date_from, date_to, context)
    if who is None: return win
    return {"window": win, **ST.combo_routes(player_id, sets, starter)}


@mcp.tool(annotations=RO)
def decision_presses(player_id: int, character: str | None = None, date_from: str | None = None, date_to: str | None = None,
                     context: str | None = None, last_n_sets: int | None = None) -> dict:
    """The button economy in detail: decision presses per round by situation (neutral close / mid / far, after blocking, wake-up,
    own pressure, oki, after a hit, vs a jump, air), what each led to (landed, blocked, whiffed, parried, got hit), net damage per
    press, and the top moves per situation. Throw presses on wake-up or after blocking count as throw techs."""
    who, sets, win = _sets("decision_presses", player_id, character, date_from, date_to, context, None, last_n_sets)
    if who is None: return win
    return {"window": win, **ST.decision_presses(player_id, sets)}


@mcp.tool(annotations=RO)
def group_stats(group: str, character: str | None = None, band: str | None = None, context: str | None = None) -> dict:
    """A baseline group's pooled stats with no player needed: group 'character' (everyone on a character), 'notables' (notable
    players, optionally on one character), 'mr_band' (one MR band; band ids in site_info), or 'all'. Each metric has the pooled
    value and the per-set spread (sd, p25, median, p75). Use it to compare numbers from elsewhere, such as the user's own local
    SHOTOKAN data from a local MCP server (same definitions): a difference is unusual when |diff| > 2 x per_set_sd / sqrt(sets
    in their window)."""
    log.info("mcp tool=group_stats user=%s group=%s character=%s band=%s context=%s", current_label(), group, character, band, context)
    return ST.group_stats(group, character, band, context)


@mcp.tool(annotations=RO)
def notables_comparison(min_sets: int = 5) -> dict:
    """Each notable player (flagged) with min_sets+ sets against non-notable opponents, compared with those opponents in the same
    sets, and how many notables are higher on each measure. What separates strong players from their opponents."""
    log.info("mcp tool=notables_comparison user=%s", current_label())
    return _notables(min_sets)


@ST.cached
def _notables(min_sets):
    nb = ST.notable_ids(); out = []; held = __import__("collections").Counter(); keys = ["counter_hits", "throws", "anti_air_pct", "perfect_parries",
         "combo_drive_rush_cancel", "pressure_drive_rush_cancel", "damage_per_press", "cornering_pct", "super_bars_spent", "after_block_hold_pct",
         "wake_up_hold_pct", "burnouts", "close_punish_pct", "decision_presses"]
    for pid in nb:
        sets = [x for x in ST.select_sets(pid) if x["opp_id"] not in nb]
        if len(sets) < min_sets: continue
        p = ST.pool(pid, sets); who = _player(pid)
        row = {"player": who["name"] if who else pid, "player_id": pid, "sets": p["sets"], "won": p["sets_won"], "lost": p["sets_lost"],
               "metrics": {k: {"notable": p["me"].get(k), "opponents": p["opponents_vs_me"].get(k)} for k in keys}}
        for k in keys:
            a, b = p["me"].get(k), p["opponents_vs_me"].get(k)
            if a is not None and b is not None and a > b: held[k] += 1
        out.append(row)
    out.sort(key=lambda r: -r["sets"])
    return {"notables": len(out), "notable_higher_count": dict(held), "players": out}


# ---- Second batch (2026-12-03): vocabulary, search, similar players, trends, predictions, timelines, matchups, reference ---------
from .mcp_glossary import GLOSSARY

for _topic, _text in GLOSSARY.items():
    def _make(text):
        return lambda: text
    mcp.resource(f"shotokan://glossary/{_topic}", name=f"glossary-{_topic}", description=f"SHOTOKAN vocabulary: {_topic}",
                 mime_type="text/markdown")(_make(_text))


@mcp.tool(annotations=RO)
def buckler_rankings(region: str = "world", character: str | None = None, player: str | None = None, limit: int = 50) -> dict:
    """Capcom's Buckler Master ranking by MR (the site's Library > Buckler rankings), pulled every 12 hours: the top 500 players
    worldwide (one row per player, their highest-MR character) and the top 20 of each character; region 'na' gives North America
    (top 100 + top 20 per character, with na_rank). character: a name or id (e.g. 'Cammy', 'mbison') for that character's list
    (place = place on it, rank = worldwide MR rank). player: a name or CFN ID, searched across every list. Rows carry player_id and
    flags when the player has reviewed sets here. pulled_at says how fresh it is."""
    r = _call("buckler_rankings", RK.rankings)
    if "error" in r: return r
    d = r["data"]; na = region.lower() in ("na", "north america", "north_america")
    overall, chars = (d["na_overall"], d["na_characters"]) if na else (d["overall"], d["characters"])
    out = {"pulled_at": d["pulled_at"], "region": "North America" if na else "Worldwide"}
    lim = min(max(limit, 1), 500)
    if player:
        q = player.strip().lower()
        hit = lambda x: q == str(x.get("cfn_id") or "") or q in (x.get("name") or "").lower()
        out["overall"] = [x for x in overall if hit(x)]
        out["characters"] = [{"character": c["name"], **x} for c in chars for x in c["rows"] if hit(x)]
        return out
    if character:
        key = re.sub(r"[^a-z0-9]", "", character.lower())
        c = next((c for c in chars if key in (re.sub(r"[^a-z0-9]", "", (c["name"] or "").lower()), re.sub(r"[^a-z0-9]", "", c["id"].lower()))), None)
        if not c: return {"error": f"no list for {character}", "characters": [c["name"] for c in chars]}
        return {**out, "character": c["name"], "rows": c["rows"][:lim]}
    return {**out, "on_site": d["na_on_site"] if na else d["on_site"], "total": len(overall), "rows": overall[:lim],
            "characters": [c["name"] for c in chars]}


@mcp.tool(annotations=RO)
def glossary(topic: str = "terms") -> dict:
    """SHOTOKAN's vocabulary, so answers use the site's words. topic: 'terms' (sets, Drive Rush classes, throws vs techs, lethal
    chances, whiff and block punishes, decision presses...), 'spectra' (the fourteen 1-5 scores), 'archetypes' (player archetypes and set
    styles), 'situations' (where damage was taken, decision-press situations and outcomes), or 'all'."""
    if topic == "all": return {"topics": list(GLOSSARY), "text": "\n\n".join(GLOSSARY.values())}
    if topic not in GLOSSARY: return {"error": f"topic must be one of {list(GLOSSARY)} or 'all'"}
    return {"topic": topic, "text": GLOSSARY[topic]}


@mcp.tool(annotations=RO)
def search_observations(text: str, topic: str | None = None) -> dict:
    """Search the written findings (obs-NNNN) by keyword in the title or body, newest first, with a snippet around the match.
    topic: Winning, Struggling, Model change or Other."""
    log.info("mcp tool=search_observations user=%s text=%s", current_label(), text)
    return ST.search_observations(text, topic)


@mcp.tool(annotations=RO)
def similar_players(player_id: int, character: str | None = None, same_character: bool = False, top: int = 10) -> dict:
    """Players whose style is closest to this player's: each player + character with 5+ sets is described by their behaviour
    against their character's own average (button economy, counter hits, throws and techs, anti-airs, parries, Drive Rush classes,
    after-block and wake-up choices, Drive spending, corner time), and the nearest ones are listed with the traits they share.
    Good for 'who should I watch?' and for sparring partners. same_character keeps only players on the same character."""
    log.info("mcp tool=similar_players user=%s player=%s character=%s", current_label(), player_id, character)
    if not _player(player_id): return {"error": "player not found", "status": 404}
    return ST.similar_players(player_id, character, min(max(top, 1), 30), 5, same_character)


@mcp.tool(annotations=RO)
def habit_search(text: str, kind: str | None = None, area: str | None = None) -> dict:
    """Which players have a habit: searches the reviewed habits (generated and hand-written) for the text, e.g. 'wake-up', 'jump',
    'throw', 'Drive Rush'. kind: Strength, Leak or Pattern; area narrows to a habit area. Players with the most sets showing it first."""
    log.info("mcp tool=habit_search user=%s text=%s kind=%s", current_label(), text, kind)
    return ST.habit_search(text, kind, area)


@mcp.tool(annotations=RO)
def spectra_trend(player_id: int, character: str | None = None, bucket: str = "month", sets_per_bucket: int = 10) -> dict:
    """A player's spectra and key stats over time, by calendar month (bucket 'month') or every N sets (bucket 'sets'): record, MR,
    mean spectra, decision presses, damage per press, counter hits, anti-air, whiff-punish, block-punish and lethal rates, burnouts.
    For longer-term progress than compare_to_baseline."""
    log.info("mcp tool=spectra_trend user=%s player=%s", current_label(), player_id)
    if not _player(player_id): return {"error": "player not found", "status": 404}
    return ST.spectra_trend(player_id, character, "sets" if bucket == "sets" else "month", max(3, sets_per_bucket))


@mcp.tool(annotations=RO)
def predict_set(player_a_id: int, player_b_id: int) -> dict:
    """The inputs SHOTOKAN's blind pre-set predictions use: both players' latest MR, the MR odds (game, FT2, FT3, MR at stake),
    head-to-head history, recent form and player archetypes, with how far to trust the odds. The assistant writes the call."""
    log.info("mcp tool=predict_set user=%s a=%s b=%s", current_label(), player_a_id, player_b_id)
    return ST.predict_set(player_a_id, player_b_id)


@mcp.tool(annotations=RO)
def round_timeline(set_key: str, game: int = 1, round: int = 1) -> dict:
    """One round in order (round timer counting down): every hit or combo with attacker, starter, hits, damage, hit kind, anti-air,
    what the victim was doing, Drive and super spent, knockdown advantage; plus burnouts, perfect parries, throw techs and Drive
    Reversals. For telling the story of a round."""
    log.info("mcp tool=round_timeline user=%s set=%s g=%s r=%s", current_label(), set_key, game, round)
    return ST.round_timeline(set_key, game, round)


@mcp.tool(annotations=RO)
def character_matchup(character_a: str, character_b: str, ranked_only: bool = False, band: str | None = None) -> dict:
    """One character against another across all reviewed sets: record in sets and games, both sides' key stats, each side's top
    damage starters, where each takes damage, and who played it most. Few sets or one dominant player = a read on those players."""
    log.info("mcp tool=character_matchup user=%s %s vs %s", current_label(), character_a, character_b)
    return ST.character_matchup(character_a, character_b, "ranked" if ranked_only else None, band)


@mcp.tool(annotations=RO)
def get_frame_data(character: str, move: str | None = None) -> dict:
    """A character's frame data as SHOTOKAN measured it from replay captures. `measured`: the move property reference per move
    (keyed by the game's move id, newest patch): startup, active, total and recovery (on contact; `notation` gives X(Y) with
    the whiff value in brackets, e.g. 23(26)), block / hit advantage as the normal value (a clean hit on the first active
    frame: not meaty, counter hit, punish counter, Drive Rush or vs burnout), damage, Drive and super gauge, hitstop,
    knockdown advantage, reach (training-room squares), the cancels players used; each with its sample count n and agreement,
    marked few (few samples: don't quote it as the move's value), varies ('height': an air normal's range; 'spacing': a
    special's typical value and best case), carried_from (an older patch's value: the newest patch has under 3 agreeing
    samples) or changed_in (the patch notes changed it, not re-measured). Counter hit, punish counter and Drive Rush come from
    the normal value by `formula` (counter hit +2 / punish counter +4 on hit, Drive Rush +4 on block and hit, added up), and
    damage is the normal damage, counter hit and punish counter damage by `damage_formula` (1.2 times; on most multi-hit
    moves the first hit only): work them out, don't look for them. Mention the marks when you quote a value. `moves`: the older table (startup from combos,
    reach, cancel counts, poke classes). Invincibility and anything missing are "not measured yet": say so rather than
    filling it in. move: an input ('2MK'), a move name ('Spiral Arrow (H)', or 'Spiral Arrow' for every version); omit for
    the whole table."""
    log.info("mcp tool=get_frame_data user=%s %s %s", current_label(), character, move)
    return ST.frame_data(character, move)


@mcp.tool(annotations=RO)
def get_combo_library(character: str, starter: str | None = None, position: str | None = None, max_drive: float | None = None,
                      max_super: float | None = None, killed_only: bool = False) -> dict:
    """The combo route library the lethal check uses for a character: routes landed 2+ times, with the Drive / super they need,
    where (midscreen / corner), best and median damage by starter type (clean / counter / punish counter), kills, max distance (training-room squares)
    and the oki after. Filters: starter, position, max_drive, max_super (what the player has), killed_only."""
    log.info("mcp tool=get_combo_library user=%s %s %s", current_label(), character, starter)
    return ST.combo_library(character, starter, position, max_drive, max_super, killed_only)


@mcp.tool(annotations=RO)
def capture_queue(status: str = "wanted", player: str | None = None, list_name: str | None = None, page: int = 1) -> dict:
    """The recording queue: replays queued to be recorded and reviewed, by list (one list = one pulled battle log). Per list: the
    player whose log it is (player_id when they have sets here), priority (lower = sooner), total and counts by status (wanted,
    recorded, failed, expired = the game no longer has it, dropped), the oldest Buckler upload time still wanted, when it was added
    and last updated. status filters which lists show and which IDs come back: 'wanted' (default), 'recorded', 'failed', 'expired',
    'dropped', 'open' (wanted + failed) or 'all'. player: a name (part of it) or CFN ID. list_name (part of a list name, from a
    first call) adds that one list's replay IDs in record order, 100 a page, with set_key once a replay is reviewed. A snapshot as
    of the last publish (see snapshot.built_at), not live: the queue may have moved on since."""
    log.info("mcp tool=capture_queue user=%s status=%s player=%s list=%s page=%s", current_label(), status, player, list_name, page)
    r = CQ.queue(status, player, list_name, page)
    return r if "error" in r else wrap(r)


# ---- Prompts: report templates an invited user's assistant can follow ---------------------------------------------------------
STYLE = ("Write it the SHOTOKAN way: name the players (never he / she / they, and never the character standing in for the player); "
         "timestamps as G1 R2 @77; say won or lost and give rounds separately; mark anything the data can't prove as likely or unclear; "
         "give sample sizes and call small ones hints; end with a short practice plan (training-mode drills, minutes).")


@mcp.prompt()
def progress_report(player: str, character: str = "", compare_to: str = "") -> str:
    """A progress report for one player (optionally on one character, optionally against another player or 'notables')."""
    return (f"Write a progress report for {player}" + (f" on {character}" if character else "") + (f", compared with {compare_to}" if compare_to else "") + ".\n"
            "1. search_players to find the player_id(s). 2. compare_to_baseline (baseline 'own', then 'character' or 'notables') for what changed. "
            "3. player_stats and wins_vs_losses for what decides their sets. 4. damage_breakdown, anti_airs, whiff_punishes, block_punishes and lethals "
            "for the leaks, with set keys and timestamps. 5. decision_presses and drive_economy for the button and Drive economy. "
            "6. combo_routes against get_character for better routes." + (f" 7. compare_players with {compare_to}." if compare_to else "") +
            "\nSections: This stretch (sets and record), What changed, Neutral, Offense and oki, Defense, Drive and fireballs, Combos and lethals, "
            "Anti-airs, Whiff punishes, Economy of buttons, What's working, Practice plan. " + STYLE)


@mcp.prompt()
def button_economy(player_a: str, player_b: str, character: str = "") -> str:
    """Compare two players' economy of buttons: how much they press, where, and what it earns."""
    return (f"Compare the economy of buttons of {player_a} and {player_b}" + (f" on {character}" if character else "") + ".\n"
            "Use search_players, then compare_players (decision presses per round, damage per press, press share, after-block and wake-up "
            "choices) and decision_presses for each (presses by situation, outcomes, net damage per press, top moves). Classify each on the "
            "Economy of Buttons: busy or patient, and if patient, observant (adjusts) or passive (gets run over). Say which presses earn and "
            "which cost, and what each player should press less or more. " + STYLE)


@mcp.prompt()
def recent_form(player: str, character: str = "", recent_sets: int = 10) -> str:
    """How a player's last sets compare with their own history and with their character's average."""
    return (f"How is {player} playing lately" + (f" on {character}" if character else "") + f"? Use compare_to_baseline with recent_sets={recent_sets}, "
            "first baseline 'own', then 'character' and 'mr_band'. Lead with the flagged changes, then the biggest steady differences from the "
            "character average. Check the recent opponents' MR (opponents getting stronger lowers the numbers). " + STYLE)


@mcp.prompt()
def scouting_report(opponent: str, my_character: str = "") -> str:
    """A scouting report on an opponent: habits, where they get hit, how to beat them."""
    return (f"Write a scouting report on {opponent}" + (f" for someone playing {my_character}" if my_character else "") + ".\n"
            "Use search_players, get_player (player archetype, set style, habits), player_stats, wins_vs_losses (what beats them), "
            "damage_breakdown (where they get hit), anti_airs, decision_presses (where they press), and get_player_sets / get_set for examples. "
            "Give their game plan, their top habits with evidence, what has beaten them, and a numbered game plan against them. " + STYLE)
