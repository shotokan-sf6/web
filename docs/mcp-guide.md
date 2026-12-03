# Using SHOTOKAN from your AI assistant (MCP guide)

SHOTOKAN reviews Street Fighter 6 sets from frame-by-frame replay captures. Its MCP server lets your AI assistant (Claude Code, Claude Desktop, Cursor and others) read that data directly. You ask in plain language ("how does ll Moke ll play Mai?", "what's been beating me lately?", "compare my button economy with Broski's") and your assistant looks up the numbers.

Access is **by invitation**. You get a personal token from Sean. The technical details are in [mcp.md](mcp.md).

## 1. Connect

You need the URL `https://shotokan.hogberg.dev/mcp` and your token, which starts with `shk_`.

| Client | How |
|---|---|
| Claude Code | `claude mcp add --transport http shotokan https://shotokan.hogberg.dev/mcp --header "Authorization: Bearer shk_..."` |
| Cursor, VS Code, other clients with remote-server config | Add `{"mcpServers": {"shotokan": {"url": "https://shotokan.hogberg.dev/mcp", "headers": {"Authorization": "Bearer shk_..."}}}}` |
| Claude Desktop (config file) | Bridge with `mcp-remote`: `{"mcpServers": {"shotokan": {"command": "npx", "args": ["mcp-remote", "https://shotokan.hogberg.dev/mcp", "--header", "Authorization: Bearer shk_..."]}}}` (needs Node.js) |
| claude.ai connectors | Not yet: they need OAuth, which is planned |

Check it works by asking "What's in SHOTOKAN right now?". Your assistant should call `site_info` and report the snapshot date and the counts.

**Keep your token private.** Anyone holding it can read the data. If you think it leaked, tell Sean: revoking it takes seconds, and you get a new one.

## 2. What's in it

- **Reviewed sets only.** A set appears once its replays are recorded and reviewed. If your latest games aren't there yet, they haven't been reviewed.
- **Players:** records, characters, rank, flags (notable players, countries, communities such as E.X. Dojo, FightRise, Newbie Fight Club and AZFGC), and **player archetypes**. An archetype describes a player on one character from 5+ sets: Rushdown, Footsies Enjoyer, Space controller, Counter-puncher, Observer, Wall, Maniac, Zoner, Grappler or Balanced.
- **Sets:**
  - games and rounds, and each player's **set style** (Aggressive, Balanced, Defensive or Footsies Enjoyer);
  - ten 1-5 **spectra** (e.g. Impulsive ↔ Mindful);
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

The data updates whenever Sean publishes (usually after each review batch). Ask "when was SHOTOKAN last updated?" to check.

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

**Combos**
- "Which combo routes do I use off a 5HK counter hit, and what's better?" → `combo_routes` (starter filter) and `get_character`

**Narrowing a question.** Most report tools take a window: a character, dates, ranked or other sets, an opponent character, or the last N sets. For example: "only ranked, since 1 December, against Ken".

### Prompts (ready-made reports)

Clients that show MCP prompts (often as slash commands) offer four templates. Each one tells the assistant which tools to use and how to write it up:
- **progress_report** (player, character, compare to): a full progress report, as in the site's Reports.
- **button_economy** (player A, player B): who presses more, where, and what it earns.
- **recent_form** (player, character, recent sets): recent sets against their own history, their character and their MR band.
- **scouting_report** (opponent, your character): habits, what beats them, and a game plan.

## 4. Reading the answers

- **Sample sizes matter.** Every answer says how many sets and rounds it's based on. Five sets against one opponent says more about that opponent than about you; treat small samples as hints.
- **`compare_to_baseline` flags** a change only when it's bigger than a window that size would usually show. Unflagged differences can still be real, just not proven yet.
- **Rates are per round** unless the name ends in `_pct`.
- **Opponent strength shifts numbers.** A climb in MR can lower your rates because your opponents got better. Compare with your MR band to check.
- **Some things are measured and some are reads.** Whiff-punish reach is approximate, and a press "on reversal timing" is a measured frame count, not proof of intent. Good answers say "likely" where the data can't prove a point.
- **Spectra:** Composure and Adaptability describe a set, not a player. Don't read their averages as traits.

## 5. Etiquette

- The data is about **real players**: names, habits and leaks. It's shared with you to improve your own play and to prepare for opponents. Don't post raw stats or reviews about other players publicly, and keep anything you share respectful.
- Don't share your token or the data with people who weren't invited; ask Sean to invite them instead.
- Everything is **read-only**: nothing you ask changes the data. Requests are logged with your name so problems can be traced.
