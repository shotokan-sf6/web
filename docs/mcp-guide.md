# Using SHOTOKAN from your AI assistant (MCP guide)

SHOTOKAN reviews Street Fighter 6 sets from frame-by-frame replay captures. Its MCP server lets your AI assistant (Claude Code, Claude Desktop, Cursor and others) read that data directly. You ask in plain language ("how does ll Moke ll play Mai?", "what's been beating me lately?", "compare my button economy with Broski's") and your assistant looks up the numbers.

Access is **by invitation**. You get a personal token from shog. The technical details are in [mcp.md](mcp.md).

## 1. Connect

You need the URL `https://shotokan.hogberg.dev/mcp` and your token, which starts with `shk_`.

| Client | How |
|---|---|
| Claude Code | `claude mcp add --transport http shotokan https://shotokan.hogberg.dev/mcp --header "Authorization: Bearer shk_..."` |
| Cursor, VS Code, other clients with remote-server config | Add `{"mcpServers": {"shotokan": {"url": "https://shotokan.hogberg.dev/mcp", "headers": {"Authorization": "Bearer shk_..."}}}}` |
| Claude Desktop (config file) | Bridge with `mcp-remote`: `{"mcpServers": {"shotokan": {"command": "npx", "args": ["mcp-remote", "https://shotokan.hogberg.dev/mcp", "--header", "Authorization: Bearer shk_..."]}}}` (needs Node.js) |
| claude.ai connectors | Not yet: they need OAuth, which is planned |

Check it works by asking "What's in SHOTOKAN right now?". Your assistant should call `site_info` and report the snapshot date and the counts.

**Keep your token private.** Anyone holding it can read the data. If you think it leaked, tell shog: revoking it takes seconds, and you get a new one.

## 2. What's in it

- **Reviewed sets only.** A set appears once its replays are recorded and reviewed. If your latest games aren't there yet, they haven't been reviewed.
- **Players:** records, characters, rank, flags (notable players, countries, communities such as E.X. Dojo, FightRise, Newbie Fight Club and AZFGC), and **player archetypes**. An archetype describes a player on one character from 5+ sets: Rushdown, Footsies Enjoyer, Space controller, Counter-puncher, Observer, Wall, Maniac, Zoner, Grappler or Balanced.
- **Sets:**
  - games and rounds, and each player's **set style** (Aggressive, Balanced, Defensive or Fundamentalist);
  - 1-5 **spectra** (e.g. Grounded ↔ Airborne; 14 on profiles, 3 more per set);
  - the hand-written review where there is one;
  - the blind pre-set prediction and its grade.
- **Measurements from the captures:**
  - damage by starter and situation;
  - counter hits and punish counters;
  - throws and throw techs;
  - anti-airs and what got through;
  - whiff punishes and block punishes, taken and missed;
  - lethal chances, converted and missed, with the route that would have killed;
  - Drive and super spending, and the three kinds of Drive Rush;
  - fireball Drive Rush value;
  - combo routes;
  - every decision press, with its situation and outcome;
  - corner time.
- **Analysis:** what winners do that losers don't, stats by MR band, character vs character win rates, archetypes, combo sheets per character, and dated written findings (observations).
- **Reports:** the written progress reports, as text.
- **Recording queue:** which replays are queued to be recorded and reviewed next, per player's list, with what's still wanted (`capture_queue`). It's as of the last publish, not live.

The data updates whenever shog publishes (usually after each review batch). Ask "when was SHOTOKAN last updated?" to check.

## 3. What to ask

You don't need to know the tool names; ask the way you would ask a coach. Some examples, with the tools your assistant will likely use:

**About yourself**
- "How have my last 10 sets gone compared with my own history?" → `compare_to_baseline` (baseline `own`)
- "Compared with other Cammy players, what do I do differently?" → `compare_to_baseline` (baseline `character`), `move_usage`
- "What decides my sets? What do I do in wins that I don't in losses?" → `wins_vs_losses`
- "Where do I get hit most?" → `damage_breakdown`
- "Which lethals did I miss last week, and what would have killed?" → `lethals`
- "Am I anti-airing? What jump-ins get through?" → `anti_airs`
- "Which whiffs and unsafe moves do I fail to punish?" → `whiff_punishes`, `block_punishes`

**Button economy**
- "Compare my economy of buttons with Broski's." → the `button_economy` prompt, or `compare_players` + `decision_presses`
- "Where do I press, and which presses lose me damage?" → `decision_presses`
- "Is my Drive going into combos or into blocked strings?" → `drive_economy`

**Other players and matchups**
- "Scout Lord JAK's Juri for me, I play Kimberly." → the `scouting_report` prompt
- "How do notable players differ from their opponents?" → `notables_comparison`
- "Show me every set between 2BASSA and PhenomTheMoose." → `head_to_head`
- "Which Mai players are Zoners?" → `list_players` (archetype and character filters)
- "What does winning look like at 1800-1999 MR?" → `mr_bands`, `winning_traits`

**Combos and frame data**
- "Which combo routes do I use off a 5HK counter hit, and what's better?" → `combo_routes` (starter filter), `get_combo_library` and `get_character`
- "What kills from 5HK with 3 Drive bars and no super?" → `get_combo_library` (`starter`, `max_drive`, `max_super`, `killed_only`)
- "How far does Cammy's 2MK reach, and how fast does Spiral Arrow start?" → `get_frame_data` (an input or a move name; measured values only: `measured` has startup, total, block / hit advantage, damage and more with sample counts; quote the few / carried / changed marks with a value; active and recovery frames are "not measured yet")
- "Do my blocked Spiral Arrows get punished?" → `block_punishes` (the unsafe moves the player threw out, and how often they were punished)

**Trends, style and predictions**
- "How have I changed month by month?" → `spectra_trend`
- "Who plays like me? Who should I watch?" → `similar_players`
- "Who mashes on wake-up?" → `habit_search`
- "If I play RiddlesMK, what are the odds?" → `predict_set`
- "Walk me through G2 R3 of this set." → `round_timeline`
- "How does A.K.I. do against Arjun?" → `character_matchup`
- "What have you written about counter hits?" → `search_observations`
- "Who are the top 10 Cammys on Buckler right now, and which have sets here?" or "Is Hand Me Downs ranked?" → `buckler_rankings`
- "What does 'Challenging okizeme' mean?" → `glossary` (your assistant may also read the glossary as resources)

**Narrowing a question.** Most report tools take a window: a character, dates, ranked or other sets, an opponent character, or the last N sets. For example: "only ranked, since 1 December, against Ken".

### Prompts (ready-made reports)

Clients that show MCP prompts (often as slash commands) offer four templates. Each one tells the assistant which tools to use and how to write it up:
- **progress_report** (player, character, compare to): a full progress report, as in the site's Reports.
- **button_economy** (player A, player B): who presses more, where, and what it earns.
- **recent_form** (player, character, recent sets): recent sets against their own history, their character and their MR band.
- **scouting_report** (opponent, your character): habits, what beats them, and a game plan.

## 4. Using it with your own data

If you run SHOTOKAN yourself (the Claude plugin with your own `sf6.db`), your assistant can compare **your local numbers** with the **baselines on the site**: notable players, everyone on your character, or your MR band. Your data never leaves your machine; the comparison happens in your assistant.

It works because you run the **same MCP server locally**, over stdio, on a snapshot of your own database. The tools are identical, so `player_stats` on your machine and `group_stats` on the site measure the same things the same way.

**1. Get the image** (once, and again after updates). Build it from the web repo:
```powershell
git clone https://github.com/shotokan-sf6/web
cd web
docker build -f docker/Dockerfile -t ghcr.io/shotokan-sf6/web .
```

**2. Build a snapshot of your data** into a Docker volume. Rerun this after you review new sets. The path is the folder that holds your `sf6.db`:
```powershell
docker run --rm -v "C:\path\to\your\history:/src:ro" -v shotokan-local:/data ghcr.io/shotokan-sf6/web publish --source /src/sf6.db --out /data
```

**3. Add the local server to your client** next to the remote one. It needs no token: a stdio server can only be reached by the client that started it.
- Claude Code:
  ```
  claude mcp add shotokan-local -- docker run -i --rm -v shotokan-local:/data:ro ghcr.io/shotokan-sf6/web mcp-stdio
  ```
- Clients with a config file:
  ```json
  {"mcpServers": {
    "shotokan": {"url": "https://shotokan.hogberg.dev/mcp", "headers": {"Authorization": "Bearer shk_..."}},
    "shotokan-local": {"command": "docker", "args": ["run", "-i", "--rm", "-v", "shotokan-local:/data:ro", "ghcr.io/shotokan-sf6/web", "mcp-stdio"]}
  }}
  ```

**4. Ask for the comparison, naming the two sources:**
- "Using **shotokan-local**, get my player_stats on Cammy for the last 15 sets. Then get **group_stats** for notables on Cammy from **shotokan**, and tell me where I differ."
- "Compare my local button economy with notable Mai players on the site."
- "Is my anti-air rate this month unusual for my MR band?" (local `player_stats` with a date range, remote `group_stats` with `group="mr_band"` and the band from `site_info`)

`group_stats` returns each metric's pooled value and its spread across sets (sd, p25, median, p75). A difference is **unusual** when it's bigger than 2 × the per-set sd divided by the square root of the number of sets in your window. That's the same test `compare_to_baseline` uses, and the tool's answer spells it out, so your assistant can apply it.

**Things to watch**
- **Keep the tools and the image up to date.** Both sides must measure the same way, so update the plugin and rebuild the image when SHOTOKAN updates. A metric that's missing on one side means the versions differ.
- **If you're in the site's data too,** your remote numbers overlap with your local ones. Use the local server for "me" and the site only for the baseline group.
- **Tell your assistant which server to use.** Both servers have the same tool names, so name the server in your request (`shotokan-local` for you, `shotokan` for the baselines).

## 5. Reading the answers

- **Sample sizes matter.** Every answer says how many sets and rounds it's based on. Five sets against one opponent says more about that opponent than about you; treat small samples as hints.
- **`compare_to_baseline` flags** a change only when it's bigger than a window that size would usually show. Unflagged differences can still be real, just not proven yet.
- **Rates are per round** unless the name ends in `_pct`.
- **Opponent strength shifts numbers.** A climb in MR can lower your rates because your opponents got better. Compare with your MR band to check.
- **Some things are measured and some are reads.** Whiff-punish reach is approximate, and a press "on reversal timing" is a measured frame count, not proof of intent. Good answers say "likely" where the data can't prove a point.
- **Spectra:** Space and Drive spending describe a set, not a player (internal since 2026-12-17). Don't read their averages as traits. Composure, Adaptability and Variety were dropped 2026-12-17; older answers may still name them, and older style labels (Bully, Observer-sniper, Quiet, Throw-looper, Shimmy player, Plus-frame presser, Stagger player) were renamed.

## 6. Etiquette

- The data is about **real players**: names, habits and leaks. It's shared with you to improve your own play and to prepare for opponents. Don't post raw stats or reviews about other players publicly, and keep anything you share respectful.
- Don't share your token or the data with people who weren't invited; ask shog to invite them instead.
- Everything is **read-only**: nothing you ask changes the data. Requests are logged with your name so problems can be traced.
