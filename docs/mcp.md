# MCP server (`/mcp`)

Added 2026-12-03. Invited people can connect their AI client (Claude Code, Claude Desktop, Cursor and others) to SHOTOKAN's data. Their assistant can then answer questions like "how does ll Moke ll play Mai?" or "what beat me in my last set?" straight from the reviewed sets.

- **Read-only.** Every tool calls the same route function as the website's API (`api/app/mcp_server.py`), so an MCP answer always matches the site. It reads the same published snapshot (`/data/current.db`, mounted read-only); a new publish updates it with no restart.
- **Invite only, not anonymized.** Access is by per-person bearer token. The data is about real players (names, CFN IDs, habits, leaks, written reviews), so tokens go only to people shog invites, and they're asked not to republish it. If access widens, turn on the publish config's `anonymize` for a separate snapshot first.
- **Transport:** Streamable HTTP, stateless, JSON responses (`POST /mcp`), MCP Python SDK 2.x (`MCPServer`). It's stateless, so either uvicorn worker can answer any request.
- **Off by default.** It's mounted only when `SHOTOKAN_MCP_TOKENS` points to a token file.

## Tools

All are read-only (`readOnlyHint`). Use `search_players` first to get a `player_id`.

| Tool | What it returns |
|---|---|
| `search_players(query, limit)` | Players by name, past name or CFN ID |
| `list_players(flag, character, archetype, limit)` | Players, most sets first; filter by flag (`notable`, `us`, `jp`, `exdojo`, `fightrise`, `nfc`, `azfgc`…), character or player archetype |
| `get_player(player_id)` | Profile: record, characters, rank, player archetypes, usual set style, spectra, per-game averages, damage taken, strengths and leaks, flags |
| `get_player_set_styles(player_id)` | Set styles with wins and losses, spectra in won vs lost sets, deviations, timeline |
| `get_player_sets(player_id, opponent_id, character, result, context, date_from, date_to, page)` | A player's sets, 25 a page, with totals |
| `get_player_mr(player_id, character, date_from, date_to)` | MR over time |
| `get_player_winrates(player_id, ranked_only)` | Win rates by opponent MR band and character, head to head per opponent |
| `get_set(set_key)` | One set in full, with the review, prediction and stats |
| `find_set_by_replay(replay_id)` | The set a replay ID belongs to |
| `list_sets(query, result, context, page)` | Every set, or one player's |
| `head_to_head(player_a_id, player_b_id)` | Two players' sets against each other |
| `character_matchups(band, ranked_only)` | Character vs character win rates |
| `list_characters()`, `get_character(slug)` | Combo sheets (the list also gives each character's reviewed sets) |
| `archetypes(band, ranked_only)` | Player archetypes (who is which) and set styles |
| `winning_traits(view)` | What winners do, winner vs loser stat by stat |
| `mr_bands(ranked_only)` | Stats by MR band |
| `observations(topic)` | Written findings (obs-NNNN) |
| `list_reports(player_id)`, `get_report(report_id)` | Reports (as plain text) |
| `site_info()` | Snapshot date, counts, MR bands, recent sets |

### Report tools (2026-12-03)
The numbers behind the coaching reports, for any player and window (`api/app/queries/stats.py`). Most take the same **window filters**: `character`, `date_from` / `date_to`, `context` (`ranked` / `other`), `opponent_character`, `last_n_sets`. Rates are per round unless the name ends in `_pct`. Every result carries its sample size. Since 2026-12-13 the pooled numbers come from the snapshot's `metric_defs` (the tools' metrics registry): every count per round, every rate and ratio pooled, under the registry key and its aliases, with `<counter>_n` sample sizes; a snapshot without `metric_defs` gives plain per-round counters.

| Tool | What it returns | Source tables |
|---|---|---|
| `player_stats` | Pooled per-round stats and the opponents' over the same sets (every metric from the registry, `metric_defs`: a count's `per` honoured, so the per-game lens damage is per game; ratios to 2 decimals; internal metrics left out by `metric_defs.internal`, T-181; `damage_dealt_per_game` / `damage_taken_per_game` became the registry's per-round `damage_dealt` / `damage_taken`; `press_share_pct`, `drive_bars_spent`, `od_bars`, `super_bars_spent`, `drive_lost_blocking` are registry aliases over stored counters): button economy (decision presses, damage per press, press share), counter hits, throws and techs, anti-air rate, perfect parries, Drive Rush classes, burnouts, after-block and wake-up choices, block-punish / whiff-punish / lethal rates (the ranged block punish metrics `mid_punish_pct`, `mid_punish_mv_pct` and their windows are left out of the pooled outputs since T-158), light confirms (`ch_light_confirm_pct`, `pc_light_confirm_pct`, `clean_light_confirm_pct`: ground lights turned into a combo when the route library had one, by how they landed, captures with counter flags only; `ch_route_pct`: counter-hit-only routes taken; 2026-12-16, also in `compare_to_baseline` / `compare_players`), oki and pressure strings (frame-trap / gapped share, net damage per string), pokes, lights and cancellable normals in neutral (hit / got hit / whiff share, net damage each) and pressing into plus vs after minus (2026-12-13), structure and conditioning (`sc_*`: first third vs last third of the set, conditioned vs unconditioned second-half oki; 2026-12-13), reversal economy (`reversal_economy`, covered %, Drive / super reversals that hit, payoff per baited reversal, round-costing reversals, bait discipline; 2026-12-15, see analysis-methods.md), burnout exposure (damage taken per second burnt out vs not, cornered / midscreen, stuns), corner time, Drive and super spent, damage taken by situation | `set_stats`, `resources`, `games` |
| `compare_players(a, b)` | The same for two players side by side, with A minus B | same |
| `compare_to_baseline` | Recent sets (newest N, or a date range) against the player's own earlier sets, everyone else on the character, the MR band, or notable players on the character; flags changes bigger than a window that size usually shows (\|diff\| > 2 × per-set sd / √n) | same |
| `wins_vs_losses` | Numbers in won vs lost sets, the opponents' differences, and damage taken by situation in each | same |
| `damage_breakdown` | Damage dealt by starter / hit kind / situation; taken by situation and by the opponents' starters; counter hits left as single hits | `hits` |
| `lethals` | Lethal chances converted and missed, with the route taken and the route that would have killed; `super_unspent` marks a miss whose killing route spent a super the route taken didn't (2026-12-13) | `lethal_chances` |
| `drive_economy` | Drive and super spending, Drive lost blocking and to hits, Drive Rush classes, burnouts, and fireball Drive Rush value | `resources`, `set_stats`, `fireball_rushes` |
| `move_usage` | Moves per round against the character's average | `usage` |
| `special_strengths` | Strength mix (L / M / H / OD) of each special by situation (anti-air, wake-up, after blocking, neutral, pressure / oki, air, in combos), with the character-wide mix (2026-12-09) | `press_summary`, `combo_route_summary` |
| `round_openers` | First button of each round (first 4 s): the player's and opponents' against them, with outcomes and how predictable the opener is (2026-12-09) | `round_openers` |
| `anti_airs` | Free jump-ins: anti-air rate (ground, air-to-air and trades, as on the site), rate by starting distance, what was pressed on the misses, anti-aired with what, what got through, the player's own jump-ins; `by_direction` adds a forward / neutral split; `by_context` (2026-12-15) splits both sides by what came right before the jump (out of pressure, own pressure with the gap in frames, knockdown, throw / throw tech, neutral); arc specials (E. Honda Sumo Smash, M. Bison Devil Reverse, C. Viper Burn Kick ..., 2026-12-16) are left out of the numbers and listed in `arc_specials`; `answers` (T-321, 2026-12-31): what the player did about the jumps they were free for (stopped, stopped by a button already out, parried, anti-air special lost, misinput, throw input (throw or tech), other button, late (null where it can't be read, `late_pct` of the jumps where it can), not ready) and the not-ready share by situation, and its `after_their_own_button` (T-326, 2027-01-01): the jumps during the player's own ground normal or throw by the frames left (no time = 0 or fewer, which would take inhuman reaction time and is not a missed anti-air; 1-6, 7-14, 15 or more) and how long the player's DPs take to input; `at_their_own_fireball` (T-329, 2027-01-01): the jumps at the player's own fireball by the frames left after the throw (no time, 1-7, 8 or more), one fireball in neutral and a fireball trap apart (shares from 10 jumps, a trap 20), and `stopped_by_the_fireball_itself`, jumpers the fireball hit, which are on neither side of `anti_air_pct`; `missed_not_ready_pct` (`missed_pressed_nothing_pct` until T-321) = the share of the misses they were not ready for | `jump_ins` |
| `defense_choices` | Free wake-ups and after-block moments: hold, Drive Parry, invincible reversal, buttons by timing (first frames / delayed / late), throw tech, jumps, backdash, air option (wake-up jump into Juri Shiku-sen, Chun-Li air Hundred Lightning Kicks, Cammy Cannon Strike or C. Viper air Burn Kick; 2026-12-16); reversal results by move with net damage per use; button-timing results; `wakeup_ev` (2026-12-16): each wake-up option (block, throw tech, invincible reversal by frame data, armor / counter, not-invincible special or super, Drive Reversal, Drive Parry, Drive Impact, backdash, jumps, instant / delayed air option, wake-up normal) by the opponent's oki choice (meaty, throw, covered and its parts), net damage per wake-up over 3 s after the option's Drive / super cost. A player or a group (`notables`, `character`, `all`) | `timings`, `defense_presses`, `hits`, `set_stats` `wev_*` |
| `whiff_punishes` | Whiff-punish chances punished or missed, what was done instead; own punishable whiffs | `whiff_windows` |
| `block_punishes` | Block punishes: blocked -5 or worse at close range, punished or what happened instead (ranged windows stay internal since 2026-12-20, T-158: not returned, never added to block punishes); unsafe moves thrown out. Every move is named with its character ("Ryu 3HP", "Cammy 2HP"; 2026-12-16). `punish_starters` (2026-12-16): for the windows punished, the starter used vs the best available (the highest-value combo-library route that starts within the window, reaches, at the Drive / super the player spent): `optimal_pct`, `damage_gap_per_punish`, the same by window (-4 to -6, -7 to -10, -11 or worse), the starters used per band, the unknowns and why, and the biggest misses (G R @timer, set key, blocked move with its advantage, starter used, best starter and route, damage gap). Since schema 1.14 (2026-12-22, T-179) the advantage is the measured one only: a window the capture didn't give it for still counts in `judged` but shows no advantage and has no band, and `check_note` in `missed_block_punishes` is the analyzer's word without the wiki's number (`ok`, `later hit blocked`, `wiki disagrees`, `unverified`, `recovery not seen`). Snapshots from before 2026-12-16 have no `punish_starters`. Windows (2026-12-18, T-106), under `block_punishes` (was `close`, with a `mid` beside it, before T-158; the miss list is `missed_block_punishes`, was `missed_close`): `windows` / `punished_pct` stand-still (a starter fast enough reaches from where the player stood: the registry's `close_punish_pct`), `windows_with_movement` / `punished_pct_with_movement` (it still reaches after walking, forward dashing or, with a Drive bar, Drive Rushing in first, movement and startup inside the window: `close_punish_mv_pct`), `windows_all` (every blocked move at -5 or worse) and `windows_rule`; a snapshot without the reach columns counts every row | `punish_windows` |
| `combo_routes` | Routes used, by starter and most used, with kills, damage, resources before, carry, side switches | `combo_route_summary` |
| `decision_presses` | Presses per round by situation, outcomes, net damage per press, top moves | `press_summary` |
| `group_stats(group, character, band)` | A baseline group's pooled metrics and per-set spread (sd, p25, median, p75) with no player needed: everyone on a character, notables (optionally on a character), an MR band, or all. For comparing numbers from elsewhere, such as a user's local data | `set_stats`, `resources` |
| `notables_comparison` | Each notable player vs their non-notable opponents, and how many notables are higher on each measure | `player_flags`, `set_stats` |

### More tools (2026-12-03, second batch)
| Tool | What it returns | Source |
|---|---|---|
| `glossary(topic)` | SHOTOKAN's vocabulary: `terms`, `spectra`, `archetypes`, `situations` (damage lenses, decision-press situations and outcomes), or `all`. Also served as MCP resources `shotokan://glossary/<topic>` | `api/app/mcp_glossary.py` |
| `buckler_rankings(region, character, player, limit)` | Buckler's Master ranking (2026-12-10): top 500 worldwide or top 100 North America (`region='na'`), a character's top 20 (`character`), or where a player appears (`player`, name or CFN ID), with `player_id` / flags for players on the site and `pulled_at`. Same data as the Rankings page; 404 until the pull has run | `rankings.json` (not the snapshot) |
| `search_observations(text, topic)` | Keyword search over the written findings, newest first, with a snippet | `observations` |
| `similar_players(player_id, character, same_character)` | Nearest players by style: each player + character with 5+ sets, behaviour against the character's average (z-scores over 20 style measures), with the traits they share | `set_stats`, `resources` |
| `habit_search(text, kind, area)` | Which players show a habit (generated and hand-written habits), most sets first | `habits` |
| `spectra_trend(player_id, character, bucket)` | Spectra and key stats per month or per N sets: record, MR, mean spectra, button economy, counter hits, anti-air, whiff-punish, block-punish and lethal rates, burnouts | `spectra`, `set_stats` |
| `predict_set(a, b)` | The blind prediction's inputs: latest MR, MR odds (game, FT2, FT3, MR at stake), head to head, recent form, player archetypes, and how far to trust the odds | `player_profile`, `player_set`, `player_archetype` |
| `round_timeline(set_key, game, round)` | One round in order: every hit or combo (starter, hits, damage, hit kind, what the victim was doing, Drive and super spent, knockdown advantage) and the events (burnouts, perfect parries, throw techs, Drive Reversals) | `hits`, `events` |
| `character_matchup(a, b, ranked_only, band)` | One character against another: record, both sides' key stats, top starters each way, where each takes damage, who played it. Games won are counted by each game's characters (2026-12-19, tools T-152), so a set with a mid-set switch adds only its games of this matchup; `sets_with_switch` counts such sets, whose set-level stats stay with their own matchup | `player_set`, `games`, `hits`, `set_stats` |
| `get_frame_data(character, move)` | SHOTOKAN's own frame data, measured from the captures (2026-12-17, T-118; `measured` since schema 1.12, T-114: the move property reference per move id with startup, active and recovery (ground normals, from the meaty spread), total and recovery as X(Y) (`notation`: on contact, the whiff in brackets), the normal block / hit advantage (a clean hit on the first active frame; `varies` height or spacing with the range or the best case; counter hit, punish counter and Drive Rush by the `formula` note since schema 1.13, T-128), damage (the normal damage; counter hit and punish counter by the `damage_formula` note, 1.2 times, T-130), gauges, hitstop, knockdown advantage, reach in squares, cancels, each with `n`, `agree` and the `few` / `carried_from` / `changed_in` marks; `block_adv` in `moves` comes from it): startup (from the first hit of the combos a move opened), reach and reach against an attacking opponent (training-room squares: 90th percentile, max, contacts), how often a button was cancelled in combos, hand-set poke classes. Anything not measured (invincibility, boxes; active and recovery where the samples miss an active frame) reads "not measured yet"; no wiki values. `move` takes an input (`2MK`) or an analyzer label (`Spiral Arrow (H)`, also through the aliases) | `frame_data`, `frame_data_alias` (the tools' `frame_data/`, own fields only) |
| `get_combo_library(character, starter, position, max_drive, max_super, killed_only)` | The lethal check's route library: routes landed 2+ times with the resources they need, damage by starter type, kills, max distance, oki | `combo_library` (the tools' `combos/<char>.json`) |

### Recording queue (2026-12-15)
| Tool | What it returns | Source |
|---|---|---|
| `capture_queue(status, player, list_name, page)` | The replays queued to be recorded and reviewed, per list (one pulled battle log): the list's player (`player_id` when they have sets here), priority (lower = sooner), total and counts by status (`wanted`, `recorded`, `failed`, `expired`: the game no longer has it, `dropped`), the oldest Buckler upload time still wanted, added / updated times, and totals. `status` filters the lists shown and the IDs returned: `wanted` (default), `recorded`, `failed`, `expired`, `dropped`, `open` (wanted + failed) or `all`. `player` is a name (or part of one) or a CFN ID. With `list_name` (part of a list name) that one list's replay IDs in record order, 100 a page (`page`, `pages`, `total`), with `set_key` / `game_no` once a replay is reviewed; a name matching several lists returns the lists and a note instead | `capture_queue` |

The queue is a **snapshot as of the last publish**, not live (the answer's `snapshot.built_at` says when): recording since then isn't shown. At publish the tools sync the queue first (`py tools/cli.py publish` runs `wanted sync`, which marks recorded the replays already captured or in sf6.db, including another PC's captures that came in through `inbox import`), and `publish.py` marks recorded any queued replay that is already a game in sf6.db, whatever the queue said (`mark_queue_recorded`), so a replay on the site never shows as wanted. What's copied, and what's left out, is in [data-model.md](data-model.md). A snapshot older than 2026-12-15 has no queue: the tool answers with a `note`. No site page shows the queue.

The slow group computations are **cached per snapshot** in each worker (`stats.cached`): `notables_comparison` (about 11.6 s, then instant), `group_stats`, the style features behind `similar_players` (about 1.3 s, then about 0.3 s) `move_usage`'s character averages and `special_strengths`' character mixes. A new publish changes the snapshot id, which starts a fresh cache.

Tables from the 2026-12-03 snapshots (schema 1.7 / 1.8) answer with a `note` on older snapshots instead of failing.

### Prompts
Report templates a client can offer as commands. Each names the tools to call and the house style (name the players, G1 R2 @77 timestamps, won or lost with rounds apart, likely / unclear for what the data can't prove, sample sizes, a practice plan):
- `progress_report(player, character, compare_to)`
- `button_economy(player_a, player_b, character)`
- `recent_form(player, character, recent_sets)`
- `scouting_report(opponent, my_character)`

## Connecting (send this to an invited person, with their token)

The URL is `https://shotokan.hogberg.dev/mcp`, and every request needs `Authorization: Bearer <token>`.

- **Claude Code:**
  ```
  claude mcp add --transport http shotokan https://shotokan.hogberg.dev/mcp --header "Authorization: Bearer shk_..."
  ```
- **Clients whose config takes headers** (Cursor, VS Code and others):
  ```json
  {"mcpServers": {"shotokan": {"url": "https://shotokan.hogberg.dev/mcp", "headers": {"Authorization": "Bearer shk_..."}}}}
  ```
- **Clients that only run local (stdio) servers**, such as Claude Desktop's config file, can bridge with `mcp-remote`:
  ```json
  {"mcpServers": {"shotokan": {"command": "npx", "args": ["mcp-remote", "https://shotokan.hogberg.dev/mcp", "--header", "Authorization: Bearer shk_..."]}}}
  ```
- **claude.ai custom connectors** expect OAuth, so they can't use a bearer token. See the OAuth TODO below.

Keep the token private: anyone holding it can read the data. If it leaks, ask shog to revoke it.

## Tokens

Tokens live in `/srv/shotokan/mcp/tokens.json` on the server. The file holds only SHA-256 hashes, plus a label, a creation date, an expiry and a revoked date. Manage them with `deploy/mcp_token.py` (standard library only), run on the server as the `shotokan` user:

```bash
sudo -u shotokan python3 /srv/shotokan/src/deploy/mcp_token.py add "Juzzy" --days 90   # prints the token ONCE
sudo -u shotokan python3 /srv/shotokan/src/deploy/mcp_token.py list
sudo -u shotokan python3 /srv/shotokan/src/deploy/mcp_token.py revoke Juzzy           # by label or id
```

- **The token format** is `shk_` followed by 43 random URL-safe characters.
- **Expiry:** 90 days by default; `--days 0` means it never expires.
- **No restart needed:** the API re-reads the file when it changes (checked every 2 seconds), so adding or revoking a token takes effect within seconds.
- **The raw token is shown only once.** If it's lost, revoke it and issue a new one.

## Logging

Every MCP request is logged to the container's output (`docker logs shotokan`, logger `shotokan.mcp`) with the token's label and the tool called, for example `mcp tool=get_player user=Juzzy args={0: 200}`. Denied requests are logged with the client address. The token itself is never logged.

## Server setup (one time)

1. Create the token folder:
   ```bash
   sudo install -d -m 755 -o shotokan -g shotokan /srv/shotokan/mcp
   ```
2. Run the container with the token file mounted read-only (stage 3 of the publish skill uses this command):
   ```bash
   sudo docker run -d --name shotokan --restart unless-stopped -p 127.0.0.1:8100:8080 \
     -v /srv/shotokan/data:/data:ro -v /srv/shotokan/mcp:/mcp-auth:ro -e SHOTOKAN_MCP_TOKENS=/mcp-auth/tokens.json \
     -e FORWARDED_ALLOW_IPS='*' shotokan-web:latest
   ```
   `FORWARDED_ALLOW_IPS='*'` lets uvicorn take the client address from nginx's `X-Forwarded-For` (inside Docker, nginx arrives from 172.17.0.1, which uvicorn doesn't trust by default), so the MCP log shows real IPs. It's safe because the port is bound to 127.0.0.1.
3. Add a `/mcp` location to nginx (applied 2026-12-03 to the live `/etc/nginx/nginx.conf`, backup `nginx.conf.bak-20261203-184407`; the site has no shared login on purpose). If a shared basic-auth login is ever turned on, keep `/mcp` outside it with `auth_basic off;` (the bearer token is its login). The block turns buffering off and allows longer reads. See `deploy/nginx.conf.example`. Then run `sudo nginx -t && sudo systemctl reload nginx`.
4. Check that the server refuses requests without a token:
   ```bash
   curl -s -o /dev/null -w '%{http_code}\n' -X POST https://shotokan.hogberg.dev/mcp
   ```
   This should print `401`. Then add a token and test with a client.

## TODO: OAuth (for claude.ai connectors and non-technical users)

Bearer tokens are fine for a handful of technical, invited users. claude.ai and Claude Desktop custom connectors expect OAuth instead: the user clicks Connect and signs in, and the client gets and refreshes its own token. The MCP spec's authorization model also expects clients to register themselves (dynamic client registration), which plain "log in with X" providers don't offer. So either use a provider that supports it, or put a small OAuth proxy in front that does the MCP side and hands the login to X.

Provider options (free tiers change; check before choosing):
- **Discord login, through an OAuth proxy.** Probably the best fit: the FGC lives on Discord, people log in with an account they already have, and access is an allowlist of Discord user IDs. Free.
- **GitHub or Google login, through an OAuth proxy.** The same pattern. FastMCP (the standalone `fastmcp` package) ships ready-made OAuth proxies for GitHub and Google. Free.
- **WorkOS AuthKit.** Hosted, marketed for MCP servers, supports dynamic client registration; a large free tier last checked. The least code to write.
- **Auth0 or Clerk.** Hosted, with free tiers capped by monthly users; check whether dynamic client registration is included.
- **Keycloak, Authentik or Zitadel (self-hosted).** Free and open source, with full control, but another service to run on the EC2. Keycloak needs about 1 GB of RAM.

How it would plug in: the MCP SDK's `MCPServer` takes `token_verifier` and `auth` (`AuthSettings`: issuer URL, resource server URL, required scopes). The server then validates OAuth access tokens instead of `mcp_auth.py`'s hashes and serves the protected-resource metadata clients use to find the login. Keep the bearer tokens working alongside it for existing users until they move over. Also decide whether OAuth users get the full data or an anonymized snapshot.

## Local mode (stdio) for your own data
`docker run -i --rm -v <volume with a snapshot>:/data:ro ghcr.io/shotokan-sf6/web mcp-stdio` runs the same server over stdio (`api/app/mcp_stdio.py`), on a snapshot built from the user's own `sf6.db`. There's no token (stdio is only reachable by the client that started it), and logs go to stderr. Paired with the site's `group_stats`, a user compares their local numbers with the site's baselines without their data leaving their machine. The steps are in [mcp-guide.md](mcp-guide.md#4-using-it-with-your-own-data).

## Discord bot (2026-12-15)
The Discord bot ([discord-bot.md](discord-bot.md)) is a client of this server with its own token (label `discord-bot`, made with `mcp_token.py add "discord-bot" --days 365`). It doesn't connect itself: it calls the Anthropic Messages API with the MCP connector, and Anthropic's servers send `POST /mcp` with `Authorization: Bearer <token>`. So `/mcp` must stay reachable from the internet (no IP allowlist in nginx or the EC2 security group on 443), and the URL must be exactly `https://shotokan.hogberg.dev/mcp`. Its tool calls show in the logs as `user=discord-bot`; revoking the token cuts the bot off at once.

## For users
Send invited users [mcp-guide.md](mcp-guide.md): connecting, what's in it, example questions by topic, the prompts, how to read the answers, and etiquette.

## Ideas: what might be good to add
Built on 2026-12-03 from the first ideas list: glossary resources, `search_observations`, `similar_players`, `habit_search`, `spectra_trend`, `predict_set`, `round_timeline`, `character_matchup`, `get_frame_data`, `get_combo_library`, and caching. Still open:
- **Per-token scopes:** some tokens see an anonymized snapshot or no written reviews (publish already has `anonymize`; it needs a second snapshot and a scope field in the token file). Skipped for now.
- **OAuth** (see above), for claude.ai connectors and non-technical users.
- **Video clip links:** a timestamp link per round or hit, if the videos are ever hosted somewhere.
- **Write tools** (with user accounts): personal notes on a set. Requesting a review by replay ID is planned as `request_review` (checklist in [project-plan.md](project-plan.md#todo-request_review-invited-users-submit-replay-ids-added-2026-12-03)); capture uploads only if needed, through the local stdio server. Needs accounts, somewhere to store writes, and shog's review in the loop; keep the default read-only.
- **Usage report:** calls per token and most-used tools, from the logs, to see what invited users actually ask for.
- **Matchup knowledge:** the hand-written matchup notes (sf6.db `matchup_notes`) and character notes as a tool, next to `character_matchup`'s numbers.
- **Combo optimisation per player:** for each starter a player lands, their usual route next to the library's best route for the same resources (what `combo_routes` and `get_combo_library` give separately today).
