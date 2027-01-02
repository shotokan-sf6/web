# Changelog

Notable changes to SHOTOKAN Web, newest first. Every push adds its changes here.

## 2027-01-01 (Anti-airs: jumps at your own fireball)
- MCP `anti_airs`: an `at_their_own_fireball` block: the jumps at the player's own fireball by the frames between being free of the throw and the jump's arrival (no time, 1-7, 8 or more; no time would take inhuman reaction time, so those are not missed anti-airs), with one fireball in neutral and a fireball trap apart. Shares need 10 jumps, a trap 20. A snapshot from before it has no block. Needs a rebuild. (T-329)
- A jumper hit by the player's own fireball is no longer an anti-air: it is counted apart (`stopped_by_the_fireball_itself`, for own jumps `stopped_by_a_fireball`), on neither side of the anti-air rate. The anti-air rates on the site move with the next snapshot, most for the fireball characters. (T-329)

## 2027-01-01 (Anti-airs: late, throws and frames left)
- MCP `anti_airs`: `answers` counts a late anti-air special and a throw at the jump apart from "not ready" and "other button", and has `after_their_own_button`: the jumps during the player's own button by the frames left to answer them (no time, 1-6, 7-14, 15 or more; no time would take inhuman reaction time, so those are not missed anti-airs), and how long the player's DPs take to input. `late` is null and has no share where it can't be read (Modern controls, A.K.I., C. Viper, Rashid, no readable anti-air special). A snapshot from before it has no such block. Needs a rebuild. (T-326)

## 2027-01-01 (Anti-airs: misinputs and not ready)
- MCP `anti_airs`: an `answers` block: what the player did about the jumps they were free for (stopped, parried, anti-air special lost, misinput, other button, not ready) and the not-ready share by situation, with "after a whiffed normal" split out of neutral. A snapshot from before it has no block. Needs a rebuild. (T-321)
- MCP `anti_airs`: `missed_pressed_nothing_pct` is now `missed_not_ready_pct` and follows the same rule as `answers`: a miss with a parry, a jump, a dash or a button that gave no move no longer counts in it. (T-321)

## 2026-12-31 (Hit confirms on character and player pages)
- Character page, Frame data tab: a **Hit confirm** section under the normals. Per button that cancels: how many frames there are to see the hit, marked measured or calculated; under 15 frames, and every 2MK that cancels, it says "can't be confirmed reliably"; a button without a window says why. Per link (written with a comma, `5MP, 5LP`): frames to confirm, to see it and to press.
- Player page, Summary: **Hit confirms** per character: cancels and Drive Rush cancels (buttons of 15 frames or more, and 2MK on its own) as the share on hit and on block side by side; light strings and links as the difference in points with both shares under it. Each from 25 hits and 25 blocks, "not enough yet" before that. Every reviewed game captured since 4 December 2026. No combined score.
- API: `GET /players/{id}/hit-confirms`; `hit_confirm` in `GET /characters/{slug}/moves`. The metric kind `gap` and a metric's sample floor (`min_n`) work in the pooled stats, the metrics page and the MCP.
- Snapshot 1.16: `confirm_windows` (our own measured or calculated windows, an allowlist of columns). The player numbers need the tools' metrics public (tools T-313, site part). Needs a rebuild **before** the first 1.16 snapshot goes up: an older API would show the shares without their 25 + 25 floor. (T-313)

## 2026-12-30 (Badge text: bozo)
- The clown badge now reads "bozo" instead of "one and done \ rage quit", on player pages and in the flag filter. The flag itself is still `clown`. Needs a rebuild.

## 2026-12-28 (Player pages open on the character played last)
- Player pages: the character filter on all four tabs starts on the character of the newest reviewed game; All characters is still in the list. `GET /players/{id}` returns `latest_character`. Needs a rebuild. (T-283)

## 2026-12-27 (Whiff lengths, knockdown advantage, repeated moves in combos)
- Frame data tab: the normals' Total column shows whiff / hit / block (T-264). Also in the frame data API and MCP.
- Player badge `clown`: a clown face with "one and done \ rage quit" for a player who left a ranked set after one game. Cosmetic, like the community badges: the notable stats, comparisons and MR bands never use it (T-270; shipped with T-264).
- Combo routes and move lists: a move used twice in a row shows as two steps, and Ed's Kill Switch Break and Chaser are listed apart (T-265, T-267). No code change.
- Docs: how knockdown advantage is counted (T-266).

## 2026-12-27 (Full re-read: throw techs on wake-up, knockdown advantage without freezes, measured startups)
- T-251: characters page doc: a startup that doesn't fit the move is left blank.
- The style label "Reversal gambler" is now "Reversal-happy" (set pages, player pages, Glossary); older data shows under the new name. Needs a rebuild. (T-254)
- Punished throws and throw techs are no longer whiff punishes: two new rows in the MR bands' damage-taken table and in the MCP glossary. Needs a rebuild. (T-254)

## 2026-12-26 (Automatic import from a second PC, faster reviews, Ryu's Denjin Charge)
- T-242: Combo routes: Ryu's routes with a Denjin Charge have their own section, with a "Denjin" chip instead of a stock count (needs a rebuild).
- T-242: analysis methods and the characters page doc: the charged moves, and how the charge is read.

## 2026-12-26 (Lethal check: okizeme helps links, not cancels; two coaching rules)
- T-239: analysis methods: what a hit gives a combo route's opening, okizeme included (docs only). "Missed lethals: super left unspent" dropped by about 10%.

## 2026-12-25 (Compact stats, T-237)
- Snapshot 1.15: `game_stats` and `set_stats` are views over compact tables with coded ids (`publish/derive/compact.py`), with the same columns and rows. The snapshot went from 2.7 GB to 0.84 GB. The API needs 1.15: publish first, then rebuild the container.
- Set pages with many games (1.0 s to 0.1 s locally) and head-to-head (0.8 s to 0.2 s) read far less.
- MR bands and winning traits read the compact tables directly (3.5 s to 1.8 s, 2.1 s to 0.9 s locally), and after a publish the prepared pages share one read of the counters: 19 s of work per worker is now 6 s. The workers prepare them one after the other, so one CPU stays free for visitors.

## 2026-12-25 (Faster pages and publishes, T-236)
- Snapshot: copied tables keep their column types and `games` is indexed by `set_key`, so the home page and the set lists use their indexes (the queries took 1.7 s locally and 4 s on the server; now about 0.03 s locally). Same data; the schema version stays 1.14.
- Per round average (`/players/{id}/per-game`): the counters are summed in SQL instead of loading every row (4.0 s to 0.5 s locally for a player with 1,250 games).
- The API, the app shell and its assets are sent gzipped to browsers that accept it; `/mcp` is untouched.
- Publishing: publish.py sends the snapshot's SHA-256 and `swap_snapshot.sh` compares it instead of repeating the integrity check (about 11 minutes on the server). Without a checksum the script checks as before. Needs the new `swap_snapshot.sh` installed on the server; the old one ignores the checksum.

## 2026-12-25 (Every move by its own name, landed throws counted once, a stopped re-analysis counts as a failure)
- T-219: no code change. docs/analysis-methods.md: how follow-ups, target combos and Jamie's drink moves are named, and that Mexican Typhoon and DDT count as specials.
- T-221: no change.
- T-224: no code change; the numbers move with the next publish after the re-analysis.

## 2026-12-24 (README thanks)
- README: thanks to Satorha, Schmiddy, DoYouWannaTaste, Cheez and Exous for their feedback and help testing SHOTOKAN.
- README: one more thank-you, for technical support and resources.

## 2026-12-24 (Hands-off batches, faster round endings, Ed's Flicker, players who changed name, lengths end with the round)
- No code change; the next publish carries the relabelled special strengths (combo sheets, move usage, special strengths) after the full re-analysis. (T-192)
- No code change. After the re-analysis, Seconds per burnout, Seconds installed and the per-second install metrics no longer include the time after a round's end. (T-195)
- No code change. The two fireball metrics' descriptions change with the next publish. (T-197)
- T-214: docs/analysis-methods.md: Ed's Psycho Flicker is counted once per use, with OD, charged and quick as separate moves.
- T-216 (seen when T-214 was published): publish.py waits up to 20 minutes, was 10, for the server to check and switch to a new snapshot; a 2.7 GB snapshot takes about 9.

## 2026-12-23 (T-179, T-180, T-181, T-186: wiki values out of the snapshot, economy counters, Capcom frame data)
- Snapshot 1.14 (T-179): the SuperCombo wiki's block advantage and startup leave the snapshot (`punish_windows.wiki_adv`, `pokes.startup`, `oki_strings` / `pressure_strings` `startup` and `wiki_adv`); `punish_windows.adv_used` is the measured advantage only (`adv_band` NULL without it) and `check_note` keeps the analyzer's word without the wiki's number; `validate()` refuses a snapshot that still has any of them (`publish.py` `INTERNAL`, `scrub_wiki`, `wiki_leaks`). MCP `block_punishes` definitions say so.
- T-181: MR bands and winning traits pool num / den per group by registry key (median of players' pooled values kept as the spread); the player page's Summary is per round from the registry ("Per round average"); MCP stats honour `per`, keep ratios to 2 decimals, read internal metrics from metric_defs.internal and list only registry key metrics.

## 2026-12-22 (Guard type per move and low / overhead starter metrics (T-173))
- Snapshot: `hits.starter_guard` stays out of the snapshot (frame-data derived, T-118) and `validate()` refuses it; the low / overhead starter counts ship as registry metrics (T-173).

## 2026-12-22 (T-167: oki first press, real meaty timing, 12-frame oki window)
- Set page Offense tab: the oki "Landed by the first press" note no longer says "the meaty"; the string follow-up filter reads kind `first press` (T-167). docs: situations.md and data-model.md describe the first press, its meaty timing and the 12-frame oki window.

## 2026-12-21 (T-157, T-162, T-163, T-164: corner carry fix, Drive Impact context, defender-aware safe jumps)
- API: carry_flags / carry_rounds stay internal (stats.INTERNAL, sets.INTERNAL_COUNTERS) (T-157).
- docs/analysis-methods.md, "Safe jumps on oki": the number now depends on the defender's fastest usable reversal (text in work\t163-t164\after.md); metric meanings change through `metric_defs` at the next publish. (T-163)

## 2026-12-20 (T-159, T-160, T-161: safe by spacing, lights thrown, findings by patch)
- API: the T-159 / T-160 metrics and counters stay internal (`stats.INTERNAL`, `sets.INTERNAL_COUNTERS`); test in api/tests/test_block_punish_windows.py.

## 2026-12-20 (T-158: block punishes wording; mid-range punish windows internal)
- "Block punishes" instead of "close punishes" on the site and in the MCP; glossary entries for block punish and whiff punish, and a line that ranged block punishes are internal; the set page's Punishes card drops the mid-range row; MCP block_punishes returns block_punishes / missed_block_punishes (was close / mid / missed_close); pooled stats and set stats leave the mid-range punish metrics out (T-158).

## 2026-12-20 (Overnight batch 2026-12-20: T-105, T-138, T-141, T-145, T-146, T-148, T-149, T-151, T-155)
- MR bands lens table and the MCP glossary: "Own offense beaten by a reversal" replaced by "Own offense beaten by an invincible reversal" and "Own offense beaten by a wake-up button" (T-146).
- No code change. After the A.K.I. sets are re-analysed and published, the site shows A.K.I. 6HK / 6HP in move usage, press outcomes, combo routes and the frame data tab instead of 4HK / 6MP. (T-148)
- No code change. After the backfill and the next publish, the throw rows in press_summary, throw_attempts, defense_presses and round_openers show real throw damage, and a few presses move from whiffed to got throw (whiffed_pct down, got_hit_pct up). (T-149)

## 2026-12-19 (mid-set character switch, publish from a frozen copy)
- docs/data-sync.md: the publish builds from a frozen copy of sf6.db (T-150); the hourly run skips only while a long job holds the writer lock.
- Mid-set character switch (tools T-152): the set page shows "Elena (G1 Chun-Li)" and each game's own character on the stat tabs; a set counts on every character played in it (player_character, profile characters); a switcher is banded by the MR of the set's character; the per-game Vs filter and the MCP `character_matchup` count games by each game's characters (`sets_with_switch` added); test `api/tests/test_char_switch.py`.

## 2026-12-18 (punish windows with movement, corrected move labels)
- MCP block_punishes: stand-still and with-movement window counts and rates, plus `windows_rule` (T-106); docs updated (mcp, analysis-methods, set-detail).
- Moves, combos and whiff-punish rates use the corrected Terry / Sagat / E. Honda labels, Kimberly's spray cans and the new whiff windows (rebuilt data, T-127 / T-136 / T-137).
- Glossary (site and MCP): Super insurance, a SHOTOKAN term, with the current calibration figure.

## 2026-12-18 (frame data tab order)
- Frame data tab: specials grouped by motion and button (236, 214, 623 ...; L, M, H, OD), follow-ups under their starter, supers SA1 to CA; input-first rows with the move name in a tooltip; unknown inputs show the name marked 'input unknown' (T-132).

## 2026-12-18 (About: lenses, spectra, AZFGC)
- About: "The lenses" leads with .shog's coaching rules (they win when sources disagree) and adds E.X. Dojo; "Spectra, not labels" shortened; the thanks credit the AZFGC's local sessions and suggest supporting grassroots scenes.

## 2026-12-18 (About page)
- About: trimmed from 27 cards to 17. The dated "Top player habits" and "What the data says" sections (numbers as of 6 December) are replaced by "Where to find the findings", linking MR bands, What winners do differently, Archetypes and Observations; "Make one adjustment at a time" and "Matchups can change the rules" move to "How I view the game"; the Archetypes card is shortened; new thanks (AZFGC; Satorha, LFH, Juzzy; Newbie Fight Club and E.X. Dojo). About cards can carry a link (`href`).

## 2026-12-18 (Library > Characters)
- Library > Characters (T-131): /characters is a character picker (set counts; GET /characters gains "sets"); character pages get tabs: Frame data (default, /characters/{slug}, the measured moves) and Combo routes (/characters/{slug}/combos); a tab with too little data says "Not enough data yet"; /characters/{slug}/moves and the old combo anchors (#lethal, #combos, ...) redirect.

## 2026-12-18 (damage formula)
- Moves page and get_frame_data: normal damage only, damage_formula note (1.2x on counter hit / punish counter); per-state damage dropped from older exports and snapshots (T-130).

## 2026-12-18 (snapshot 1.13: one normal value per move)
- Snapshot 1.13 (T-128): `move_frames.varies` and `move_frames_meta.formula`. The moves page shows one normal value for block and hit (a clean hit on the first active frame), "few samples" instead of a meaty fallback, ranges marked "varies with height" for air normals and dive kicks, typical and best values marked "varies with spacing" for specials like Spiral Arrow, active frames and recovery / total as X(Y) (on contact, whiff in brackets), and the state formula line; the counter-hit / punish-counter columns and the "more" list are gone. MCP `get_frame_data` returns the same values with `notation` and the formula note; glossary entries for the new terms. Docs: data-model, mcp. Test: `test_frame_data.py`.

## 2026-12-18 (rekka methods)
- Docs: analysis-methods "Rekka chains" section updated: the defender's real choice and outcomes, the 30-frame press window, Yasmine as rekka-like, "Alon 2" (T-125).

## 2026-12-17 (snapshot 1.12: measured moves)
- Snapshot 1.12: SHOTOKAN's move property reference measured from the captures (move_list / move_frames / move_frames_meta from the tools' move_frames.json; newest patch per character, carried values stored once and marked, withheld fields dropped). New page /characters/{slug}/moves, linked from the character page; API GET /characters/{slug}/moves; MCP get_frame_data returns `measured` with sample counts and the few / carried / changed marks (T-114).

## 2026-12-17 (Stats by MR and What winners do: cached and warmed)
- Stats by MR and What winners do no longer time out: `mr_bands()` and `traits()` are cached per snapshot (`api/app/cache.py`, now the one `@cached` for the API: overlapping requests compute once, an older snapshot's results dropped) and warmed in a background thread at startup and after each publish (`SHOTOKAN_WARM_INTERVAL`, default 10 s). A cold call is ~3 s instead of 20-27 s: the MR bands registry lookup ran once per metric and player-set (300k snapshot-file checks), and both pages read all 2.8M `set_stats` rows instead of the ~80 counters they use. Output unchanged. Docs: architecture, docker, pages/mr-bands, pages/traits. Test: `test_slow_pages.py`.

## 2026-12-17 (frame data: SHOTOKAN's own values only)
- Snapshot schema 1.11 (T-118): `frame_data` holds SHOTOKAN's own values only (measured startup, reach, reach against an attacking opponent, cancel, poke class); no wiki block advantage or frame counts. MCP `get_frame_data` describes them as measured from captures, gives reach in training-room squares (p90 / max with sample counts; fixes T-116), and says "not measured yet" for block advantage, active and recovery. The API doesn't serve an older snapshot's frame data. Docs: data-model, mcp, mcp-guide. Test: `test_frame_data.py`.

## 2026-12-17 (rekka glossary, analysis-methods)
- MCP glossary: "Rekka".
- docs/analysis-methods.md: rekka chains, and the 17 Dec special-name label fix under "Special strengths".

## 2026-12-17 (docs: code gate, archetype confidence)
- docs/data-sync.md: `publish auto` also defers while the tools' code is not approved (`code status`).
- docs/analysis-methods.md: archetype confidence words (High / Medium / Low from the bootstrap share).

## 2026-12-17 (spectra after the T-71 audit, player-page trait line)
- Snapshot schema 1.10: `style_labels` and `player_character.profile_line_json`.
- Player page (T-75): archetype plus a 2-3 trait line, style labels shown only when they held in most sets, full spectra in a fold.
- Renamed Temperament ends and style labels (Observant / Passive / Button taker / Volume presser; Tick-thrower / Judoka / Turn-Stealer / Turn-Taker); Composure, Adaptability and Variety dropped; Poke volume and Drive spending added. Glossary, MCP and docs updated.

## 2026-12-16 (night: counter-hit confirms, anti-airs without arc specials, counter metrics on flagged captures)
- KEY_METRICS / MCP: counter-hit confirm rates (`lcf_*`, T-66); anti-air counts leave out arc specials (T-56); counter-hit / punish-counter metrics use their flagged-capture denominator (T-61) in stats, per-game, MR bands, head-to-head and player profiles.
- docs/analysis-methods: combo links learned only from games with counter flags (T-63); docs/mcp and architecture updated.

## 2026-12-16 (2MK counters, knockdown advantage, armor)
- docs/analysis-methods: knockdown advantage after cancels; 2MK~Drive Rush per-set counters. docs/data-model: `drc_*` counters. MCP glossary: the 'Armor absorbed' lens.

## 2026-12-16 (wake-up options, safe jumps, sweeps, super jumps)
- MCP / stats: wake-up option expected values (`wakeup_ev`); `anti_airs` leaves C. Viper's super jump cancels out.
- docs/analysis-methods.md: wake-up options, burnout events, install tracking, safe jumps on oki, sweeps, super jumps; data-model.md (new columns and set_stats counters), mcp.md, situations.md.

## 2026-12-16 (punish starters, coaching spots, throw share)
- MCP `block_punishes`: `punish_starters` (optimal %, damage left per punish, by window band, starters used, biggest misses as G R @timer with set key); every move named with its character ("Ryu 3HP (-18)"); `player_stats` carries the new metrics.
- docs/analysis-methods.md: Punish starters, Coaching spots (gapped light pairs, keypoint reversal cover, minus-light throws taken), Throw share of turns and the `win_vs_expected` report section; mcp.md, data-model.md.

## 2026-12-15 (jump-in context, Tensenrin)
- MCP `anti_airs` `by_context=true`: both sides split by what came right before the jump (out of pressure, own pressure with gap bands, knockdown, throw, neutral), share and anti-air rate when free.
- MCP glossary names the DPs (Shoryuken, Cannon Spike, Ryuuenjin, Juri's Tensenrin, ...; every strength and OD).
- docs: analysis-methods (jump-in context section, anti-air label fix), mcp.md, data-model.md, situations.md.

## 2026-12-15 (round starts doc)
- docs/analysis-methods.md: round starts (first hit, opening exchange, opener repeats, corner carry); round-costing reversals count only rounds the attacker lost.

## 2026-12-15 (capture queue, hourly publish)
- MCP tool `capture_queue`: replays queued for recording, per list and per replay, as of the last publish. The snapshot copies capture_queue by column allowlist (no ID-file notes or recorder errors), drops local-only lists, and marks replays already on the site as recorded.
- publish.py uploads with BatchMode=yes, ConnectTimeout, keepalives and hard timeouts (a locked ssh-agent fails at once with UPLOAD FAILED); publish.json keys upload_target / admin_host for the tools' hourly publish; docs/data-sync.md (Hourly publish) and docs/deployment.md (Backups).

## 2026-12-15 (Discord bot)
- `bot/`: a Discord bot (container `shotokan-bot`, `docker/bot.Dockerfile`) that answers questions about SHOTOKAN data in one Discord server. Claude Opus 5.5 reads the MCP server through the Anthropic Messages API MCP connector with its own bearer token. `/shotokan ask`, @mentions, threads with follow-ups (append-only history, capped) and an admin `/shotokan usage`. Access by server, channel and role, a per-user daily limit, an optional monthly budget, and a usage/cost log in `bot.sqlite`. Settings template `bot/bot.env.example`. CI runs the bot tests and builds the image. Not deployed yet.
- Docs: discord-bot.md (new), architecture, overview, mcp, deployment, docker, README.

## 2026-12-15 (manual)
- `/manual` (Library menu): overview, a page per site page, metrics live from `metric_defs` (grouped, searchable), data model, architecture (Mermaid diagrams, lazy-loaded), agents, feedback loop. `/manual/history` (dated timeline of manual versions and the repos' CHANGELOG entries) and `/manual/history/{date}` (read the manual as of a date, line diff against today).
- Snapshot schema 1.9: `manual_versions` / `manual_blobs` / `manual_timeline` from config `manual_dir` (`publish/derive/manual.py`); validation re-checks every hash and refuses CFN-like numbers and drive paths. API `/api/v1/manual/*`. New dependency: mermaid.
- Docs: overview.md, pages/manual.md, data-model, architecture, README; analysis-methods (reversal economy, tick throws, teched throws), mcp.md, situations.md.

## 2026-12-14
- Set page, Offense tab, pressure and oki strings: strings that landed and which press landed them (first press, later strike, throw, after a shimmy), presses beaten by a reversal apart from other got-hits, and damage dealt, taken and net per string plus damage per landed string. String labels mark "beaten by a reversal" and "shimmy, then hit".

## 2026-12-14 (perfect parries of fireballs)
- docs/analysis-methods.md: fireball outcomes flag perfect parries (from the contact code, checked against the game's own perfect-parry counter); the new rates (fireballs perfect parried, fireballs faced perfect parried, share of fireball parries that were perfect) arrive through the snapshot's `metric_defs`, no code change.

## 2026-12-14 (metrics from the registry)
- MCP pooled stats (`api/app/queries/stats.py`) compute every metric from the snapshot's `metric_defs` (counts per round, rates and ratios pooled, registry keys and aliases, `<counter>_n` samples) instead of a local list; checked key by key, no earlier value changed. A snapshot without `metric_defs` gives plain per-round counters.
- MR bands take each metric's kind and num / den from `metric_defs`; winning-traits rate labels come from it too (`metrics.by_parts` / `rate_label`).
- The demo snapshot used by the tests carries the registry (`publish/demo/metric_defs.json`).
- docs/mcp.md updated.

## 2026-12-13 (structure and conditioning)
- "Plant and Harvest" is now called **Structure and Conditioning** everywhere (glossary term, About page, MCP glossary).
- Set page, Offense tab: a Structure and conditioning block under the strings: each player's pressure and oki mix in the first third of the set against the last third, and second-half oki after 2+ early oki throws landed. From the tools' new `sc_*` set_stats counters (`shared_core_structure.py`).
- Strings recomputed for every set (tools): a follow-up that frame traps keeps the turn even after an even or minus button (about 520 strings had been cut there, mostly H dive kicks 0 on block at that height); a landed throw is always result `throw`. docs/situations.md updated.
- MCP `player_stats` and the other pooled tools: `sc_*` rates and damage per string (first third vs last third, conditioned vs unconditioned).

## 2026-12-13 (named follow-ups, string fixes)
- Pokes, lights and cancellable normals: the usual follow-up names the next move (5HK, Drive Rush) instead of "button".
- Oki and pressure strings recomputed for every set (tools `shared_core_turns.py`): a chain, special cancel or Drive Rush cancel before the defender is free keeps the turn; frame kills (a whiff before wake-up, then another press) no longer end oki strings and show as "(frame kill)"; meaties use the measured block advantage. One-press pressure strings went from 62% to 29%. `docs/situations.md` updated.

## 2026-12-13 (fireball metrics, docs)
- docs/analysis-methods.md: Fireballs section. The tools' new Neutral metrics (`fireball_*`, `fireball_faced_*`) reach the site through `metric_defs` and set / game stats at the next publish; the raw `projectiles` table isn't in the snapshot.

## 2026-12-13 (cache headers, pie legend, section links)
- Cache headers from the API container: the app shell and `/_app/version.json` `no-cache` (deploys show at once), hashed `/_app/immutable/*` cached for a year; nginx example matches; tests in `api/tests/test_cache.py`.
- Damage-by-lens pie: on phones the legend goes under the pie at full width and bar rows can shrink, so no page scrolls sideways at 390px.
- Links straight to a set-page section land on it once the data has loaded.

## 2026-12-13 (set page audit fixes)
- Neutral / Footsies: pokes, lights and cancellable tables get a full-width card per player, scroll inside it, and drop the Presses, Whiff and Usual follow-up columns on phones (no more sideways page scroll at 390px).
- Section links clear the sticky game filter's real height (`--filter-h`); the contents' scroll-spy uses it too.
- The PairColumns bar explainer shows once per page; negative figures use a true minus sign.

## 2026-12-13 (pokes safe on block)
- Neutral / Footsies: Pokes leave out sweeps and buttons at -10 or worse on block (and hand-set non-pokes like Cammy's 2HP); the section note says so. docs/situations.md updated.

## 2026-12-13 (lights and cancellable normals)
- Set page, Neutral / Footsies: Pokes now holds mediums and heavies that can't be cancelled; new sections Lights in neutral and Cancellable normals (same table: presses, range, hit / got hit / whiff, net damage each, usual follow-up).
- Stats by MR: rows for lights and cancellable normals in neutral that hit; MCP `player_stats` gets their rates and net damage each.
- docs/situations.md and set-detail.md updated.

## 2026-12-13 (pokes, pressure and oki strings on set pages)
- Set page, Neutral / Footsies: a Pokes section (per-button pokes, range, hit / got hit / whiff shares, net damage per poke, usual follow-up).
- Set page, Offense / Defense: a Pressure and oki strings section (frame-trap and gap shares, follow-up throws, net damage per string, most common strings).
- `GET /sets/{key}` returns `pokes`, `oki_strings` and `pressure_strings`; the snapshot carries the three tables. Stats by MR: rows for pokes that hit and that got hit; MCP `player_stats` gets the poke rates and net damage per poke.
- docs/situations.md: definitions and diagrams of neutral, pokes, pressure and oki (copy of the tools repo's).

## 2026-12-13 (oki strings, frame-aware defense, super unspent)
- Stats by MR: rows for oki and pressure follow-ups that frame trap / have a gap / frame traps that hit, pressing after blocking a plus or minus move (and how it went), and missed lethals with the super unspent.
- MCP: `player_stats` gets the same rates plus net damage per oki and pressure string; `lethals` gets `super_unspent` per miss and `missed_super_unspent`.

## 2026-12-12 (name scrub)
- Replaced the player's real name with "shog" everywhere in the repo (comments, docs, changelog).

## 2026-12-12 (Stats by MR: throw tech rows)
- Stats by MR: new rows for throw techs punished (shimmy punishes, per round and % when free), whiffed throws punished and own throw techs punished. The Neutral note is rewritten from the 2026-12-12 snapshot (whiff punishes on ground normals only, per-round numbers), and a new note covers shimmy punishes. Docs: pages/mr-bands.md.

## 2026-12-12 (whiff punishes without throws)
- Wording: whiff-punish chances are whiffed ground normals only (player page tooltip, MCP glossary). Whiffed throw techs punished (shimmy punishes) and whiffed throws punished are new metrics in the snapshot's `metric_defs`, grouped with the throw stats; the MR-band notes say their whiff numbers predate the split.

## 2026-12-12 (player page: Vs filter)
- Player Summary: a **Vs** filter beside Character narrows the record tiles, Per game average and the damage pie to games against one opponent character (e.g. Mai against Ryu); MR over time and Strengths and weaknesses stay all-opponent.
- New `GET /api/v1/players/{id}/per-game` (character, opp_character, window all / recent10 / last7; `stats=0` for the opponents list), computed live in `api/app/queries/per_game.py` with the publisher's per-game fields; checked equal to the stored per-game numbers when no opponent is picked. Docs: architecture.md, pages/player-profile.md.

## 2026-12-10 (Behaviour profile: per-character spectrum range)
- Behaviour profile, one character: the spectrum bars read "range undefined-undefined" because `player_character.spectra_json` had no `lo` / `hi`. The publisher now adds `lo`, `hi`, `per_set` and the latest set's evidence (as for all characters); SpectrumBar falls back to "mean of N sets" if a range is missing. docs/data-model.md updated.

## 2026-12-10 (MCP: Buckler rankings)
- New MCP tool `buckler_rankings` (region, character, player, limit) over the Rankings page's data, through the same route; test added (35 pass). Docs: mcp.md, mcp-guide.md, pages/rankings.md.

## 2026-12-10 (docs: shared definitions)
- docs/architecture.md: new section on what the site shares with the tools (metrics registry in `metric_defs`, per-round scaling, schema reference) and the 2026-12-10 SQLite recheck; data-model.md lists `metric_defs` and `schema_tables`; data-sync.md covers snapshot indexes and `cli.py publish`; pages/mr-bands.md and pages/traits.md say per round.

## 2026-12-10 (metrics registry, per-round stats, faster publish)
- Snapshot carries `metric_defs` (the tools' metrics registry: label, group, numerator / denominator, scaling) and `schema_tables`; new `api/app/metrics.py` reads them (older snapshots fall back to page labels).
- MR bands and winning traits: counts are now per round (were per game), from the stored `rounds` counter (else counted from `games.round_winners`); labels come from the registry, API keys unchanged.
- publish.py recreates the source's primary-key and other indexes in the snapshot (`copy_indexes`): a full publish takes about 45 s instead of about 10 minutes.

## 2026-12-10 (set order)
- Set lists sort by when each set was played, to the minute (`queries.sets.played_at`: the last game's time; bare `HH:MM` game times take the set's date, missing times fall back to the date). Home page: review day, then played time, then review time; before, sets reviewed and played on the same day fell back to set-key order. Same key for the all-sets list, a player's set list, archetype timeline and head-to-head.

## 2026-12-10 (rankings docs)
- docs/pages/rankings.md: the pull's new pacing (2.5-3.5 s a page, retries on transient errors, a 3-minute wait on a rate limit).

## 2026-12-09 (Buckler rankings: North America)
- Rankings page: Worldwide / North America switch. North America shows the top 100 North American players and the top 20 North American players of each character, with NA rank and world rank (API: `na_overall`, `na_characters`, `na_on_site`).

## 2026-12-09 (Tendencies tab: round openers and special strengths)
- New player tab **Tendencies** (`/players/{id}/tendencies`, `GET /players/{id}/tendencies`): round openers (first button of each round, the player's and opponents', with outcomes) and each special's strength mix by situation, with the character-wide mix.
- New MCP tools `special_strengths` and `round_openers` (stats.py); the snapshot gains `round_openers` (derive/extras.py). Tests cover both tools.
- docs: mcp.md, pages/player-profile.md.

## 2026-12-09 (special strengths)
- docs/analysis-methods.md: "Special strengths" section. Light / medium / heavy labels now come from the capture's input log (the game's animation names reuse one animation for several strengths); every set was re-ingested, so move usage, combo routes, punish windows and the lethal check use the pressed strength.

## 2026-12-09 (MCP archetypes test)
- test_mcp: the archetypes tool check compares against the site's archetype list (11 since Throw-heavy was added in v2) instead of a fixed 10.

## 2026-12-09 (Buckler rankings every 12 hours)
- The rankings pull runs every 12 hours instead of hourly: page text, the stale warning (now after 26 hours) and docs updated.

## 2026-12-09 (Buckler rankings page)
- New Library page, Buckler rankings (`/rankings`): Capcom's Master ranking for the current phase, the top 500 players by MR (each player once, on their highest-rated character) and the top 20 of every character, with links and flags for players already on the site, a filter and an "only players on this site" switch. `?c=<character>` opens one character.
- API `GET /api/v1/rankings` reads `rankings.json` next to `current.db` (not in the snapshot), refreshed hourly by a scheduled Buckler pull on the publishing machine (docs/pages/rankings.md).

## 2026-12-09 (second critique, 26/40: phones first, all findings)
- Phones: hidden tooltips no longer widen the page (display:none, width capped to the screen); the Games table, missed lethals and two-player comparison rows become cards or stacked rows; the Players table keeps name, characters, sets and rank; the site header scrolls away so only the page filter sticks; set tabs wrap into two rows (review / stats); DamagePie percentages sit beside their bars.
- Matchups: the picked character and filters live in the URL (?c=&mr=&ctx=&view=), the result scrolls into view on one-column layouts, and the MR band is a select (BandFilter, also on Archetypes).
- Correctness: landed throw attempts count only attempts followed by a throw hit (teched throws were counted as landed); Home's player count matches the Players page; the archetype tooltip says 10+ sets.
- Consistency: Strengths / Leaks everywhere; a catch-all "Other" slot is grey; player two's figures in the numeric face; timestamps (G1 R2 @77) styled and kept on one line (TsText); selected toggles are inverted and carry aria-pressed; short set tab names, grouped.
- Clarity: band medians say above / below band and whether that's good; MR bands "Size" is now "Change" (in spreads) with per-measure precision; lethal and throw totals carry their unit; one scale for both players' starter bars; the set meta line says the result once; replay IDs moved to a tooltip.
- Recovery: an error / 404 page with next steps; the header search says when nothing matches and Enter falls back to the Players list (/players?q=); the Sets search has a visible label.
- Reading: story items show headline and Try this with the detail folded; observation titles split into headline and dek; set-style numbers fold into "The numbers"; table-of-contents scroll-spy with Return to top last; MR chart breaks lines across games on another character and gives each character's latest and peak MR; tap shows term definitions and style-label notes on touch screens; small notes capped at 60ch; footer aligned on phones.

## 2026-12-09 (site critique fixes: harden, adapt, layout, distill, colour, clarify, optimize, polish)
- Correctness: story chips only for "Worked well" / "To improve" (Change and Neutral rows no longer show as Cost); game scores read winner-first; set notes drop a stale "(rounds a-b)"; set summaries orient round scores by the winner; latest sets order by review date.
- Matchups: an Everyone / "Without the site owner" toggle (`/matchups?view=others`).
- Phones: stacked set rows with "Won by X", an "On this page" select instead of the scrolling contents row, edge shadows on scrolling rows, pie slices found by tapping the legend.
- Layout: player summary tiles grouped (Offense / Defense / Drive) with the MR band median beside each; set Summary shows the 5 spectra where the players differ most, the rest behind "Show all"; style labels are plain glossary links with their definition on hover or focus; long observation headlines in the body face; text measure 66ch; reports past the newest two folded.
- Distill: one Sets search field (a replay ID opens its set); the owner's badge only on the owner's page; "(set style)" written out in the Players list; badge names say what they mean.
- Colour: characters on the MR chart use the categorical colours (blue / orange stay P1 / P2); red kept for the stamp, lesson numerals and losses; browser controls, selection and links in ink; observation topic chips without side bars.
- Clarify: no local file paths in observations; Economy of Buttons, Plant and Harvest and Read or react in the Glossary and linked where used; footer date in ISO; a title per page.
- Optimize: a loading bar between pages; short set links `/r/<replay ID>`; MR bands' biggest differences compare neighbouring MR bands only (not Under Master).

## 2026-12-08 (MCP: defense choices, anti-air fixes)
- New MCP tool `defense_choices`: what a player or a group (notables, a character, everyone) does with each free wake-up and after-block moment (hold, Drive Parry, invincible reversal, buttons by timing (reversal, quick, safe, reactive delay, late), throw tech, jumps), each reversal's results and net damage per use, and each button timing's results.
- Snapshot: new table `defense_presses` (the wake-up and after-block presses one by one, from press_outcomes) built by `publish/derive/extras.py`.
- `anti_airs`: the anti-air rate now counts air-to-airs and trades, matching the site and `player_stats` (it was ground anti-airs only); adds the rate by starting distance, what was pressed on the jump-ins that got through, and an optional forward / neutral split (`by_direction`).

## 2026-12-08 (observations as an analyst's log)
- Observations page: each note is a log entry with a meta column (note number, date, topic tag with a coloured edge, "revises" link), the headline and first paragraph, and the rest folded ("Read the full note", or "Show full notes" for all).
- Evidence: players, sets, pages and other notes are links (a note link jumps across pages); script and table paths fold into "Sources".
- The topic filter lists every topic in the data (Archetypes, Offense and Resources were missing).

## 2026-12-08 (reports in the Dojo Board style)
- Reports are restyled when served (`api/app/report_theme.py`): paper sheets on the desk wall (one per section), condensed headings, headband-red numerals on ordered lists, black-belt contents and chips, tally tables, practise and caveat cards. Report files are unchanged.
- Site fonts copied to `web/static/fonts/` so reports can use them; the report CSP allows `font-src 'self'`.
- Reports list cards get the red title rule; the report frame loses its border. DESIGN.md: new "Reports: the Dojo Board" section.

## 2026-12-08 (Replay Desk redesign)
- DESIGN.md (new): the site's design system, "The Replay Desk": a dark analyst's desk plus a light "desk by day", following the device setting. `.impeccable/design.json` holds its example components.
- Type: Barlow (prose), Barlow Condensed (headings, table headers, logo) and JetBrains Mono (measured figures: table numbers, tiles, scores, MR, chart ticks), self-hosted via @fontsource (no Google requests). The 22 one-off font sizes are now named roles (`--fs-*`).
- Colour, from Street Fighter: player one Hadoken blue (Ryu), player two Shoryuken orange (Ken), Ryu's red headband for the result stamp, lesson numbers and a lost result, gi white and black belt for the two themes; interactive states are neutral (ink on gi). Player names on set pages in their colours. Non-player categories use teal / gold / violet / pink / green; outcome bars are coloured by meaning (converted / punished green, missed gold). All palettes pass a colour-blind and contrast check in both themes.
- New set-page components: the round strip (one cell per round, by winner, grouped by game), the result stamp (Summary and What to practise), and numbered "What decided it" lessons.
- Comparison tables (`PairColumns`): one bar per player instead of a split bar. Percentages sit on their own 0-100% track; counts share a scale from zero. Split bars remain only for true shares of a whole.
- Fixes: AZFGC badge text readable; damage-taken cell separators.

## 2026-12-08 (design critique fixes)
- Set pages: one header (names, characters and score once; one meta line; tabs in one sideways row), a "What decided it" list at the top, players side by side in one comparison table (`PairColumns` is now a table), spectra as dot rows (`SpectraCompare`, also on the player Behaviour profile) in place of the radar, prediction after Games and labelled as written before the review. The Fixes tab is "What to practise" and falls back to each player's habits when there are no hand-written fixes.
- Wording: style labels renamed to describe, not judge (Parry-masher → Early parrier, Leaky spender → Loose spender, Spammer → Volume presser, Gun-shy → Cautious, Walks into trouble → Cornered advancer, Masher → Early presser, Passive → Quiet, Pushed → Pushed back) in the site, glossary and MCP glossary. Habits and read notes name the player instead of "Their" / "How to beat this" (`wording.ts`); tips in player profiles name the player (publish). New `Term` hover definitions linking to the glossary. Menu items and headings in plain words (Stats by MR band, Character matchups, What winners do differently, Combo routes, Behaviour profile).
- Phones: set lists become stacked rows; wide tables keep their first column in view; the player page has one "Habits from" window for Per game average and Strengths and weaknesses, and uses the shared table of contents.
- Home leads with the latest sets and a "Back to <player>" link (remembered locally); Players list gets a sort control and a legend; "/" focuses search; loading skeletons and plain error messages.
- Accessibility: dark-mode active pills use dark text (`--on-accent`), nav dropdowns drop the ARIA menu roles, darker light-mode green, placeholder contrast, recent-set chips say W / L in text, `aria-pressed` on toggles.
- Player header shows the latest MR per character (API `by_character[].latest_mr`). Stats by MR notes show a headline and first sentence with the numbers folded away. The cat-note column on the head-to-head win-rate table is gone.
- Typography: lining tabular numbers in tiles, balanced headings, pretty paragraphs, a tinted box in place of the side bar on tips. PRODUCT.md added (design context).
- Methods: a lone fireball or lone Drive Impact is never a missed lethal (tools 2026-12-08).

## 2026-12-08 (thanks)
- About page: a "Thanks" section (AZFGC training partners, Newbie Fight Club beta testers, E.X. Dojo). README: the same note from .shog.

## 2026-12-08 (missed confirms vs wrong routes)
- Lethal chances split misses into **missed confirm** (one button, not a light or 2MK, with nothing after it) and **wrong route** (a combo that went another way): the set Offense page's lethal bar and missed-lethals table (new Kind column), the player page's lethal tile, the `lethals` MCP tool (`missed_by_kind`), glossary, About and methods notes. Super-ending routes now count (tools 2026-12-08).

## 2026-12-08 (archetypes v2)
- Player archetypes (tools `player_archetype.py` v2): 10+ sets on a character (was 5+); every behaviour is measured against the character's and the MR band's average; Rushdown/Observer and Counter-puncher/Wall are the two ends of one axis each; Grappler only for characters with a command grab, new **Throw-heavy** for the rest; the label is the winner across 100 resamples of the player's sets, with a close second shown as "A / B" (player tile, Archetype Stats "Who is which").
- Set styles v2 (tools `quick_review_reads.py` / `archetype_calibrate.py`): built from choices, not results. Fundamentalist now means few whiffs per press and a high anti-air rate with middling aggression (it used counter hits, which mostly recorded who won); Defensive is checked first.
- Archetype Stats notes, the Stats by MR set-style note, About, the MCP glossary and server text, and docs (analysis-methods, data-model) rewritten for v2.

## 2026-12-08 (charts: damage taken, spectra radar, set-page comparisons)
- Damage taken by situation (player Summary and the set Neutral tab): the donut names every situation at 5%+ (up to the 8 categorical slots) and folds the rest into a grey Other; a bar per situation shows its share, damage per game and total, with "Show all" for every situation.
- Publish: `taken_share` is now every lens as `[lens, pct, damage]`, and the share comes from the summed `taken_dmg` (it was the mean of per-set shares, which let one small set inflate a lens next to its raw damage). Needs a new snapshot.
- Player Behavioral Profile: a spectra radar for the player above the spectrum bars.
- Set pages: new `PairColumns` (two vertical bars per stat, each panel on its own scale), `ShareSplit` (a 100% split with a 50% mark) and `DriveFlow` (Drive out vs in per round, with the net). Button Economy, Drive Efficiency, Neutral/Footsies and Offense/Defense use them in place of the Versus split tables; the share of decision presses now actually draws (it was hidden). Jump-ins, whiff punishes, lethal chances, punish windows and throw attempts show as stacked outcome bars; Space shows live time split three ways. `StackBar` takes optional per-part colours and a wider name column.

## 2026-12-08 (mobile and readability pass)
- Phones (700px and narrower): the header scrolls away instead of sticking (sticky filter bars sit at the top instead); the search box gets its own row; the Stats/Library sub-pages and each page's section links are one sideways-scrolling row instead of a wrapped block.
- Tables: dates, scores, game scores and MR stay on one line; wide tables scroll inside their card with an edge shadow when there is more to see; scrolling tables contain their positioned bar fills and screen-reader labels (Archetype Stats and Winning Players Stats no longer scroll sideways on phones).
- Nothing is wider than the screen: filter fields and selects shrink to fit, and single-column page layouts use `minmax(0, 1fr)` so a wide table can't stretch them.
- Touch screens: buttons, menu items, filters and pager buttons at least 40px tall; inputs use 16px text so iOS doesn't zoom in.
- Readability on every screen: more line height, prose capped at about 75 characters a line, slightly larger table text, small text larger on phones, a visible keyboard focus ring everywhere, and reduced motion respected.

## 2026-12-08 (navigation, Stats by MR notes, players filter)
- Navigation: two dropdown groups. **Stats** holds Stats by MR, Stats by Character, Archetype Stats and Winning Players Stats; **Library** holds Observations, Reports (when the snapshot has any), Glossary, Combos by Character and About. The group holding the current page shows its pages as a second row under the header. URLs are unchanged.
- Page titles renamed to match: Archetypes -> Archetype Stats, What winning players do -> Winning Players Stats, Characters -> Combos by Character.
- Stats by MR: the hand-written notes rewritten from the ranked band numbers as of 8 Dec (2,563 player-sets, up from 382 on 26 Nov), including the new Under Master and Below 1400 bands.
- Players page: each filter label stays with its control when the filter row wraps (the Flag label was left at the end of the first row).

## 2026-12-07 (faster publish)
- `publish.py --upload <snapshot>` uploads a snapshot a dry run already built (re-validated first) instead of building it again; `--source` is only needed when building.
- Compressed uploads: with `"compress_upload": true` in publish.json the snapshot is gzipped before `scp` (217 MB -> 36 MB in about 3 s) and `deploy/swap_snapshot.sh` unpacks `.db.gz` uploads before its checks. `--no-compress` overrides the config. Install the new `swap_snapshot.sh` on the server before turning it on.

## 2026-12-07 (display_name badge)
- The `display_name` flag (the name a player is known by, e.g. Punk, Dogura) has its own badge: a name tag with "aka <name>" (hover: "Also known as <name>"), instead of the generic "★ display_name". It no longer appears in the Players page's Flag filter.

## 2026-12-06 (About, Archetypes and traits text refreshed)
- About: winner-vs-loser (1,105 sets), prediction accuracy (945 graded) and notable-player cards brought up to date; the Drive Reversal card split into wake-up (a loser's habit) and blockstun (even, and 93-94% against Drive Rush cancels and blocked specials); new "Oki: give the defender nothing to hit" card; wake-up card mentions invincible reversal rates (obs-0061, obs-0062, obs-0063).
- Archetypes: set-style notes rewritten from the current ranked tables (2,098 player-sets; Fundamentalist now leads at 2000+).
- Traits: note linking obs-0062 and obs-0063.

## 2026-12-06 (lethal route counts)
- Characters page: the "N lethal routes" count on each character tile was always 0 (it counted a `groups` key; lethal cells keep their routes in `entries`). It now counts the routes the character page's Lethal tables show. Test fixture gained lethal routes so the count is covered.

## 2026-12-05 (distances in training-room squares)
- MCP block_punishes and whiff_punishes return `distance_squares` (training-room squares, capture units / 2) instead of raw `distance`; combo routes return `max_distance_squares`.
- Glossary: distances are in training-room squares; corner zone is within 0.75 squares of the wall.

## 2026-12-05 (README)
- README: E.X. Dojo is listed again among the community groups in the profile description.
- README: removed the reference to E.X. Dojo.

## 2026-12-04 (walking-direction damage lenses)
- Damage lenses: "Walked in" is now forward only; new lenses Hit walking back, Hit standing still, Thrown walking forward, Thrown walking back, Thrown standing still (glossary, MR-band lens list, damage pie label "Hit walking forward"). All sets were re-labelled from their captures.

## 2026-12-04 (Italy flag)
- Player flags: Italy (`it`) country badge (green, white and red stripes) and in the Players page country filter.

## 2026-12-04 (throws moved to Offense / Defense)
- Set page: throws and command grabs are left out of "Where the damage started" (Button Economy) and "Buttons that won neutral" (Neutral / Footsies).
- Offense / Defense tab: new Throws section. Offense: throws landed, throw damage and its share of damage dealt, damage per throw, throw attempts, the share that landed or got caught, net damage per attempt. Defense: times thrown, throw damage taken and its share, throw techs. "Throws landed" moved there from the Offense list.
- GET /sets/{key} adds throw_attempts: offensive normal throw attempts with their outcome. The publisher keeps them as a small throw_attempts table (derive/extras.py) before dropping press_outcomes; wake-up and after-block throw presses are techs and are left out.

## 2026-12-04 (movement spectra, style labels, Glossary page)
- Six new spectra from the tools (Press value; Footwork rhythm, Direction, Neutral posture, Gap-closing, Escape from neutral movement) in publish/common.py (ends and score words), traits HIGH_END, the set page (which now lists all twenty spectra; it still had the first ten) and the About page; Initiative's definition changed (share of neutral exchanges started).
- Style labels: web/src/lib/styleLabels.ts (same rules as tools spectra.style_labels) and a StyleLabels component, shown on set pages (per player) and on profiles (from the rounded average scores, up to four plus the "Rarely crouches" tell), with what each label means on hover.
- Glossary page (/glossary, in the nav): terms, spectra, style labels, how scores are calculated, archetypes and set styles, and where damage was taken, from GET /api/v1/glossary, which serves the MCP glossary text (api/app/mcp_glossary.py) so the page and the MCP server stay in step. The glossary gained the labels and scoring topics and more terms. Test added.
- docs/analysis-methods.md and docs/architecture.md: the movement spectra, style labels and the glossary endpoint.

## 2026-12-03 (spectra v2, set-style name)
- Four new spectra (Neutral, Offense mix, Defense method, Button economy) in publish/common.py, traits HIGH_END, the MCP glossary and the About page.
- Composure, Adaptability and Variety are set-only (SET_ONLY / PROFILE_AXES): shown on set pages, left out of player profiles, per-character spectra, won/lost spectra and spectra_trend.
- Set styles are Aggressive / Balanced / Defensive / Fundamentalist again (Footsies Enjoyer stays the player-archetype name); hand-written reads that say Footsies Enjoyer count as Fundamentalist.
- Tests: profiles expect PROFILE_AXES.

## 2026-12-03 (MCP second batch)
- MCP: 10 more tools (46 in all): `glossary` (also as MCP resources `shotokan://glossary/<topic>`), `search_observations`, `similar_players`, `habit_search`, `spectra_trend`, `predict_set`, `round_timeline`, `character_matchup`, `get_frame_data`, `get_combo_library`.
- Snapshot schema 1.8: `frame_data`, `frame_data_alias` and `combo_library` from the tools' JSON (publish config `frame_data_dir`, `combo_library_dir`; derive/reference.py).
- Per-snapshot cache for the slow group computations (`notables_comparison` 11.6 s → instant on repeat; `group_stats`, `similar_players` features, `move_usage` averages).
- Docs: mcp.md (tools, cache, remaining ideas), mcp-guide.md (examples), data-model.md. Tests for the new tools.

## 2026-12-03 (group_stats, local stdio mode)
- MCP: `group_stats(group, character, band, context)`, a baseline group's pooled metrics and per-set spread with no player needed (character, notables, MR band, all), for comparing numbers from elsewhere. 36 tools.
- Local mode: `shotokan mcp-stdio` (`api/app/mcp_stdio.py`) runs the same MCP server over stdio on a local snapshot, so users compare their own sf6.db with the site's baselines. Guide section "Using it with your own data" in `docs/mcp-guide.md`.
- Deploy: the live nginx has the `/mcp` location; the container gets `FORWARDED_ALLOW_IPS='*'` so the MCP log shows real client IPs (docs/mcp.md).

## 2026-12-03 (MCP report tools)
- MCP: 14 report tools (`api/app/queries/stats.py`): `player_stats`, `compare_players`, `compare_to_baseline` (own history, character, MR band or notables, with a spread flag), `wins_vs_losses`, `damage_breakdown`, `lethals`, `drive_economy`, `move_usage`, `anti_airs`, `whiff_punishes`, `block_punishes`, `combo_routes`, `decision_presses`, `notables_comparison`; and 4 prompts (`progress_report`, `button_economy`, `recent_form`, `scouting_report`). 35 tools in all.
- Snapshot schema 1.7: ships `jump_ins`, `whiff_windows`, `punish_windows`, `corner_time` and `fireball_rushes`; `combo_routes` and `press_outcomes` are summarised into `combo_route_summary` and `press_summary` (derive/extras.py) and the raw rows dropped. Player merges cover the new tables.
- Tests for the report tools and prompts.
- Docs: `docs/mcp-guide.md` (for invited users: connecting, what's in it, example questions, prompts, reading the answers, etiquette); `docs/mcp.md` gains the report tools, prompts and an ideas list (resources, observation search, similar players, habit search, trends, round timelines, frame data, scopes, OAuth, write tools).

## 2026-12-03 (MCP server)
- MCP server at `/mcp` (MCP Python SDK 2.x, Streamable HTTP, stateless, JSON): 21 read-only tools that call the same route functions as the site's API (players, sets, head to head, archetypes, traits, MR bands, observations, reports, combo sheets). Off unless `SHOTOKAN_MCP_TOKENS` is set.
- Per-person bearer tokens (`api/app/mcp_auth.py`): SHA-256 hashes in a token file, re-read on change, revoked and expired tokens refused, every request logged with the token's label. `deploy/mcp_token.py` adds, lists and revokes tokens on the server. The shared login skips `/mcp`.
- `deploy/nginx.conf.example`: a `/mcp` location outside basic auth. Docs: `docs/mcp.md` (tools, connecting, tokens, server setup, OAuth TODO with provider options), project plan, architecture, docker, README. Tests: `api/tests/test_mcp.py`.

## 2026-12-03 (player archetypes)
- Player archetypes (schema 1.6): a new `player_archetype` table (from the tools' `player_archetypes`, 5+ sets per player and character, with the reviewer's call applied). Archetypes page: Player archetypes cards and a Who is which table at the top; the per-set reads are now set styles. Profile: Player archetype and Usual set style tiles. Players list: the Archetype column shows the player archetype.
- Fundamentalist renamed Footsies Enjoyer everywhere (older reads that say Fundamentalist count as Footsies Enjoyer); two-word set styles no longer break the MR-bands and archetypes counts.
- Traits page: Set styles table and a note that Composure and Adaptability describe the set. About page: Archetypes and Spectra cards rewritten.
- Observations: the markdown renderer draws `| a | b |` tables and lists that follow a lead-in line (obs-0053's table).
- Demo data: the JP player is HotPoop; demo player archetypes with a reviewer's call. API tests cover them.
- Docs: data-model, architecture (endpoints), analysis-methods, and the archetypes, players, profile, traits, observations and about page docs.

## 2026-12-03 (Players: flag filter)
- Players page: a Flag dropdown (notable players, communities, countries, with player counts) that filters the table; it combines with the text filter.

## 2026-12-02 (Characters: stuns at the wall)
- Character pages: after-a-stun and wall-splat combos show as one "At the wall" list.

## 2026-12-02 (Characters: Drive Impact and stun combos)
- Character pages: a Drive Impact and stun section (after a stun, crumple, wall splat, other), kept out of the main lists; corrected DRC openings that only work on counter hits.

## 2026-12-02 (Characters: jump-in combos)
- Character pages: a Jump-in combos section (most-used jump starters and routes, lethal from a jump), kept out of the main Combos lists.

## 2026-12-02 (Characters: lethal grid)
- Character pages: Lethal shows the most damaging route per super level and Drive spend (2 DRCs, 5 or 6 Drive) from a light, a medium and a heavy starter, with normal-hit and punish-counter damage.

## 2026-12-02 (Characters: most-used combos, install routes)
- Character pages: a Combos section with the most-used starters and routes per kind of hit (midscreen and corner only routes) replaces the efficient and Drive Rush tables for now; install routes get their own section; Mai's stock section lists most-used stock routes.

## 2026-12-02 (Characters: flame stock section)
- Character pages: a separate section for routes that spend a character resource (Mai's flame stocks), with its own efficient and lethal tables; stock counts on rows. The efficient and lethal tables are shared snippets.

## 2026-12-02 (Characters: corner only routes)
- Character pages: corner tables are "Corner only routes" (only routes that differ from, or out-damage, the midscreen ones); the per-route corner-only tag is gone.

## 2026-12-02 (Characters: vs crouching routes)
- Character pages: a "vs crouching" row after each standing-only best route (the best route from that starter that works on crouchers); corner-only routes no longer appear midscreen.

## 2026-12-02 (Characters: corner-only tag)
- Character pages: routes whose ender only works at the wall show a "corner only" tag.

## 2026-12-02 (Characters: Drive Rush combos)
- Character pages: a Drive Rush combos section (best button > DRC route per starter, midscreen and corner, with net against the best meterless route).

## 2026-12-02 (Characters: lethal start types, few-use routes)
- Character pages: lethal tables split into clean-hit, counter-hit and punish counter / Drive Rush starts; clean-hit rows show damage on a counter hit or punish counter too (≈ when converted with the +20% starter bonus), and uses by hit type. Efficient routes with fewer than 3 uses show with a "few uses" tag; each sheet states the character's own Drive and super values.

## 2026-12-02 (Characters section)
- New Characters section (nav, `/characters`, `/characters/{slug}`; API `/characters`): per-character combo sheets with the most efficient route per common starter (clean hit, counter hit, punish counter / Drive Rush; midscreen and corner), side-switch utility routes, and lethal routes by Drive budget with and without super. Starters that share a route are grouped.
- publish.py copies the optional source table `character_combos` (tools/character_combos.py).
- Tests: api/tests/test_characters.py. Docs: docs/pages/characters.md.

## 2026-12-01 (observations markdown)
- Observations page renders the body's markdown (paragraphs, "- " lists, **bold**, *italic*, `code`) with a small escaping renderer (`web/src/lib/md.ts`) instead of showing the asterisks.

## 2026-12-01 (set page: all story categories)
- Set page, All findings by category: categories outside Neutral / Offense / Defense / Player reads / profile (e.g. Resources, Game, Punish) are listed after them instead of being hidden.

## 2026-12-01 (neutral skip lens)
- Stats by MR: damage taken by lens includes the new "Neutral skip" lens (hits set up by a teleport, Dragonlash Kick, Spin Knuckle, Hooligan and similar; from the tools).

## 2026-11-30 (missed lethals: oki)
- Set Offense page, Missed lethals: the advantage the route taken left and the advantage the lethal route usually leaves when it doesn't kill. `GET /api/v1/sets/{key}`: `lethal_chances` rows carry `route_taken_oki` (from `hits.kd_adv`); `lethal_route_oki` comes from the tools (optional column).

## 2026-11-30 (player page: lethals converted)
- Player page, Per game average: a **Lethals converted** tile (rate, with converted of chances), all time, last 10 sets and last 7 days, and per character (from `lethal_chances`, by the attacker's character in each game). Built at publish into `per_game_json` (`lethal_pct`, `lethal_chances`, `lethals_converted`); older snapshots show a dash.

## 2026-11-30 (missed lethals, schema 1.5)
- Snapshot schema 1.5: `lethal_chances` copied from sf6.db (optional table; merged player ids follow it). `GET /api/v1/sets/{key}` returns `lethal_chances`.
- Set Offense page: **Missed lethals** table (route taken vs the cheapest route that would have killed), following the game filter.
- Docs: data model (lethal_chances, burnout events), analysis methods (lethal conversion, burnout recount), set detail, traits and MR bands pages.

## 2026-11-30 (lethal conversion)
- Set Offense page: lethal chances, lethals converted and the conversion rate per player (set_stats from the tools' lethal check). Traits and MR bands: "Lethal chances converted".

## 2026-11-30 (OG, community and country badges; renames)
- Player badges: an **OG** badge (flag `og`), a gold crown with "OG" for long-time veterans of the scene; shown after country / group flags and before the notable star.
- Country badges for **Canada** (`ca`), the **Dominican Republic** (`do`) and **Mexico** (`mx`).
- Publish config `rename` (`{"CFN ID": "name"}`): show a player under the name they're known by. Applied when the snapshot is built, since the ingest keeps each player's latest in-game name; the in-game name stays as an "also played as" name.
- Community-group badges with the group's own logo (`web/static/badges/`): **FightRise** (`fightrise`), **Newbie Fight Club** (`nfc`) and **E.X. Dojo** (`exdojo`); compact lists show the logo only.

## 2026-11-30 (character swap sets)
- A set with a character swap (stored as e.g. "Cammy / Mai") now counts as a set on each of its characters instead of a character of its own: the Players list, player header and summary, the per-character rows and filters (record, windows, spectra, damage pie) and the Archetypes page's top characters no longer show the combination. Per-game stats were already split by each game's character. The set page still shows the set as "Cammy / Mai".
- Player Sets filter by character also finds swap sets (filtering on Mai includes a "Cammy / Mai" set).
- `publish/common.py split_chars()`; test in `api/tests/test_api.py`.

## 2026-11-30 (tests: ten spectra)
- Tests and demo data follow the real spectra axis list: `publish/demo/make_demo.py` and `api/tests/test_api.py` read `AXES` from `publish/common.py` instead of a hard-coded list of eight, so the demo fills Space and Cash-in and the three tests that expected eight axes pass again (22 of 22).

## 2026-11-30 (reports)
- **Reports** (`/reports`, `/reports/{id}`): standalone HTML write-ups, e.g. coaching reports for a training group, shipped in the snapshot from the publish config's new `reports_dir` and never stored in the repo. Each report shows in a sandboxed frame sized to its content; the list shows date, players, title and summary; player pages link the reports that cover them. The nav shows Reports only when the snapshot has some.
- Publish: `publish/derive/reports.py` reads `<title>` and `shotokan-date` / `shotokan-players` / `shotokan-summary` / `shotokan-id` meta tags, links player names to players, skips files with scripts, event handlers, external resources or embeds, and skips everything when anonymizing. Schema **1.4** (`reports` table); the API returns an empty list for older snapshots.
- API: `GET /api/v1/reports[?player=ID]`, `/reports/{id}`, `/reports/{id}/html` (served with a no-script, no-network Content-Security-Policy).
- Docs: `docs/pages/reports.md` (including how to keep reports group-only on a public site); tests in `api/tests/test_reports.py`.

## 2026-11-29 (France flag)
- Player badges: a **France** flag (flag `fr`), drawn like the other country flags; API label "France".

## 2026-11-28 (players list: CFN ID)
- Players list: a **CFN ID** column next to the player name.

## 2026-11-28 (corner time in seconds, short whiffs)
- Set page, Whiff punishing: rows renamed to Reactable whiff-punish chances / Reactable chances converted / Reactable conversion rate; own whiffs replaced by **Opponent whiffs (<15f recovery)** in reach and the share of them **converted** (new set_stats `whiff_short_chances` / `whiff_short_punishes` from the tools, backfilled for older sets).
- Set page, Neutral / Footsies, Space: time cornering the opponent in seconds (per game on All games) as well as the share of live time.

## 2026-11-28 (supers used fix)
- Set page, Drive efficiency: **Supers used** counted correctly (the per-round `supers` field is a list of the supers used, not a number; it was being added up as text). Adds a Level 3 / Critical Art row.

## 2026-11-28 (set tabs: game filter, both players' lenses)
- Set stat tabs: a sticky **Game** filter, All games (counts as per-game averages) or one game (`?game=`, kept across the tabs). API: `GET /sets/{key}` returns each player's `game_stats` per replay.
- Neutral / Footsies: damage taken by lens for both players (the analyzer now keeps lenses for both; older sets backfilled in the tools).
- New **Fixes and Drills** tab (fixes moved off Summary, plus the review's training plan); Summary ends with Games, then Every hit.
- Review text names the players (no he / she / his / her, no character standing in for the player); tonight's five reviews reworded.
- Neutral / Footsies order: Buttons that won neutral, Damage taken by lens, Jump-ins and anti-airs, Space, Whiff punishing. Space shows time cornering the opponent and how many times each player cornered the opponent.
- Wording: whiff-punish "chances taken" is now "chances converted" everywhere (player profile, Stats by MR, What winning players do, About, obs-0040).
- Stats by MR: the damage-taken-by-lens table now covers both players of every set.
- Offense / Defense: Offense beside Punishes, After blocking beside On wake-up; Damage taken by situation removed.

## 2026-11-28 (set subpages)
- Set page split into tabs: **Summary**, **Gameplans and Habits**, **Button Economy** (decision presses, damage per press, top starters), **Drive efficiency** (Drive spent by type, economy per round, Drive Rush classes, super, damage per bar), **Neutral / Footsies** (whiff punishing, jump-ins and anti-airs, space, neutral starters, damage taken by lens) and **Offense / Defense** (damage by situation, throws and counter hits, punishes, after-block and wake-up choices, defense). Shared `Versus` and `StackBar` components and `lib/setStats.ts`.
- Summary: prediction first (what happened as bullet points; the "written before review" note dropped), then Story of the set, Players with a spectra radar for both players (breakdown under "Show the spectra breakdown"), fixes, every hit, and Games at the bottom; a table of contents on the left.
- Gameplans and Habits: gameplans at the top, then each player's habits.

## 2026-11-28 (Sets tab, replay search, sticky filters)
- Player pages: the character filter (and Win rate stats' filter row) sticks under the site navigation while scrolling; the nav's height is published as `--nav-h` for sticky bars and anchor offsets.
- Sets page: the all-sets table gets the **Set notes** cat icon column too.
- Sets page: search by **replay ID** (one game) to open its set. API: `GET /api/v1/replays/{replay_id}`.
- Main navigation: a **Sets** tab between Players and Stats by MR, opening the set search (`/sets`); it stays highlighted on a set's page.

## 2026-11-28 (set icon)
- Set tables (a player's All sets, Sets search): a clickable cat-with-a-note icon in a Set notes column at the end of each row opens the set review.
- Win rate stats, Head to head: the same icon in an **h2h notes** column opens the head-to-head page.

## 2026-11-28 (analysis pages: navigation and charts; paging)
- Stats by MR, What winning players do and Archetypes: a table of contents on the left with anchors to every section (shared `TocLayout`).
- Stats by MR: a Low → high MR trend line beside every band table row (`Spark`), a bar per biggest difference, and a stacked bar of the archetype mix per band; the By band table is gone (counts move into the column headers).
- What winning players do: a "winner higher in" bar from the 50% line on every stat (wins-vs-losses view: the relative difference), clear differences in bold, a win-rate bar per archetype, and a dated note on the newest measures.
- Archetypes: share and win-rate bars, a green / red head-to-head heatmap, and a 1-5 dot strip per spectrum by archetype.
- Observations: 10 a page; Players: 25 a page.
- Content: obs-0040 (anti-air rate when free and whiff-punish chances, winner vs loser and by MR), a Neutral note on Stats by MR, and the About cards "Winner vs loser" and "Punish everything that is punishable".
- About, "The lenses": no longer names E.X. Dojo, DoctaAfrikan or Coosco (local-only material).
- Global: anchor targets clear the sticky site nav (`[id] { scroll-margin-top }`).

## 2026-11-28 (summary navigation, recent sets, windows)
- Player Summary: a table of contents on the left (Return to top, MR over time, Per game average, Damage taken by situation, Strengths and weaknesses).
- The set buttons move above the tiles, under the character filter: All N sets (that character's sets when filtered) and the 5 most recent sets on the filter's character, each "vs <opponent> <games>" opening the set, green border for a win, red for a loss.
- Per game renamed **Per game average**, with a Last 10 sets / Last 7 days / All time switch that also drives the damage pie. Publish adds `per_game.windows` to `player_profile` and `player_character`.
- All sets page takes `?character=`. API: the archetype timeline adds `games_won`, `games_lost`, `opp_id`.

## 2026-11-28 (head to head A-Z)
- Damage taken by situation pie: "Jumped" reads "Got anti-aired" and "Walked in" reads "Hit while moving".
- Win rate stats layout: vs opponent MR across the top, then vs character and Head to head side by side.
- Win rate stats, Head to head: opponents A-Z, 25 a page with page controls (back to page 1 when the filters change). The API's `by_opponent` is sorted by name too.

## 2026-11-28 (strengths per character, combined win rates)
- Player Summary: the score on each "vs <player>" button is the games won-lost in the last set against them (the set record moves to the tooltip).
- Win rate stats: a **Head to head** table (sets and games won-lost per opponent, most recent first), following the All reviewed / Ranked only toggle and the character picker. API: `by_opponent` per character in `/players/{id}/winrates`.
- Badges: new `admin` flag, shown first as "Boss Hog" with a drawn pig face (.shog, the site admin).
- Player Summary: Strengths and weaknesses follows the character filter (its three windows per character, by the set's character). Publish adds `by_character` to `player_profile.habit_windows_json`.
- Player Behavioral Profile: one character filter drives the whole tab (archetype by result, spectra in won vs lost sets, spectra); Archetype by character removed; spectra in won vs lost sets sits under archetype by result, left of the spectra.
- Win rate stats: All characters shows one combined block (games summed across characters, win % recomputed) instead of one block per character; picking a character still shows its own.

## 2026-11-28 (player subpages)
- Player page split into three tabs: **Summary**, **Win rate stats** (the win-rate tables) and **Player Behavioral Profile** (archetype by result beside the spectra, a new archetype by character, and spectra in won vs lost sets with a character picker).
- Summary: one character filter at the top drives the record tiles, MR over time, Per game and the damage pie; a new **Win rate** tile (games, with sets under it); the summary paragraph is no longer shown; MR over time moves above Per game.
- Removed: the By character table, When they deviate and Archetype by set.
- Publish: `player_character` adds the per-character damage pie (`per_game.taken_share`) and won vs lost spectra on each axis.

## 2026-11-28 (recent opponents)
- Player profile: the head-to-head links next to "All N sets" show the opponents of the 5 most recent sets, newest first (one link per opponent), instead of 4 opponents ordered by set count.
- Player profile: the Per game tiles (throws, anti-airs, whiff-punish chances taken and the rest) and the character picker moved up, right under the summary paragraph.

## 2026-11-27 (anti-air rate, whiff punishes)
- Player profile, Per game: **Jump-ins anti-aired (when free)** and **Whiff-punish chances taken**, each with its count (also per character). Jump-ins taken while busy and whiffs recovering in under 15 frames aren't counted.
- MR bands: Defense adds the anti-air rate, the stopped rate (anti-air, parry or landing punish), and jump-ins that hit or were blocked while free per game; a new Neutral group has the whiff-punish rate and own whiffs punished.
- What winning players do: the anti-air rate, stopped rate and whiff-punish rate (share), jump-ins that hit while free and own whiffs punished (per game).
- Docs: mr-bands, player-profile and data-model pages.

## 2026-11-27 (lean tags)
- Archetypes page: Most common leans counts individual lean tags with their counts (top three), so the same style is counted together; hand-written leans are mapped onto the generated tags for common words (throws, anti-airs, raw Drive Rush). Its spectra table and What winning players do now label Space ("takes ground") and Cash-in ("cashes in").

## 2026-11-27 (archetype notes, About, observations)
- Archetypes page: notes rewritten for the recalibrated reads (ranked: Aggressive 38%, Balanced 32%, Fundamentalist 18%, Defensive 13%; Fundamentalist 75% of sets won, with the caveats), plus how a read is made.
- About: "Winner vs loser" adds Space (76%), Cash-in (68%) and the new Adaptability; new cards "Archetypes" and "What notable players do".
- Observations obs-0035 to obs-0039 (Space, Adaptability redefined, Cash-in, archetypes recalibrated, notable players), shipped in the snapshot. What winning players do picks up the new spectra from the data.

## 2026-11-27 (Cash-in spectrum, new Adaptability, "How to beat this player")
- New spectrum **Cash-in** (Speculative ↔ Cashes in): the share of Drive and super spent that went into combos that landed. Own labels and two profile tips. About now says ten spectra and describes the new Adaptability.
- **Adaptability** is the tools' new measure (did the opponent's best first-half weapon still work in the second half); scores moved for many sets.
- Profile: the "how to beat" card is titled **How to beat this player** and shows bullets: tips from the player's spectrum extremes, then up to five notes from their reviews, newest reviews first (they were the oldest five before). Stored as JSON in `how_to_beat`; older snapshots show the old paragraph. Review notes are split on semicolons only, so a point with a comma stays whole.
- Set page: Top highs also reads story items marked "Strength" (29 items from the 2026-11-27 Full reviews used it instead of "Worked well" and didn't show; the data is fixed too).

## 2026-11-27 (Space spectrum, recalibrated archetypes)
- New spectrum **Space** (Gives ground ↔ Takes ground): share of live time cornering the opponent minus share cornered, from the tools' corner time. Shown on profiles with its own labels (Gives ground ... Even ... Takes ground) and two "how to beat" tips; About now says nine spectra.
- Archetypes in the snapshot come from the tools' recalibrated generated reads: Aggressive 209, Balanced 187, Fundamentalist 90, Defensive 76 (was 309 / 202 / 14 / 25).

## 2026-11-27 (strengths and weaknesses by window)
- Player profile: Strengths and weaknesses has a switch: Last 10 sets (default), Last 7 days, All time, each with its record, date range and games, and the points as bullet lists instead of a paragraph.
- Snapshot schema 1.3: `player_profile.habit_windows_json` holds the three windows (habits ranked as before, and the derived leaks recomputed from each window's own per-game numbers). "Last 7 days" counts back from the publish date. The API reads 1.1+ snapshots; without the column the page shows all time only.

## 2026-11-27 (rank by best character, played order)
- Players list and profile header: the rank shown is the highest MR among each character's most recent rated set, not the most recent set overall (a player trying a new character, e.g. .shog's Mai at 1696, keeps their main's rank, Cammy 1762). Band label follows the same set.
- Sets within a day are ordered by their first game's time instead of the set key (replay IDs don't sort by time): the profile's latest rank, Archetype by set, the player's set list, head to head and the sets list. Moke's rank was 2038 (alphabetically last set) and is now 2136 (his actual last set).

## 2026-11-27 (jump-out correction)
- About: the stronger-player card no longer says Broski's throws beat wake-up jumps by timing. A held wake-up jump always beats a throw; jumping out is a read, and opponents stopped making it because Broski hit them when they did (obs-0031). Observations page doc updated to match.

## 2026-11-27 (player profile links)
- Player profile: "All N sets" and the "vs opponent (score)" head-to-head links are now outlined buttons with an arrow and a hover state, so they read as links to other pages.
- Archetype by set shows the 10 most recent sets (oldest first), with a note giving the total and a link to all sets; the chips get a hover outline.
- About: corner time in "What it measures", prediction accuracy recounted (72% of 223 graded sets), and the stronger-player card points to obs-0031 to obs-0033. README and page docs (profile, About, Observations) updated for flags, the new links and the timeline.

## 2026-11-27 (badge order)
- Player flags come back in a fixed order: country / group flags first, the notable star last (`flags_by_player`), so profiles and the Players list always show the flag, then the star.

## 2026-11-27 (country flag badges)
- `FlagBadge` shows country flags for the new `jp`, `kr`, `no`, `gb` and `us` player flags: a small SVG flag plus the country name, in a pill of the flag's colour (icon only in player lists). Flags are drawn as SVG because flag emoji show as letters on Windows. Korea's trigrams and the US stars are simplified.
- API labels for the new flags: Japan, South Korea, Norway, United Kingdom, United States.
- The component now keeps the countries in one table, so adding a country is one entry plus its drawing.

## 2026-11-26 (AZFGC badge, Archetypes set filter)
- New `FlagBadge` component. The `azfgc` flag shows a small Arizona state flag with "AZFGC" on profiles; `notable` shows "★ Notable player". The Players list shows the icons in compact form. API label for `azfgc`: "AZFGC".
- Archetypes: the Sets filter (Ranked by default, Other, All) like Stats by MR and Stats by Character, and `context` on `GET /api/v1/analysis/archetypes`. Notes rewritten from ranked sets.

## 2026-11-26 (notable players, excluded sets)
- **Notable players:** publish copies the tools' new `player_flags` table (optional). `GET /api/v1/players/{id}` and `/players` return `flags`. Profiles show a "★ Notable player" badge next to the name, and the Players list shows a star. The demo data flags player 1, with a test.
- **Excluded sets:** sets the tools mark `excluded` (e.g. `1v1me` betting matches that open with a ~30 s warm-up) are left out of the snapshot, together with every row tied to them (`drop_excluded` in publish). The three CFN Good custom-room sets of 23-24 Nov are excluded, so CFN Good, 801 Strider, NuckleDu and JBJB currently have no sets on the site.

## 2026-11-26 (MR chart by game)
- Player profile, MR over time: the x-axis is now the game number instead of the date. Every game gets the same width, dotted lines mark each new day, date labels sit at day starts, and hover shows "Game k of n". The date filters are unchanged.

## 2026-11-26 (ranked / other / all filter)
- Stats by MR and Stats by Character: new Sets filter (Ranked, Other, All), defaulting to Ranked. Other is casual, custom room, local, tournament and unknown sets, which are often training and can be lopsided. New `context` parameter on `GET /api/v1/analysis/mr-bands` and `GET /api/v1/matchups` (default `all`); shared `ContextFilter` component.
- Stats by MR notes rewritten from ranked sets. Among other changes, Balanced players at 1700-1799 win 37% of ranked sets, against 70% with custom rooms included.

## 2026-11-26 (Stats by MR, Stats by Character, Archetypes, reviewed date)
- **Stats by MR** (was "MR bands", phase 3 first version):
    - Band tables for button economy, Drive economy, offense / pressure / oki, defense, damage taken by lens, spectra and archetype mix.
    - Biggest differences between neighbouring bands.
    - Dated hand-written notes (`web/src/lib/mrBandsNotes.ts`).
    - A "without the site owner" toggle.
    - New `GET /api/v1/analysis/mr-bands`.
- **Bands revised:** Under Master, Below 1400, 1400-1599, 1600-1699, 1700-1799, 1800-1999, 2000+ (`publish/common.py`). 1600-1800 is split in two, and "Diamond and below" is relabelled "Under Master" (id unchanged).
- **Stats by Character** (was the "Characters" placeholder): character vs character game win rates with an MR band filter. `GET /api/v1/matchups?band=`; the per-pairing detail is still planned.
- **Archetypes** (was "Archetype matchups"):
    - Notes on each archetype and why players lean that way (`web/src/lib/archetypeNotes.ts`).
    - Summary per archetype, head to head, and spectra by archetype, all with the MR band filter.
    - `GET /api/v1/analysis/archetypes?band=`; the old path redirects.
- Shared `BandFilter` component.
- **Nav:** "Sets" removed (the set list stays at `/sets`, linked from the home page); new labels Stats by MR, Stats by Character, Archetypes.
- **Home page:** latest reviewed sets sorted by `sets.reviewed_at` (first review time, new in the tools; older sets backfilled from their ingest time), with Reviewed and Played columns. Older snapshots fall back to the played date.
- Tests for the new endpoints; docs for the three pages, the bands and the project plan.

## 2026-11-26 (win rates on player profiles)
- Player profile: new **Win rate** section, one block per character played. It has game win rate vs opponent MR in 100-point bands (only bands with games) and vs each opponent character, with an all-games / ranked-only toggle, a character picker for multi-character players, dimmed rows under 5 games and a bar against 50%. New `GET /api/v1/players/{id}/winrates` (`context=ranked`), with a test.
- Docs: player profile page doc describes the section and the endpoint.

## 2026-11-26 (A.K.I. character card)
- About page: new "Learning a character from a stronger player" card (Broski vs Zastorial, A.K.I.: throw loops, fireball Drive Rush follow-ups, wiki move names; obs-0026 to obs-0028), and the A.K.I. batch's prediction accuracy (21 of 32) in "How well the reviews predict".
- Docs: Observations page doc lists 28 notes; About page doc notes the new card.
- About page: prediction accuracy recounted from the snapshot's graded predictions (74% of 182; 81% Medium, 31 of 31 High) against the higher-MR player (67% of 100 sets with both MRs).

## 2026-11-25 (MR over time)
- Player profile: **MR over time** chart, one line per character, from reviewed ranked games (MR before the first game, then after each game), with presets (Last day, Last week, Last month, Last phase, 90 days, Year, All), a From / To range, a character picker, a hover crosshair and a table view. New `GET /api/v1/players/{id}/mr` (`date_from`, `date_to`, `character`). Per-game changes come from the tools' new `games.p1/p2_mr_change` (observed from the next game, or sfbuff's Elo formula, K = 16, for a set's last game); older snapshots fall back to the formula.
- Publish config: optional `phases` (`[{"name", "start"}]`), copied to `snapshot_meta.phases`, drives "Last phase" (Buckler doesn't expose the current phase).

## 2026-11-25
- About page: counts updated for 154 complete sets (throws, combo Drive Rush cancels, counter hits and punish counters with per-game numbers; resource use is higher for the winner in 86% of sets); new "Spend super before the round ends" habit card; prediction accuracy recounted (74% of 111 blind predictions vs 70% for the higher-MR player).
- Docs: Observations page doc lists 25 notes (obs-0023 revises obs-0016; obs-0024 a punished reversal comes back; obs-0025 rounds lost with super); traits and About page docs updated to 154 sets.

## 2026-11-24 (later)
- Traits: `/analysis/traits?view=all|others|me`. `others` leaves out sets with the configured player (settings `me`); `me` compares the configured player's won sets with their lost sets (unpaired, MR-weighted means, `won` / `lost` counts, `n_won` / `n_lost` per row). The Traits page has a switch for the three views.
- Set detail: each player gets `baseline` (the configured player's set against their own previous 7 days, from the tools' new `player_baseline` table); the set page shows it as "vs their last 7 days". Publish copies `player_baseline` when the source has it.
- Docs: analysis-methods.md explains the spectra pool without the configured player, the player weighting, the personal baseline and the three traits views.

## 2026-11-24
- Docs: Observations page doc lists 18 notes for 130 compared sets (obs-0018: predictions pick the winner but undersell the margin).
- Traits page doc: sf6-meta-description.md now lives in shotokan-sf6/meta-docs.

## 2026-11-23
- Docs: Observations page doc lists 17 notes (obs-0014 to obs-0017: button economy, the average game, blind MR-based predictions, lessons under pressure).
- Docs: analysis-methods.md gains a Damage section (white health, the 23 Nov rescore) and the prediction-vs-MR baseline; traits, observations and About page docs updated (122 sets, 13 notes, obs-0010 revises obs-0004, About differs from the dashboards' tab); data-sync.md and README explain `observations_dir` (relative to the config; none without it). `publish/publish.json` is gitignored.
- About page updated with what the data now shows (122 complete sets): damage counts cashed-in white health; Drive is judged by what it buys (burnouts alone don't separate winners); "Block first" replaced by "Don't get opened up on wake-up"; new "Throw, and cash in your hits" habit; Drive Reversal note; spectra list fixed (eight scores, temperament on defense and offense).
- About page: new "What the data says" section (winner vs loser signals, Arjun's white health, prediction accuracy vs the higher-MR baseline, Observations page).

## 2026-11-22
- Player overview by character: a By character table and a Character picker for spectra and per-game stats (snapshot schema 1.2 adds `player_character`, built from the source's new per-game `game_stats`; older snapshots still load).
- Moved to the shotokan-sf6 organization (was shogberg/SF6-SHOTOKAN-WEB): image is now ghcr.io/shotokan-sf6/web; links to shotokan-sf6/tools and shotokan-sf6/mods.
- Project plan: idea for a standalone self-serve analytics app (like lpp / sfbuff.site) fed by your own replays.
- Players page next to Sets: pick a player to open their overview, or filter the full list (`/api/v1/players`).
- What winning players do: winner vs loser of each set, stat by stat, MR-weighted, with what stands out and archetype win rates (`/api/v1/analysis/traits`).
- About SHOTOKAN page, matching the review dashboards' About tab.
- Navigation: Players and About added; "Winning traits" renamed "What winning players do".
- nginx example: HTTP/2 enabled with `http2 on;` (the `listen ... http2` form is deprecated from nginx 1.25.1, e.g. Amazon Linux 2023).

## 2026-11-21
- Navigation: the main links show as buttons, with the current page marked.

## 2026-11-20
- Unfinished sets have no winner: shown as – and left out of win/loss.

## 2026-11-19
- Set search: find any player's sets by name or CFN ID, 25 per page.
- Fixed missing spectra for Full and Tournament reviews.
- README: Docker install and run notes, including Docker Desktop on Windows.
- Container scripts keep LF line endings on Windows checkouts.
- API accepts any `tournament_<side>` review doc.
- Build phases 1-2: publish pipeline, API, player pages and Docker image.
- Design docs and planning decisions.
