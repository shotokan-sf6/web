# Set detail (`/sets/{set_key}`)

Replaces the per-review dashboard.

## Tabs (2026-11-28)
A shared header (`SetHeader`: date and context line, players, score, winner, score after each game, MR or league, head-to-head link) and six tabs: **Summary** (`/sets/{key}`), **Gameplans and Habits** (`/gameplans`), **Fixes and Drills** (`/fixes`), **Button Economy** (`/buttons`), **Drive efficiency** (`/drive`), **Neutral / Footsies** (`/neutral`) and **Offense / Defense** (`/offense`). Every tab has a table of contents on the left (`TocLayout`). The four stat tabs compare the two players side by side (`Versus`: both values and a split bar, player colours as on the spectra radar) with stacked-bar breakdowns (`StackBar`); they read `players[].stats` (set_stats), `hits`, `events` and `resources` from the same `GET /sets/{key}`, via `web/src/lib/setStats.ts`. Sets reviewed before a measure existed show a note instead of an empty table.

**Game filter** (the four stat tabs, 2026-11-28): a sticky dropdown, **All games** (counts shown as per-game averages; rates and per-round numbers cover the whole set) or one game (`?game=<replay ID>`, kept on the stat tabs' links). One game uses that game's `game_stats` (returned per player as `game_stats: {replay_id: {metric: value}}` by `GET /sets/{key}`) and only its hits, events and Drive rounds (`scope()` in `setStats.ts`); sets ingested before game_stats existed show a note that their stat rows are empty for one game.

**A mid-set character switch** (2026-12-19, tools T-152): the set's character is the one each player played most games on, ties to the one played first (the tools' `sets.focus_char` / `opp_char`; `games` keeps every game's own). The header, the Summary's player table, Gameplans and Practise show the switch, e.g. **Elena (G1 Chun-Li)** (`charLabel()` in `setStats.ts`, from `games[].p1_char` / `p2_char`); on the stat tabs `scope()` gives each player that label on All games and the game's own character on one game.

### Summary
1. **Prediction** (if one was written before review): the grade chip, predicted and actual, path, **what happened as bullet points** (one per sentence) and lessons.
2. **Story of the set** (Full / Tournament): top highs and lows, and all findings by category.
3. **Players:** each player's **style labels** for the set (since 2026-12-17 as the tools stored them, table `style_labels`; older snapshots compute them from the scores) and the set's **spectra** side by side (all 16 since 2026-12-17: the 14 kept-visible ones plus the internal Space and Drive spending, whose Cash-in qualifier, like Button economy's Press value, shows in the label, e.g. "Spends, mostly into combos that land"), with "What each score is based on" opening the spectrum bars; then a card per player: archetype read and counter note, KPIs, Drive spent / lost / gained, damage taken by situation, this set against their recent sets, and a link to their gameplan and habits.
4. **Tournament review** (Tournament): decision audit and each player's side.
5. **Games:** each game's replay ID, round score and round winners, summary and turning point.
6. **Every hit** (at the bottom): filterable table.

### Fixes and Drills (2026-11-28)
The review's fixes (what to change, the drill, why; moved off Summary) and the training plan (blocks with their focus, drills and minutes, and the total).

### Gameplans and Habits
Each player's gameplan (plan, adjustments, what worked, what would have been better), then each player's habits in this set, strengths first, then leaks and patterns (where seen, how often, the fix).

### Button Economy
Decision presses (count, share of the set's, per round), all presses per game, damage dealt and damage per decision press; then the top 8 starters by damage for each player, with bars.

### Drive efficiency
Drive spent by type (stacked: Drive Rush, Parry, Impact, Reversal, OD, other); per-round Drive economy (spent, lost blocking, lost getting hit, gained), burnouts (and burnouts into a kill, not counted as burnouts; since 2026-11-30 a burnout still running at the end of a game counts, and a kill that ends in a super is a lethal burnout), perfect parries; Drive Rush by class (raw, pressure, combo, whiffed cancels); super (bars spent, supers used and how many were Level 3 / Critical Art, counted from each round's `resources.supers` list, lost rounds ending with 3 bars unused); damage dealt and damage per bar of Drive.

### Neutral / Footsies
**Pokes**, **Lights in neutral** and **Cancellable normals** (2026-12-13, the first three sections, one per `pokes.class`; one full-width card per player, the table scrolls inside it, and phones drop the Presses, Whiff and Usual follow-up columns): per player, pokes and net damage per poke, then a table per button (pokes, range in squares, hit / got hit / whiff shares, net damage per poke over the next 2 s, the usual follow-up, named by the move pressed next, e.g. 5HK or Drive Rush, else walk back / throw / jump), from the snapshot's `pokes`; plus pokes that hit / got hit / whiffed side by side. Definitions: `docs/situations.md`.
In this order (2026-11-28): the starters that won neutral; damage taken by lens as a pie per player (both players since 2026-11-28; the analyzer used to keep lenses only for the reviewed player, and `tools/lens_backfill.py` filled them in for older sets); jump-ins faced (free, anti-aired and stopped rates, hit and blocked while free, opened up, taken while busy) and anti-airs landed; space (time cornering the opponent as a share of live time and in seconds, and how many times each player cornered the opponent); whiff punishing: **reactable whiff-punish chances** (the opponent whiffed with 15+ frames of recovery, in reach, while this player was free), **reactable chances converted** and the conversion rate; **opponent whiffs (<15f recovery)**: too quick to react to reliably, but in range of this player's normals (set_stats `whiff_short_chances`, 2026-11-28) and the share **converted** (`whiff_short_punishes`), which can only come from spacing traps or buttons already pressed.

### Offense / Defense
**Pressure and oki strings** (2026-12-13, after Offense): for pressure and oki separately, strings, follow-ups that frame trap or stay in blockstun, follow-ups with a gap, follow-up throws and net damage per string side by side, and each player's most common strings written press by press (frame kills marked), from `pressure_strings` and `oki_strings`. Both tables and `pokes` come with `GET /sets/{key}` and follow the game filter.

**Structure and conditioning** (2026-12-13, under the strings; anchor `#structure`): each player's pressure and oki mix in the first third of the set against the last third (shimmies, throws inside pressure strings, oki strings opened with a throw, strings that landed; needs 6+ strings of that kind), and the second half of the set after 2+ oki throws landed in the first half (or none): landed rate and damage per oki string. Set-level counters from `set_stats` (`sc_*`, tools `shared_core_structure.py`), so the block asks for All games when a game is picked. Structure and Conditioning is the site owner's Theory #2 (first called Plant and Harvest).
Damage dealt by situation (stacked); **Offense** (throws, counter hits, punish counters, pressure Drive Rush cancels, damage, lethal chances, lethals converted and the conversion rate) beside **Punishes** (block punishes: close-range block punish windows and how many were punished; stand-still windows: a starter fast enough reaches from where the player stood, 2026-12-18; the mid-range row was dropped 2026-12-20, T-158: ranged windows stay internal); **After blocking** beside **On wake-up** (the first thing each player did, stacked shares: attacked, held block, jumped, parried, other); Defense (attack-first rates, throw techs, perfect parries, Drive Reversals). Damage taken by situation was dropped (2026-11-28): damage dealt by situation already shows both sides. **Missed lethals** (2026-11-30): a table of every lethal chance that didn't kill (game, round @ timer, player, the opponent's life, Drive / super, the route taken with its damage and the advantage it left (`hits.kd_adv`, returned as `route_taken_oki`), the cheapest route that would have killed with its typical damage and the advantage it usually leaves when it doesn't kill (`lethal_route_oki`), confidence), from the snapshot's `lethal_chances`; it follows the game filter.

Quick reviews show what they have (numbers, computed reads) and hide the written sections.

## Audit fixes (2026-12-13)
- Section links clear the sticky game filter's real height (`GameFilter` sets `--filter-h`; `.with-sticky [id]` scroll margin and the contents' scroll-spy use it).
- The bar-chart explainer under `PairColumns` shows once per page: `TocLayout` hands out one claim, taken by the first table with a rate row.
- Negative figures use a true minus sign (`int` / `f1` in `setStats.ts`).
- Links straight to a section (`/sets/{key}/neutral#lenses`) land on it once the data has loaded (`TocLayout`).
- Damage-by-lens pie: on phones the legend sits under the pie at full width, and the bar rows let the bar give way (`DamagePie`), so long labels no longer push the page sideways.
