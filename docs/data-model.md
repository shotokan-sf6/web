# Data model

The site reads a **snapshot** database built from the local `sf6.db`. It has two layers:

1. **Source tables**, copied from `sf6.db` as they are (minus anything private).
2. **Derived tables**, computed at publish time for the views. The API mostly reads these.

## 1. Source tables (from sf6.db)

| Table | One row per | Key columns used by the site |
|---|---|---|
| `players` | player | `player_id`, `cfn_id`, `name`, `first_seen`, `last_seen` |
| `player_names` | name a player has used | for search and renamed players |
| `sets` | set | `set_key`, `played_date`, `ranked`, `format`, `review` (Quick / Full / Tournament), `focus_player_id`, `opp_player_id`, characters, games won, `winner_player_id`, `focus_mr_start`, `note` |
| `games` | game (replay) | `replay_id`, `set_key`, `game_no`, players and characters, control type, `p1_mr` / `p2_mr`, `p1_lp` / `p2_lp`, `p1_rank` / `p2_rank`, winner, round score |
| `hits` | damaging hit or combo | attacker, victim, damage, starter, hit kind, anti-air, situation, lens, Drive and super spent, knockdown |
| `events` | burnout, lethal burnout, perfect parry, throw tech, Drive Reversal | a burnout still running when the game ends is counted (2026-11-30); a burnout spent on a combo that kills (including one ending in a super) is a `lethal burnout`, not counted |
| `resources` | player per round | Drive and super spending, gains and losses; `drive_super_jump` since 2026-12-16 (C. Viper's High Jump, 1 bar each; it was in `drive_other` before, and her 1-bar follow-ups Tracer Combination, Knuckled Pursuit and Double Burn moved to `od_specials`) |
| `parries` | Drive Parry | cost, regained, what happened next |
| `timings` | after-block and wake-up action (2026-12-16: backdash `dash: BAS_DASH_B` with `recovery` / `throw_inv`, wake-up air options `air: <Character> <move>` with `air_delay`) | used for temperament and `defense_choices` |
| `set_stats` | player per set per metric | per-set counters (throws, techs, counter hits, after-block attacks, damage-taken shares, `lethal_chances` / `lethals_converted`, burnout events `bo_*` since 2026-12-16 (tools `burnout_events`, not in the snapshot), install tracking `inst_*` since 2026-12-16 (tools `install_activations`, not in the snapshot; only the six install characters' games), safe jumps on oki `sj_*` / `sjd_*` since 2026-12-16 (tools `knockdowns`, not in the snapshot), whiff-punish sweeps `wp_hits` / `wp_sweep` / `wp_slide`, 2MK Drive Rush cancels `drc_*` (class, combo / pressure / plain-block values) and C. Viper's `super_jump_cancels` / `super_jumps_raw` since 2026-12-16…) |
| `reads` | player per set | set style (column `archetype`: Aggressive, Balanced, Defensive, Fundamentalist; generated reads used Footsies Enjoyer on 2026-12-03 only, hand-written reads may still say it and count as Fundamentalist), lean, confidence, evidence, counter note |
| `spectra` | player per set per axis | score 1-5, label, evidence |
| `habits` | habit | kind (Strength / Leak / Pattern), area, seen, times, fix |
| `usage` | move per player per game | move counts (since 2026-12-16 'Drive Rush' also counts the bare DRIVE_RUSH action of Chun-Li and C. Viper, which read 0 before) |
| `lethal_chances` | combo where a route would have killed (schema 1.5, optional) | `hit_id`, attacker / victim, round and timer, starter, hit kind, victim's life, Drive and super before, position, `converted`, damage, `route_taken`, `lethal_route` and its typical damage, `confidence` (`seen killing` / `likely`), `lethal_route_oki` (2026-11-30: the advantage the lethal route usually leaves when it doesn't kill; optional column); written by the tools' `lethal_check.py` |
| `player_archetypes` | player per character, 10+ sets (v2 2026-12-08, optional) | `archetype` (Rushdown, Observer, Counter-puncher, Wall, Maniac, Footsies Enjoyer, Space controller, Zoner, Grappler, Throw-heavy, Balanced), `secondary` (the runner-up when it wins 20%+ of resamples, shown "A / B", or null), `score` (the label's share of 100 resamples), `sets`, `sets_won`, `sets_decided`, `scores` (JSON: every archetype's score on all the sets, plus `resamples`: each label's share), `evidence`, `computed_at`; rewritten by the tools' `player_archetype.py` at every ingest (behaviour measured against the character's and the MR band's average, scored against each archetype's signature) |
| `jump_ins`, `whiff_windows`, `punish_windows`, `corner_time` | jump-in / whiff-punish chance / block-punish window / player per round (shipped 2026-12-03, optional) | as the tools write them (analyzer + `shared_core_antiair.py`, `shared_core_whiffs.py`, punish windows, `corner_time.py`); copied for the MCP report tools; `jump_ins` has `context`, `context_gap`, `context_side` since 2026-12-15 (what came right before the jump; the MCP `anti_airs` `by_context`), and `jump_type` ('jump' / 'super jump') and `cancel_from` since 2026-12-16 (C. Viper's super jumps; a row with `cancel_from` is a super jump cancel out of that move, a combo or blockstring extension that the jump-in counters leave out); `punish_windows` has, since 2026-12-16, `attacker_char` / `defender_char` (whose move), `adv` on punished windows too (`adv_src` `recovery` / `margin`), `reach_dist` (JSON, per-frame distance), the punish combo (`punish_hit_id`, `punish_starter`, `punish_damage`) and the starter verdict (`adv_used`, `adv_band`, `best_starter`, `best_route`, `best_damage`, `best_meterless_starter`, `best_meterless_damage`, `used_damage`, `damage_gap`, `starter_verdict` optimal / suboptimal / unknown, `verdict_note`) |
| `combo_routes` | combo (optional) | route, Drive and super before, victim life before / after, killed, carry, side switch; **summarised at publish** into `combo_route_summary` and the raw rows dropped |
| `press_outcomes` | decision press (2026-12-03, optional) | situation (`ctx`), move, opponent's state, distance, outcome, net damage, `install` (2026-12-16: 1 when the player's install was running); written by the tools' `capture_extras.py` from the captures; **summarised at publish** into `press_summary` and the raw rows dropped |
| `pokes`, `oki_strings`, `pressure_strings` | neutral ground normal / oki string press / pressure string press (2026-12-13, optional) | as the tools write them (`shared_core_turns.py`); `install` (2026-12-16): 1 when the attacker's install was running (strings: one value per string, from its start), 0 otherwise, NULL when the capture wasn't read; `oki_strings` (tools T-167, 2026-12-21): `kind` `first press` (was `meaty`) for the string's first real press, which alone carries `wake_active` (its first active frame minus the defender's first free frame) and `meaty` (1 / 0; NULL for throws and unknown startup); strings whose first press was active more than 12 frames after the wake-up aren't oki |
| `fireball_rushes` | raw Drive Rush (2026-12-03, optional) | whether it came behind a fireball (`kind` fdr / raw), fireball and its state, contact, follow-up, mixup, damage dealt / taken, Drive spent, round won; `capture_extras.py` (from `full_review_fireball_drive_rush.py`) |
| `player_archetype_override` | player per character (optional) | the reviewer's call: `archetype`, `reason`, `added`; set with `player_archetype.py --override`, never touched by a run |
| `review_docs` | set and dataset | JSON for Full and Tournament reviews: story, gameplan, prediction, fixes, training, tournament audit |
| `capture_queue` | replay queued to be recorded (2026-12-15, optional) | `replay_id`, `list` (the IDs file it came from), `pos` (record order in the list), `player` (whose battle log), `uploaded_at` (Buckler), `battle_type`, `priority` (lower = sooner), `status` (wanted / recorded / failed / expired / dropped), `attempts`, `added_at`, `updated_at`; the tools' `cli.py wanted`. Copied by a **column allowlist** (`publish.py` `SOURCE_ONLY`; `validate()` refuses any other column), so `note` (the IDs-file comment: opponents' names) and `last_error` (the recorder's log line) never reach the snapshot. Lists for local-only coaching material are left out (`QUEUE_PRIVATE_LISTS` + config `capture_queue_private`); a queued replay that is already a game is marked `recorded`; an anonymized build numbers the lists ("List 01") and drops `player`. Read by the MCP tool `capture_queue` only |

Excluded from the snapshot: local file paths (`games.capture_file`), dashboard links, the capture queue's IDs-file comments and recorder errors, and anything you mark private.

## 2. New fields needed upstream (in the tools repo)

| Field | Where | Why |
|---|---|---|
| `players.region` (e.g. JP, NA, EU, ASIA, other) | players | Japan MR adjustment. **Deferred:** no JP data is imported for now. Later, possibly read from replays. Until then: unknown, treated as non-JP. |
| `players.alias_public` | players | Optional stable alias if a public snapshot is ever made. |
| Opponent MR / league per set | `games.p*_mr`, `p*_rank` | Capture v3.3 saves both players' MR and LP from the replay info. Older sets only have the focus player's MR (`sets.focus_mr_start`); those opponents stay **MR unknown** and are left out of band stats. |
| `sets.event` / `sets.context` | sets | Ranked, casual, local, tournament. `ranked` and `note` cover this loosely today; a clean enum makes filters reliable. |
| `predictions` as a table | new | Today predictions live in `review_docs` (dataset `prediction`). A proper table (set, player, predicted winner/score/archetype, confidence, written_at, graded outcome) makes accuracy tracking easy. |
| `observations` | new | Dated notes for the Observations page (see below). |
| `reports` | new (1.4) | Standalone HTML reports from the publish config's `reports_dir` (see below). |
| `manual_*` | new (1.9) | The manual's versions from the publish config's `manual_dir`, the tools' manual store (see below). |

## 3. Derived tables (built at publish)

### Player
- **`style_labels`** (schema 1.10, 2026-12-17, T-75): copied from the tools (`spectra.store`): one row per set, player and style label (`label`, `pair`, `strength`, `tell`, `profile` = may be counted on a profile, `rank`). The set page shows them; `derive/player_character.py` counts them per character for the profile line.
- **`player_character.profile_line_json`** (schema 1.10, 2026-12-17, T-75): `common.profile_line()` over the player's sets on that character: `traits` (the 2-3 kept-visible spectra furthest from 3, mean at least 0.75 away: `axis`, `mean`, `end`, `word`), `tell` (Neutral posture mean 4.5+), `labels` (style labels that held in more than half of the sets: `label`, `pair`, `n`, `of`), `text`, `sets`; NULL under 10 sets. The spectra in `spectra_json` are the 14 kept-visible ones since 2026-12-17 (`common.PROFILE_AXES`); Space and Drive spending stay in the per-set `spectra` table only.
- **`player_character`** (schema 1.2): one row per player per character: sets (since 2026-12-19, T-152: every set with a game on that character, from `games`, so a mid-set switch counts the set on both characters; `common.chars_played`) and games won-lost, per-game stats (from the source's `game_stats`, or whole-set stats for older sets) and spectra on that character. Since 2026-11-28 `per_game_json.taken_share` holds the damage-taken pie on that character (`[[lens, pct], ...]`, top 5 plus Other) and each axis in `spectra_json` carries `mean_win`, `n_win`, `mean_loss`, `n_loss` and `sd_all` (won vs lost sets on that character). Since 2026-12-10 each axis also carries `lo`, `hi` (range across sets), `per_set` and the latest set's `evidence`, like `player_profile.spectra_json`.
- **`player_archetype`** (schema 1.6, 2026-12-03): one row per player per character with 10+ sets (5+ before 2026-12-08), from the source's `player_archetypes` with the reviewer's call applied: `archetype` (what the site shows), `computed` (what the numbers said), `secondary` (null when overridden), `score`, `sets`, `sets_won`, `sets_decided`, `evidence`, `override_reason`, `computed_at`. Empty when the source has no `player_archetypes`.
- **`frame_data`**, **`frame_data_alias`**, **`combo_library`** (schema 1.8, derive/reference.py): from the tools' `frame_data/` and `combos/<char>.json` (the lethal check's route library), via the publish config's `frame_data_dir` and `combo_library_dir`. Since schema 1.11 (2026-12-17, T-118) `frame_data` holds SHOTOKAN's own values only, one row per character and `move` (the input for normals, the analyzer label for specials and supers): `startup` / `startup_n` (measured: the 10th percentile of the first-hit frame of the combos the move opened, from `startup_measured.json`), `reach_p90` / `reach_max` / `reach_n` and `reach_vs_move_p90` / `_max` / `_n` (contact distances measured from the captures, capture units), `cancel_followed` / `cancel_cancelled` (combo routes), `poke_class` (hand mark) and `source`. The tools' files also hold the SuperCombo wiki's block advantage, startup / active / recovery, hit advantage and stand notes and FAT's invincibility notes; those stay internal and never reach the snapshot (the wiki shows no content licence; we respect people's work). Before 1.11 the table had `input`, `block_adv`, `startup`, `active`, `recovery` (wiki) and `reach_min` / `reach_max` / `reach_n`; the API doesn't serve that older table. `frame_data_alias` is the analyzer label → input mapping (ours).
- **`move_list`**, **`move_frames`**, **`move_frames_meta`** (schema 1.12, 2026-12-17, T-114; derive/reference.py): SHOTOKAN's move property reference from the tools' `frame_data/move_frames.json` (measured from the captures, keyed by the game's action id). `move_list`: one row per character and `move_id` on the character's newest patch (`patch`, `input`, `label`, `kind`, `strength` L / M / H / OD, `starts`, `modern_share`, `variant_of`, `changed_in`, `ord`). `move_frames`: one row per move and measured `field` (`value`, `n`, `agree`, `lo` / `hi`, `few`, `carried_from`, `changed_in`, `was`, `new_value` / `new_n`); a value carried from an older patch is stored once with `carried_from` set, so the older patch's rows aren't copied (about 2.9 MB for 32 characters on 2026-12-17, against 5.7 MB with both patches). Reach stays in capture units (the API gives squares). Fields the tools' publish gate withheld never reach the snapshot. `move_frames_meta`: JSON `built`, `patches`, `thresholds`, `fields`, `not_measured`, `gate`, `source`. Schema 1.13 (2026-12-18, T-128): `move_frames.varies` ('height' for air normals and dive kicks, shown as the range `lo` / `hi` with the typical value; 'spacing' for specials whose advantage follows the distance, with the typical value and the best case in `hi`); `block_adv` / `hit_adv` are the normal value (a clean hit on the first active frame, no range); `total` / `recovery` are on contact with `total_whiff` / `recovery_whiff` beside them, and `active` / `recovery` are measured for ground normals; `move_frames_meta` adds `formula` (counter hit +2, punish counter +4 on hit, Drive Rush +4, they add up). The tools never export the measured counter-hit / punish-counter / Drive Rush / vs-burnout values, the hit effects or the best meaty values (internal), and derive/reference.py drops them if an older export has them. T-130 (2026-12-18, no schema change): `damage` is the normal damage only; `move_frames_meta` adds `damage_formula` (counter hit and punish counter do 1.2 times; on most multi-hit moves the first hit only), and `damage_ch` / `damage_pc` / `drive_damage_pc` are internal like the advantage states (dropped by derive/reference.py from an older export, its `fields` and `gate` lists included, and by the API from an older snapshot).
- **`combo_route_summary`** (schema 1.7): per set, player, character and route: `n`, `kills`, `damage`, `drive_before`, `super_before`, `carry`, `side_switches` (sums).
- **`press_summary`** (schema 1.7): per set, player, character, `ctx`, `move` and `outcome`: `n` and summed `damage`; throw presses on wake-up or after blocking are `Throw tech`.
- **`player_profile`**: one row per player.
  - Modal set style (`archetype`), lean and confidence.
  - Spectra means and spread per axis.
  - Record in sets and games, characters played.
  - Per-game rates (throws, techs, anti-airs, counter hits, raw Drive Rushes, burnouts, after-block and wake-up attack %), plus the anti-air rate (`jump_ins_anti_aired` / `jump_ins_free`) and whiff-punish rate (`whiff_punishes` / `whiff_chances`) from set_stats, and since 2026-11-30 `lethal_pct` / `lethal_chances` / `lethals_converted` from `lethal_chances` (by the attacker's character in each game, so per-character rows split a character swap).
  - Top strengths and leaks (as `profiles_from_db.py` builds them today); schema 1.3 adds `habit_windows_json` with the same over the last 10 sets, the last 7 days and all time; since 2026-11-28 its `by_character` key holds those windows per character (players with more than one).
  - `per_game_json.windows` (2026-11-28): the per-game numbers and damage pie over `recent10` (last 10 sets) and `last7` (the 7 days before the publish); `player_character.per_game_json.windows` has the same per character.
  - `per_game_json.taken_share` (2026-11-28): damage taken by situation for the profile's pie, top 5 lenses plus Other, scaled to 100% ("Unclear / super" left out).
  - `summary`: a generated paragraph (archetype, lean, opponents, extreme spectra); kept in the API, not shown on the page since 2026-11-28.
  - MR band at their latest set.
- **`player_archetype_history`**: one row per player per set.
  - The archetype read, result, MR band, opponent's archetype, character.
  - Whether it's a **deviation** from their modal archetype.
- **`player_set`**: one row per player per set (built). The base for every player view: MR / league at the time, band, weight, archetype read, opponent's read, result, lost game 1, deviation flag. `character` / `opp_character` are the set's characters (since tools T-152, 2026-12-19: the one each player played most, ties to the first); the MR is from the player's first game on that character (MR is per character).
- **`player_spectra_by_result`** and **`player_deviation`** (built): spectra means in won vs lost sets, and deviations by context.
- **`player_archetype_summary`**: one row per player per archetype.
  - Sets, wins and losses, win rate.
  - Spectra means **in wins vs losses**.
  - Most common deviation direction (e.g. "Balanced → Aggressive when behind").

### Sets
- **`set_summary`**: one row per set.
  - Everything the set list needs in one row: players, characters, MR / league at the time, result, game scores, review level.
  - Prediction headline and its grade.
  - Archetype of each side.

### Head to head
- Computed by the API from `player_set`, `set_summary` and `set_stats` (cheap at this size), rather than stored. Moves to an `h2h_summary` table if it gets slow.
- Planned **`h2h_summary`**: one row per ordered pair of players.
  - Sets and record, first and last meeting.
  - Each side's archetype in this pairing vs overall.
  - Biggest stat deltas (e.g. "jon presses after blocking 10.7× a game vs shog, 4.8× in general").

### Analysis
- **`mr_band_stats`**: one row per band per metric.
  - Mean, median, p25 / p75 and n players for: per-game rates, spectra, archetype mix, Drive economy, damage-taken lenses.
- **`trait_success`**: one row per spectrum axis per score (and per archetype).
  - Set win rate, **MR-weighted** win rate, n.
  - Mean MR of players at that score.
- **`archetype_matchups`**: one row per (archetype A, archetype B), and per (axis A score, axis B score) for selected axis pairs.
  - Observed sets, A's win rate, MR-adjusted expectation.
  - Model prediction with its basis, confidence.
- **`matchup_char`** *(phase 4, placeholder)*: one row per character pair.
  - Games, win rate, damage-taken lenses, common starters, punish rates.

### Meta
- **`snapshot_meta`**: `snapshot_id`, `built_at`, tool versions (analyzer, spectra, profile builder), band definitions, weights.
- **`observations`**: `obs_id`, `written_at`, `topic` (winning / struggling / model change / other), `title`, `body` (markdown), `evidence` (links to sets or players), `supersedes` (an earlier observation it revises).
- **`reports`** (schema 1.4): `report_id` (the URL id), `written_at`, `title`, `summary`, `players_json` (`[{name, player_id or null}]`), `html` (the whole self-contained page). Loaded by `publish/derive/reports.py`; see `docs/pages/reports.md`.
- **`manual_versions`**, **`manual_blobs`**, **`manual_timeline`** (schema 1.9, 2026-12-15): the manual (`/manual`), copied whole from the tools' manual store by `publish/derive/manual.py` (config `manual_dir`; empty without one). `manual_versions`: `date` (one version a day at most), `note`, `milestone`, `files_json` (`{path: sha256}`), `changed_json` (`{added, modified, removed}` against the version before), `updated_at`. `manual_blobs`: `sha` (sha256 of the text), `body` (the text, gzipped), stored once and shared by every version with that content. `manual_timeline`: `date`, `repo` (web / tools / claude-brain), `version` (the plugin's version, else empty), `title`, `body` (markdown): the repos' CHANGELOG entries. The texts arrive anonymized and leak-checked; `validate()` checks every hash and refuses CFN-like numbers or drive paths. See `docs/pages/manual.md`.

- **`metric_defs`** (2026-12-10): the tools' metrics registry, copied from sf6.db: `key`, `label`, `grp`, `kind` (count / rate / ratio / share / base / value), `num`, `den`, `per`, `better`, `meaning`, `since`, `aliases`. Read through `api/app/metrics.py`.
- **`schema_tables`** (2026-12-10): every sf6.db table with its layer (meta, identity, record, review, facts, aggregates), writer, rebuild source and description.

## Keys and identity
- Players are keyed by `player_id` (local) and, when known, `cfn_id`. Local matches (no CFN) use the name given at review time. A later merge tool can link a local name to a CFN ID.
- Set keys are the joined replay IDs, as today (`JSHO2G1_JSHO2G2_JSHO2G3` for local captures).
- Characters use the game's character IDs plus display names from `char_names.json`.
