# Analysis methods

How the derived numbers are defined. Everything here is computed at publish time.

## Situations (neutral, pokes, pressure, oki)
Definitions, the string rules and diagrams: [situations.md](situations.md) (2026-12-13).

## Fireballs (2026-12-13)
The tools read every projectile and object from the capture's projectile log (`shared_core_projectiles.py`): the move that threw it, how it ended (hit, blocked, parried, absorbed by Drive Impact or armor, clashed, jumped, whiffed, from the object's own contact frame; a parry that was a perfect parry is flagged from the contact code, checked against the game's own perfect-parry counter, 14 Dec 2026), the defender's first response from the throwing move's start and how early, the thrower's next action, who was hit first in the next 2 s and the net damage. Fireballs are objects that travel, told apart from placed or attached objects (Blanka-chan dolls, Luke's Flash Knuckle) and supers by a flight fit per character and move (`projectile_speeds.py`: distance at contact = offset + speed x frames). The Neutral group's fireball metrics (`fireball_*`, `fireball_faced_*` in `metric_defs`) count fireballs thrown while the defender was free, only from games whose capture had a projectile log; the perfect-parry rates (fireballs perfect parried, fireballs faced perfect parried, and the share of a player's fireball parries that were perfect) are among them. The raw `projectiles` table isn't in the snapshot (yet).

## MR bands
| Band | Rule |
|---|---|
| **Under Master** | Not yet Master (Rookie through Diamond). Ranked by league, no MR. One band (id `diamond_below`, labelled "Diamond and below" until 2026-11-26), labelled by league name only (e.g. "Platinum") where a league is shown. |
| **Below 1400** | Master, effective MR < 1400. |
| **1400-1599** | 1400 ≤ effective MR < 1600 |
| **1600-1699** | 1600 ≤ effective MR < 1700 *(split from 1600-1800 on 2026-11-26)* |
| **1700-1799** | 1700 ≤ effective MR < 1800 |
| **1800-1999** | 1800 ≤ effective MR < 2000 |
| **2000+** | effective MR ≥ 2000 |
| **MR unknown** | Master with no MR recorded (e.g. older opponents, local matches). Shown in lists, left out of band statistics. |

- A player's band is taken **per set**, from their MR at that set, not their current MR. A player who climbs counts in each band they played in.
- Local and casual matches (no rank data) are MR unknown unless the reviewer enters a rank.

### Japan MR adjustment
**Status: deferred.** No Japanese data is being imported for now, and players' region isn't recorded yet (it may be possible to read it from replays later). Until then every player is treated as non-JP. The rule below is kept so it's ready when JP data arrives.

Japanese MR is inflated relative to other regions. For banding and weighting:

`effective_mr = mr - 200` when `players.region = 'JP'`, else `effective_mr = mr`.

So a Japanese 2300 MR player is treated like a 2100 from another region. This is an approximation, and the page says so wherever effective MR is used. The raw MR is always shown next to it. If region is unknown, no adjustment is made.

## Weighting toward stronger players
> **Status: draft weights, pending review.** The values below are a starting point and will change.
Used **only in data processing**: the "what winning players do" traits, the archetype-matchup model, and the observations evidence. The interface shows the results, not the weights.

| Effective MR | Meaning | Weight |
|---|---|---|
| Diamond and below | developing | 0.5 |
| < 1600 | solid Master | 0.75 |
| 1600-1800 | strong | 1.0 |
| 1800-2000 | excellent player | 2.0 |
| 2000-2100 | true master of the game | 3.0 |
| 2100+ | top players, regional-level threats | 4.0 |
| MR unknown | | 0.75 (or excluded, configurable) |

Weights live in `snapshot_meta` so each snapshot records the weights it used. A trait's "weighted win rate" is Σ(weight × won) / Σ(weight) over player-sets.

## Player archetypes (v2, 2026-12-08)
A **set style** (the per-set read: Aggressive, Balanced, Defensive, Fundamentalist) describes one set. A **player archetype** describes a player on one character, from 10+ sets on it (computed by the tools' `player_archetype.py`, at every ingest):
1. Per pool (player + character, every non-excluded set): per-round behaviour: pressing on defense, reversal-timing presses, parries on defense, raw Drive Rush, pressure and combo Drive Rush cancels, throws, throw techs, counter hits, punish counters, anti-air rate (when free), perfect parries, Drive Reversals, Drive Impacts, OD specials other than fireballs, own whiffs, whiff-punish rate, decision presses, space (cornering minus cornered), fireballs, forward jumps, and the Risk tolerance raw value.
2. Each is measured against the character's own average over all its player-sets, and against the pool's **MR band** (below 1600 including leagues below Master, 1600-1799, 1800-1999, 2000+; the pool's median MR): the band's average gap from the character average is subtracted, shrunk toward 0 by n / (n + 10) pools so a thin band can't swing labels. Players below 1600 press more on defense, Drive Impact and whiff more and Drive Rush less than players on the same character above them; players at 2000+ jump and gamble less. Fireball volume stays absolute: zoning is partly the kit.
3. Standardised across every pool with 3+ sets, then scored against each archetype's signature (a weighted mean of signed z-scores). The best fit wins at 0.45+, else **Balanced**.
4. Signatures use only behaviours that repeat between halves of a player's sets (split-half r 0.45 or more; throw techs at 0.15 were dropped) and don't share them, so archetypes don't compete for the same players: Rushdown (buttons, raw Drive Rush, pressure and combo cancels) and Observer (the same, reversed); Counter-puncher (presses on defense, reversal-timing presses, punish counters, counter hits) and Wall (fewer presses on defense, more parries and perfect parries); Maniac (risky options x2, Drive Impacts x2, OD gambles, forward jumps); Footsies Enjoyer (few whiffs, anti-air rate, whiff punish rate x0.5); Space controller (space x2, Drive Reversals); Zoner (fireballs x2, anti-air rate x0.5); Grappler (throws) on characters with a command grab (Zangief, Manon, Lily, Alex, E. Honda), **Throw-heavy** on the rest.
5. The label is the winner across 100 bootstrap resamples of the pool's sets; a second archetype that wins at least a fifth of them is kept (`secondary`, shown "A / B"); `score` is the label's share of the resamples. Players often sit between two styles, and a single best fit flipped between random halves of a player's sets about 60% of the time; with "A / B", halves of 10+ sets agree (same label or within each other's pair) 61% of the time.
5a. Before 8 Dec 2026 (v1): 5+ sets, character average only, ten signatures that overlapped (Space controller and Grappler both ran on throws), a single best fit, and forward jumps were never counted (a move-name mismatch). Review: `work/archetypes-2026-12-08/findings.md` in the coaching folder.
A reviewer's call (`player_archetype_override`) replaces the computed archetype on the site; the computed one stays in `player_archetype.computed`.

## Set styles (v2, 2026-12-08)
Generated per set from pool percentiles (the tools' `archetype_calibrate.py`, configured player left out): **aggression** = mean percentile of pressing after blocking or on wake-up, Drive Rush pressure (raw counts half) and forward jumps against the character's average; **fundamentals** = mean percentile of few whiffs per decision press and anti-air rate. Aggressive = aggression in the top 30%; Defensive = bottom 30%; Fundamentalist = fundamentals in the top 30% with aggression between the 30th and 60th percentile; Balanced = the rest. Until 8 Dec 2026 Fundamentalist used counter hits and punish counters, which mostly record who won (Fundamentalist sets were won 69%, Defensive 20%), and was checked before Defensive, so low-aggression winners left Defensive.

## Archetype deviation (set styles)
Per player, across their sets:
- **Modal archetype**: the most common read (ties broken by most recent).
- **Deviation rate**: share of sets with a different archetype read. All reads count (Quick reviews are mostly Low confidence, so excluding them would leave too little); each set's read confidence is shown next to it.
- **Deviation direction**: which archetype they move to, and in what context. Context is split by:
  - result (win / loss);
  - the opponent's archetype;
  - character;
  - being behind (lost game 1, or down in games) vs ahead.
- **Archetype by result**: archetype mix and spectra means in **won sets vs lost sets**, with the difference highlighted when it's larger than the spread between sets.
- **Elasticity in practice**: combine the Adaptability spectrum with deviation. A player who deviates mostly *after losing game 1* is adjusting. One who deviates at random is unstable.

## Spectra over sets
- A player's score per axis = the rounded mean of per-set scores, with the range and number of sets shown.
- Per-set scores are percentile strata (20/40/60/80th percentile cut points) against every reviewed player-set **except the configured player's** (settings `me`), so the coached player is compared with everyone else instead of a pool that is largely their own games. Each other player counts equally: their sets share one weight, min(1, games / 10), so players with only a couple of short sets count less. The tools recalibrate them (`spectra_calibrate.py`) and store them in sf6.db (settings `spectra_cuts`); since 24 Nov 2026 the pool is 234 player-sets from 122 players (effective weight 47).
- **Personal baseline:** for the configured player only, each set is also compared with the median of their own sets in the previous 7 days (`player_baseline` table): the eight spectra (raw values, and the change on the 1-5 scale) and per-game stats (counter hits, throws, Drive Rush, decision presses, damage per decision press, wake-up and after-block choices). The set page shows it as "vs their last 7 days".

- **Movement spectra (2026-12-04):** Footwork rhythm (Stutter-stepper ↔ Glider), Direction (Advancer ↔ Retreater), Neutral posture (Crouched ↔ Upright), Gap-closing (Walks in ↔ Dashes / rushes in) and Escape (Holds ground ↔ Back-dasher), from neutral frames in the captures (tools `shared_core_movement.py`, counts in `beh_cache.json`; 15+ s of neutral needed). Press value (damage per decision press) was added the same day. Initiative now counts only the share of neutral exchanges a player starts.
- **Style labels (2026-12-04):** names for pairs of spectra when both scores lean clearly (1-2 or 4-5), computed on the fly from the scores (tools `spectra.style_labels`, site `web/src/lib/styleLabels.ts`; keep them in step). A set page shows the set's labels; a profile shows up to four from the rounded average scores. No label = Balanced with the strongest lean; Neutral posture 5 adds the tell "Rarely crouches". The definitions are on the Glossary page (`api/app/mcp_glossary.py`).

## Traits views
- **All sets:** winner vs loser of every decided set (paired within the set).
- **Everyone else:** the same, leaving out sets with the configured player.
- **You: wins vs losses:** the configured player's own stats in the sets they won against the sets they lost. Not paired (different opponents and days), so each side is the MR-weighted mean over its sets and there is no "higher in" share.

## Damage
- A hit's damage is the permanent life the victim lost: the drop in the recoverable-health cap over the combo. When a hit lands while the victim has white (recoverable) health, the white health it cashes in counts. Damage that only adds white health (a blocked Arjun string, a Drive Reversal) counts 0 until a later hit cashes it in.
- Every set with a capture was re-scored this way on 23 Nov 2026 (`tools/rescore_damage.py`); 11 video-only games keep the older count.

## Sample size and confidence
Every derived number carries `n`. Display rules:
- n < 3 sets: shown greyed, labelled "early read".
- 3-9: Medium.
- 10+: High (if the reads agree).
- Band and matchup cells with fewer than 5 player-sets show the count instead of a rate.

## Predictions
- Each set's pre-review prediction is shown with its grade (winner and score right or wrong, what it missed).
- Accuracy over time: a running hit rate by month and by review level, so it's visible whether predictions improve.
- Compare against a baseline: picking the higher-MR player. As of 23 Nov 2026, blind predictions picked the winner in 72% of 92 sets and the higher-MR player won 76% of the 83 sets where both MRs were known, so the pick alone doesn't beat MR yet.

## Archetype-vs-archetype predictions
Two sources, shown side by side:
1. **Observed:** set results when archetype A met archetype B (MR-weighted, with n).
2. **Model:** a prior from the skills' guidance (e.g. a patient Defensive player is favoured against an Aggressive player who burns out; Fundamentalist players struggle against heavy use of system mechanics), adjusted by the MR difference. The spectra pairings work the same way (e.g. Impulsive defense vs a frame-trap-heavy offense).

Where the two disagree with enough data, the observed result wins, and the disagreement becomes an observation.

## Special strengths (2026-12-09)
Move names come from the game's animation names, and the game reuses one animation for several strengths (every Cammy Cannon Spike plays the same "H" animation), so light / medium / heavy labels taken from names were often wrong or missing. Since 9 Dec 2026 the analyzer reads the strength from the capture's input log: the last button pressed in the 10 frames before the special starts (input bits 0x10 LP, 0x20 MP, 0x40 HP, 0x80 LK, 0x100 MK, 0x200 HK; low bits are screen directions, 0x1 up, 0x2 down, 0x4 left, 0x8 right). OD still comes from the 2-bar Drive drop. Every set was re-ingested, so move usage, combo routes, punish windows (block advantage now resolves for specials like "Hadoken (H)") and the lethal check use the pressed strength. Hand-written review text from before that date may still name the old strength. Modern-control inputs aren't verified yet.

## Lethal conversion (2026-11-30)
The tools build a combo route for every combo (the attacker's moves that hit, with **DR** for a 1-bar Drive Rush from a Drive Parry and **DRC** for a Drive Rush cancel, "DRC (burnout)" when it drains the gauge) and a per-character route library from every reviewed set (`tools/combos/<char>.json`: routes seen at least twice, with the Drive and super each needs, corner or midscreen, the farthest range it was landed from, and median damage per starter type). `lethal_check.py` then marks a combo a **lethal chance** when a library route with the same starter, position and range, within the Drive and super the attacker had (the last Drive Rush cancel may burn them out), typically does at least the opponent's remaining life, or when the combo killed. **Converted** = it killed. For a miss it stores the cheapest route that kills, with confidence `seen killing` (that route has killed in the database) or `likely`. Critical Art routes are offered only at 25% life or less, and a lone light, a lone cancelable 2MK, a lone fireball or a lone Drive Impact is never a miss (it can't be confirmed). Misses are split (`miss_kind`, 8 Dec 2026): a **missed confirm** is one other button that hit with nothing after it, a **wrong route** a combo that took a route that didn't kill (set_stats `lethal_missed_confirm`, `lethal_wrong_route`). Super routes (8 Dec 2026): super-ending routes rarely repeat exactly, so the library adds **composed** routes, each seen route plus a super the character has gone into from its last move 2+ times, with the super's added damage measured from combos with and without it; every analyzer super label (SA1-3, Critical Art / CA_HIT / CAA, Super Lv1 / Super 01 / Super LV3, "(level 2 super)") counts its bars. Shown on the set Offense page, Traits and MR bands; findings in obs-0048 and obs-0049.

## Burnouts (recount 2026-11-30)
A burnout still running when a game ends is counted (it used to be dropped), and a burnout spent on a combo that kills counts as a lethal burnout even when the combo ends in a super (the super's cinematic holds the victim in a non-hitstun state the old rule missed). The recount added 819 burnouts and moved 368 to lethal; obs-0047.
