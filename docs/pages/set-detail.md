# Set detail (`/sets/{set_key}`)

Replaces the per-review dashboard.

## Tabs (2026-11-28)
A shared header (`SetHeader`: date and context line, players, score, winner, score after each game, MR or league, head-to-head link) and six tabs: **Summary** (`/sets/{key}`), **Gameplans and Habits** (`/gameplans`), **Button Economy** (`/buttons`), **Drive efficiency** (`/drive`), **Neutral / Footsies** (`/neutral`) and **Offense / Defense** (`/offense`). Every tab has a table of contents on the left (`TocLayout`). The four stat tabs compare the two players side by side (`Versus`: both values and a split bar, player colours as on the spectra radar) with stacked-bar breakdowns (`StackBar`); they read `players[].stats` (set_stats), `hits`, `events` and `resources` from the same `GET /sets/{key}`, via `web/src/lib/setStats.ts`. Sets reviewed before a measure existed show a note instead of an empty table.

### Summary
1. **Prediction** (if one was written before review): the grade chip, predicted and actual, path, **what happened as bullet points** (one per sentence) and lessons.
2. **Story of the set** (Full / Tournament): top highs and lows, and all findings by category.
3. **Players:** a **spectra radar** of both players for this set (10 axes, 1-5, one outline per player; hover for scores), with "Show the spectra breakdown" opening the spectrum bars; then a card per player: archetype read and counter note, KPIs, Drive spent / lost / gained, damage taken by situation, this set against their recent sets, and a link to their gameplan and habits.
4. **Tournament review** (Tournament): decision audit and each player's side.
5. **Fixes and drills.**
6. **Every hit:** filterable table.
7. **Games** (at the bottom): each game's replay ID, round score and round winners, summary and turning point.

### Gameplans and Habits
Each player's gameplan (plan, adjustments, what worked, what would have been better), then each player's habits in this set, strengths first, then leaks and patterns (where seen, how often, the fix).

### Button Economy
Decision presses (count, share of the set's, per round), all presses per game, damage dealt and damage per decision press; then the top 8 starters by damage for each player, with bars.

### Drive efficiency
Drive spent by type (stacked: Drive Rush, Parry, Impact, Reversal, OD, other); per-round Drive economy (spent, lost blocking, lost getting hit, gained), burnouts (and burnouts into a kill, not counted as burnouts), perfect parries; Drive Rush by class (raw, pressure, combo, whiffed cancels); super (bars spent, supers used, lost rounds ending with 3 bars unused); damage dealt and damage per bar of Drive.

### Neutral / Footsies
Whiff punishing (chances, taken, rate, own whiffs and how many were punished); jump-ins faced (free, anti-aired and stopped rates, hit and blocked while free, opened up, taken while busy) and anti-airs landed; space (time cornering and cornered, times pushed in); the starters that won neutral; damage taken by lens as a pie per player (only the reviewed player has lenses).

### Offense / Defense
Damage dealt by situation (stacked); throws, counter hits, punish counters, pressure Drive Rush cancels; close and mid-range punish windows and how many were punished; what each player did first after blocking and on wake-up (stacked shares: attacked, held block, jumped, parried, other); attack-first rates, throw techs, perfect parries, Drive Reversals; damage taken by situation (stacked, in the attacker's terms).

Quick reviews show what they have (numbers, computed reads) and hide the written sections.
