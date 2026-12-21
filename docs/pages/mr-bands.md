# Stats by MR (`/analysis/mr-bands`)

How players differ by MR band. Named "MR bands" until 2026-11-26. Bands are defined in [analysis-methods.md](../analysis-methods.md): Under Master, Below 1400, 1400-1599, 1600-1699, 1700-1799, 1800-1999, 2000+. MR unknown player-sets are left out and counted.

**Unit:** a player-set (one player in one reviewed set), banded by their MR at that set. A cell is the band's mean over its player-sets; hovering shows the median and n. Bands under 15 player-sets are dimmed.

## Sections (built 2026-11-26)
- **What changes with MR:** hand-written notes on button economy, Drive economy, offense / pressure / oki, defense, spectra and archetypes. They're dated and come with the sample size; text in `web/src/lib/mrBandsNotes.ts`. Rewrite a note when the live tables stop matching it.
- **Biggest differences between neighbouring bands:** every measure and spectrum, change between adjacent bands (both with 15+ player-sets) in units of the measure's spread across all player-sets, top 12.
- **By band:** removed 2026-11-28; each table's column headers now show the band's player-sets (hover for players), and the note under Biggest differences gives the dimming threshold and the player-sets left out.
- **Oki strings and frame-aware defense (2026-12-13):** Offense rows for oki and pressure follow-ups that frame trap, have a gap, and frame traps that hit (tools `oki_strings`, `pressure_strings`); Defense rows for pressing after blocking a plus move (and getting hit doing it) and after a minus move (and winning); Offense row for missed lethals with the super unspent. Neutral rows for pokes that hit and pokes that got hit. Definitions: [situations.md](../situations.md).
- **Per round since 2026-12-10:** counts were per game before; labels and scaling now come from the metrics registry (`metric_defs`, see architecture.md).
- **Tables (bands as columns):**
  - Button economy: decision presses per round, damage per decision press, share of the set's decision presses, damage dealt per round.
  - Drive economy: raw / pressure / combo Drive Rushes, Drive Reversals and burnouts per round; Drive spent, OD, lost blocking and gained on block per round; super spent per round; lost rounds ending with 3 super bars. The round's loser is taken as the player who took its last hit, so time-outs can miss.
  - Offense, pressure and oki: throws, throw techs punished (shimmy punishes; per round and % when free, since 2026-12-12), whiffed throws punished, counter hits and punish counters per round; share of damage dealt in neutral, pressure, oki and punishes.
  - Defense: anti-airs, throw techs, own throw techs punished (since 2026-12-12) and perfect parries per round; hold-block and press rates after blocking and on wake-up; block punishes (windows punished, close range); jump-ins anti-aired and stopped when the player was free to anti-air (%), and jump-ins that hit or were blocked while free, per round (since 2026-11-27); damage taken per round.
  - Neutral (since 2026-11-27): whiff-punish chances converted (%) and own whiffs punished per round. Ground normals only since 2026-12-12 (whiffed throws and throw techs are counted apart, under offense and defense).
  - Offense (since 2026-11-30): lethal chances converted (%); 79-80% below 1800, 87% from 1800 up (obs-0048).
- **Charts** (2026-11-28): every band table has a **Low → high MR** column: a trend line of the row's band means from low MR to high (hollow markers: bands under the threshold; hover a marker for its value). Biggest differences has a bar per row from the middle (right is up, left is down, scaled to the biggest change shown).
- **Table of contents** (2026-11-28) on the left: Return to top, What changes with MR, Biggest differences, each table group, Damage taken, Spectra, Archetype mix.
- **Damage taken by lens:** share of damage taken by how it was taken. Until 2026-11-28 the analyzer only kept lenses for the reviewed (focus) player; it now keeps them for both, and older sets were backfilled from their captures (`tools/lens_backfill.py`), so every player-set with a capture counts.
- **Spectra (1-5)** and **archetype mix** (share and set win rate per archetype) per band. Archetype mix has a 100% stacked bar per band (fixed colour per archetype, with a legend; hover a segment for its share and set win rate) above the per-band tables (2026-11-28).
- A toggle leaves out the site owner (settings `me`), whose sets are most of the data.
- **Sets filter** (added 2026-11-26): Ranked (default), Other (casual, custom room, local, tournament, unknown) or All, on `player_set.context`. Custom room and casual sets are often training and can be lopsided, so the notes are written from ranked sets.

API: `GET /api/v1/analysis/mr-bands?view=all|others&context=ranked|other|all` (API default `all`; the page asks for `ranked`) returns `bands` (with player-set and player counts), `unknown_left_out`, `small`, `metrics`, `lenses`, `spectra` (each row: `key`, `label`, `group`, `bands` → `{mean, median, n}`), `archetypes` per band and `biggest_differences`. Computed per request from `player_set`, `set_stats` (only the counters it reads), `resources`, `hits` and `spectra`; cached per snapshot and warmed in the background for `view` all / others × `context` ranked / all after startup and each publish (2026-12-17; a cold call takes ~3 s on the live data, was 20+ s).

Still to do: quartiles, a two-band compare view, MR weighting inside a band, and the Japan adjustment once region data exists.
