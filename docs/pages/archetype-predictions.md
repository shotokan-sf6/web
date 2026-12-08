# Archetypes (`/analysis/archetypes`)

Renamed from "Archetype matchups" on 2026-11-26; `/analysis/archetype-predictions` redirects here.

## Player archetypes (2026-12-03)
- **Player archetypes** at the top: one card per archetype (what it looks like against the character's average, how to play against it). Text in `web/src/lib/archetypeNotes.ts` (`PLAYER_ARCH_NOTES`, dated).
- **Who is which:** per archetype, the number of players (player + character pools with 10+ sets; 5+ before 8 Dec 2026), their sets and set win rate, and every player with their character and set count (links to profiles; `*` marks a reviewer's call, the tooltip shows the computed archetype). Not affected by the set or MR filters (it always uses every set type).
- The four per-set reads below are now called **set styles**. The set style keeps the name **Fundamentalist** (Sean, 3 Dec 2026); **Footsies Enjoyer** is only the player archetype. Hand-written reads that say Footsies Enjoyer count as Fundamentalist.
- How player archetypes are computed: the tools' `player_archetype.py` (see `data-model.md`, `player_archetypes`). Design and evidence: `work/proposals/archetypes-v2.md` in the coaching folder.

## Built (2026-11-26)
- **The four archetypes:** hand-written notes on what each archetype looks like and why players lean that way (character kit, matchup, score, MR), plus general notes. Most common leans count individual lean tags (generated tags since 2026-11-27, plus hand-written leans mapped onto them for common synonyms), with counts. Text in `web/src/lib/archetypeNotes.ts`, dated; rewrite when the tables stop matching it. Rewritten 2026-11-27 after the generated reads were recalibrated against the pool (four reads instead of mostly Aggressive / Balanced; obs-0038).
- **Sets filter:** Ranked (default), Other or All. **MR filter:** All plus the Stats by MR bands; the band of the player whose archetype it is.
- **Summary per archetype:** share of reads, player-sets, players, set win rate, most common characters and leans.
- **Head to head:** set win rate of the row archetype against the column archetype (the filter applies to the row player).
- **Spectra by archetype:** mean of each spectrum.

**Layout (2026-11-28):** a table of contents on the left (Return to top, The four archetypes, By MR, Head to head, Spectra by archetype). Charts: share and set-win-rate bars in the summary table (win rate with a 50% line); the head-to-head grid is shaded green above 50% and red below, stronger further from 50% (cells under 5 sets unshaded); Spectra by archetype has a 1-5 strip per axis with a dot per archetype (fixed colours, legend above; faded under 5 player-sets).

API: `GET /api/v1/analysis/archetypes?band=&context=` returns `summary` (per set style), `matrix` and `player_sets`, plus `bands`; since 2026-12-03 also `player_archetypes` (per player archetype: `archetype`, `pools`, `sets`, `won`, `decided`, `win_pct`, `players` [{player_id, name, character, archetype, computed, secondary, sets, sets_won, sets_decided, evidence, override_reason}]), the same whatever the filters.

## Still planned: predictions

Predictions for the most common archetypes and spectra when they meet.
- **Archetype matrix:** rows and columns are Aggressive, Defensive, Fundamentalist and Balanced (and common leans). Each cell shows:
  - the model's predicted edge and why (one line, from the skills' guidance);
  - the observed MR-weighted win rate with n;
  - a flag when the two disagree.
- **Spectrum pairings:** selected axis-vs-axis pairs where one trait directly answers another, e.g.:
  - Impulsive defense vs Mindful offense (frame traps);
  - Spendthrift vs Conservative (burnouts);
  - Inelastic vs Elastic (adapting across games);
  - Proactive vs Reactive (walk-ins vs whiff punishes).
- **Most common matchups first:** sorted by how often the pairing actually occurs, so the top of the page covers what players face most.
- **Accuracy:** how often the model's matrix call matched real set results, over time.
