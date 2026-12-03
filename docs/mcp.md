# MCP server (`/mcp`)

Added 2026-12-03. Invited people can connect their AI client (Claude Code, Claude Desktop, Cursor and others) to SHOTOKAN's data. Their assistant can then answer questions like "how does ll Moke ll play Mai?" or "what beat me in my last set?" straight from the reviewed sets.

- **Read-only.** Every tool calls the same route function as the website's API (`api/app/mcp_server.py`), so an MCP answer always matches the site. It reads the same published snapshot (`/data/current.db`, mounted read-only); a new publish updates it with no restart.
- **Invite only, not anonymized.** Access is by per-person bearer token. The data is about real players (names, CFN IDs, habits, leaks, written reviews), so tokens go only to people Sean invites, and they're asked not to republish it. If access widens, turn on the publish config's `anonymize` for a separate snapshot first.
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
| `list_characters()`, `get_character(slug)` | Combo sheets |
| `archetypes(band, ranked_only)` | Player archetypes (who is which) and set styles |
| `winning_traits(view)` | What winners do, winner vs loser stat by stat |
| `mr_bands(ranked_only)` | Stats by MR band |
| `observations(topic)` | Written findings (obs-NNNN) |
| `list_reports(player_id)`, `get_report(report_id)` | Reports (as plain text) |
| `site_info()` | Snapshot date, counts, MR bands, recent sets |

### Report tools (2026-12-03)
The numbers behind the coaching reports, for any player and window (`api/app/queries/stats.py`). Most take the same **window filters**: `character`, `date_from` / `date_to`, `context` (`ranked` / `other`), `opponent_character`, `last_n_sets`. Rates are per round unless the name ends in `_pct`. Every result carries its sample size.

| Tool | What it returns | Source tables |
|---|---|---|
| `player_stats` | Pooled per-round stats and the opponents' over the same sets: button economy (decision presses, damage per press, press share), counter hits, throws and techs, anti-air rate, perfect parries, Drive Rush classes, burnouts, after-block and wake-up choices, punish / whiff-punish / lethal rates, corner time, Drive and super spent, damage taken by situation | `set_stats`, `resources`, `games` |
| `compare_players(a, b)` | The same for two players side by side, with A minus B | same |
| `compare_to_baseline` | Recent sets (newest N, or a date range) against the player's own earlier sets, everyone else on the character, the MR band, or notable players on the character; flags changes bigger than a window that size usually shows (\|diff\| > 2 × per-set sd / √n) | same |
| `wins_vs_losses` | Numbers in won vs lost sets, the opponents' differences, and damage taken by situation in each | same |
| `damage_breakdown` | Damage dealt by starter / hit kind / situation; taken by situation and by the opponents' starters; counter hits left as single hits | `hits` |
| `lethals` | Lethal chances converted and missed, with the route taken and the route that would have killed | `lethal_chances` |
| `drive_economy` | Drive and super spending, Drive lost blocking and to hits, Drive Rush classes, burnouts, and fireball Drive Rush value | `resources`, `set_stats`, `fireball_rushes` |
| `move_usage` | Moves per round against the character's average | `usage` |
| `anti_airs` | Free jump-ins: anti-aired with what, what got through, and the player's own jump-ins | `jump_ins` |
| `whiff_punishes` | Whiff-punish chances punished or missed, what was done instead; own punishable whiffs | `whiff_windows` |
| `block_punishes` | Blocked -5 or worse by range, punished or what happened instead; unsafe moves thrown out | `punish_windows` |
| `combo_routes` | Routes used, by starter and most used, with kills, damage, resources before, carry, side switches | `combo_route_summary` |
| `decision_presses` | Presses per round by situation, outcomes, net damage per press, top moves | `press_summary` |
| `group_stats(group, character, band)` | A baseline group's pooled metrics and per-set spread (sd, p25, median, p75) with no player needed: everyone on a character, notables (optionally on a character), an MR band, or all. For comparing numbers from elsewhere, such as a user's local data | `set_stats`, `resources` |
| `notables_comparison` | Each notable player vs their non-notable opponents, and how many notables are higher on each measure | `player_flags`, `set_stats` |

Tables from the 2026-12-03 snapshot (schema 1.7) answer with a `note` on older snapshots instead of failing.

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

Keep the token private: anyone holding it can read the data. If it leaks, ask Sean to revoke it.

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

## For users
Send invited users [mcp-guide.md](mcp-guide.md): connecting, what's in it, example questions by topic, the prompts, how to read the answers, and etiquette.

## Ideas: what might be good to add
Not built yet; roughly in order of value for the effort.

**Small, with data the snapshot already has**
- **Resources** (MCP resources, not tools): a glossary and the definitions of the spectra, player archetypes, set styles, the damage-taken situations and the Drive Rush classes. The assistant can then read the terms without a tool call, and answers use the same words as the site.
- **`search_observations(text)`:** keyword search over the written findings instead of listing all of them.
- **`similar_players(player_id, character)`:** the nearest players by style, using the player-archetype feature vectors (behaviour against the character average). Useful for "who should I watch?" and finding sparring partners with the same style.
- **`habit_search(habit, kind)`:** which players have a given leak or strength (from `habits`), e.g. "who mashes on wake-up?".
- **`spectra_trend(player_id, axis)`:** a spectrum and key stats over time (monthly or per 10 sets), for longer-term progress than `compare_to_baseline`.
- **`predict_set(a, b)`:** MR odds plus head-to-head history and the archetypes, the same inputs as the blind pre-set prediction.

**Medium, needing new derived tables or a bigger snapshot**
- **`round_timeline(set_key, game, round)`:** the hits, burnouts, parries and key events of one round in order, with timestamps, so the assistant can tell the story of a round. The snapshot has `hits` and `events`; it needs a tool and a size check.
- **Character matchup detail** (phase 4 of the site): per character pair, the damage sources, top starters and punishes, from `hits` and `punish_windows`.
- **Frame data lookup:** the wiki's block advantage cached in the tools (`tools/frame_data/<char>.json`), shipped at publish, so punish advice can cite frame data.
- **Combo library routes per character** (`tools/combos/<char>.json`), the same library the lethal check uses: what kills from where, with what resources.
- **Per-token scopes:** some tokens see an anonymized snapshot or no written reviews (publish already has `anonymize`; it needs a second snapshot and a scope field in the token file).
- **Caching for group baselines:** measured on the 3 Dec snapshot (758 sets), `compare_to_baseline` takes about 1.6 s with any baseline, `move_usage` about 2 s, and `notables_comparison` about 11 s (it pools every notable's sets). Cache these per snapshot (keyed on the snapshot id) if they get slower as sets are added.

**Bigger, or needing a decision first**
- **OAuth** (see above), for claude.ai connectors and non-technical users.
- **Video clip links:** a timestamp link per round or hit, if the videos are ever hosted somewhere.
- **Write tools** (with user accounts): personal notes on a set, requesting a review, or submitting replay IDs to the recording queue. This needs accounts, somewhere to store writes, and Sean's review in the loop; keep the default read-only.
- **Usage report:** calls per token and most-used tools, from the logs, to see what invited users actually ask for.
