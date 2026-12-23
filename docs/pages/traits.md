# What winning players do (`/analysis/traits`)

**Built (2026-11-22), first version:** the winner and loser of each set compared stat by stat (counts per round, defensive rates, damage taken by situation, spectra), each set weighted by its players' MR weight (since 2026-12-22, T-181, each side pooled the registry's way with those weights: sum(w x num) / sum(w x den), metrics by key from `metric_defs`; before it a weighted mean of per-set values), with "winner higher in X% of sets" (ties left out) and the archetype win rates. A "What stands out" list shows stats where the winner was higher or lower in at least 62% of 20+ sets. API: `GET /api/v1/analysis/traits` (`api/app/queries/traits.py`). Every number is computed from the live snapshot, so the page updates with each publish; it has no hard-coded figures. As of 25 Nov 2026 it compares 154 sets. Damage in the snapshot counts white (recoverable) health a hit cashes in, since the tools' 23 Nov rescore. The plan below is the full version.

An overview of the archetypes and spectra that go with winning, **weighted toward higher-MR players** (weights in [analysis-methods.md](../analysis-methods.md); the page explains the weighting in one line but doesn't expose it as a control).
- **Archetypes:** weighted set win rate per archetype and lean, with n; how often each archetype appears in each band.
- **Spectra:** for each axis, weighted win rate by score (1-5) and the score range most common among 1800+ players.
- **Combinations:** the most and least successful spectrum combinations with enough data (e.g. Elastic + Steady).
- **Profile of a consistent winner:** a written summary (from sf6-meta-description.md in the shotokan-sf6/meta-docs repo), with the current numbers next to each claim so it can be checked.

## 2026-12-17
- The API caches the result per snapshot and warms all three views in the background after startup and each publish; it reads only the `set_stats` counters it uses (a cold call ~1.5 s on the live data, was 6-17 s).

## 2026-12-10
- Counts are **per round** (were per game), from the stored `rounds` counter; stat labels come from the metrics registry (`metric_defs`). The unit column reads "per round".

## 2026-12-03
- The Archetypes table is now **Set styles** (Fundamentalist; Footsies Enjoyer is the player archetype), with a line linking to player archetypes on the Archetypes page.
- The footnote says Composure and Adaptability describe the set more than the player (5-6% of their spread is between players, against 20-35% for the other spectra).

## Layout (2026-11-28)
- **Table of contents** on the left: Return to top, What stands out, each stat group (Offense, Defense, Drive, Neutral, Damage taken, Spectra) and Archetypes; the wins-vs-losses view lists only its groups.
- **Charts:** each stat row has a bar from the 50% line showing how often the winner was higher (bold stat names are the clear differences under What stands out); in the wins-vs-losses view the bar is the difference relative to the larger side (right: higher in wins). The Archetypes table has a bar of the MR-weighted set win rate with a 50% line.
- A dated note under What stands out names the newest measures (anti-air rate when free, whiff-punish chances converted, own whiffs punished) and links obs-0040. Since 2026-11-30 the Offense group also lists **Lethal chances converted** (`lethals_converted` / `lethal_chances`, obs-0048).
