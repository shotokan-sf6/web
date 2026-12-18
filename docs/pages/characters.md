# Characters (`/characters`, `/characters/{slug}`, `/characters/{slug}/combos`)

Library > Characters (T-131, 2026-12-18; the nav said "Combo routes" before).

- **Picker (`/characters`):** a grid of every character with a combo sheet: the name, the sets it was played in (either
  player; a mirror set counts once) and the combos counted. Characters with fewer than 5 reviewed sets are dimmed.
  API: `GET /api/v1/characters` (each character: `sets`, combos, common starters, route counts).
- **Character page:** the name, its reviewed sets and a tab bar (`web/src/routes/characters/[slug]/+layout.svelte`). Each tab is
  its own route; to add one (matchups, pro notes), add a route folder under `[slug]/` and a row to the layout's `TABS`.
  - **Frame data** (default, `/characters/{slug}`): the measured moves (below).
  - **Combo routes** (`/characters/{slug}/combos`): the combo sheet (below).
- **Not enough data:** a tab is never hidden. Frame data says "Not enough data yet" when the API has no measured moves for
  the character (404 or an empty list); Combo routes when there's no sheet (404), no combos or no routes in its tables.
- **Old links:** `/characters/{slug}/moves` redirects to `/characters/{slug}`. The combo sheet's old anchors on
  `/characters/{slug}` (`#combos`, `#drive-impact`, `#jump`, `#side-switch`, `#lethal`, `#install`, `#stocks`) are sent on to
  `/characters/{slug}/combos#...` by the Frame data tab (client side: the hash never reaches the server), which scrolls to the
  section once the sheet has loaded.

## Combo routes (`/characters/{slug}/combos`)

One combo sheet per character, built locally by `tools/character_combos.py` (tools repo) into the source table
`character_combos` (char, slug, built_at, combos, data JSON) and copied into the snapshot as is. Snapshots without the
table show an empty picker.

- **API:** `GET /api/v1/characters/{slug}` (the sheet).
- **Efficient combos:** per position (midscreen, corner) and start condition (clean hit, counter hit, punish counter / Drive Rush),
  the most efficient route per common starter (net = damage + position value + oki value - Drive and super spent, from
  `combo_efficiency.py`). Starters whose route continues the same way share a row, each with its own damage.
- **Utility: side switch:** routes that swap sides in half or more of their uses when the attacker starts with their own back to the wall.
- **Lethal:** the most damaging clean-hit route per starter for each Drive budget (no Drive, 1 OD, 1 DRC, 2 OD, 1 DRC + OD, 2 DRCs), with and without super.

## Frame data (`/characters/{slug}`; schema 1.12, 2026-12-17, T-114, at `/moves` until T-131)

The character's moves as SHOTOKAN measured them from the replay captures: the tools' move property reference
(`frame_data/move_frames.json`, built by `cli.py frames build`), copied into the snapshot by `derive/reference.py` as
`move_list` / `move_frames` / `move_frames_meta`. The character page's default tab.

- **API:** `GET /api/v1/characters/{slug}/moves` (404 when the snapshot has no measured moves for the character).
- **Rows:** one per move id on the newest patch, grouped normals, throws, Drive, unique moves, specials, supers; the input in
  notation (`5MP`, `236LK`, `623KK`, `LPLK`) and our label, one row per strength / OD. Variants (other ids with the same input:
  holds, later versions) are hidden behind "Show variants".
- **Columns:** startup, total, recovery (projectile moves only), on block, on hit, counter hit, punish counter (advantage at
  the first active frame; a range for later active frames), damage, Drive on block, knockdown advantage, reach (squares), times
  used; "more" lists the Drive Rush and vs-burnout cases, counter / punish counter damage, starter scaling, gauges, hitstop,
  other knockdown kinds and the cancels players used.
- **Marks:** dashed = few samples (under 3, or under 80% agreeing; distances under 30); `~` = carried from an older patch
  (the newest has under 3 agreeing samples); `!` / "changed" = the patch notes changed the move, not re-measured yet. A value's
  tooltip gives its samples. Active frames, strike recovery, invincibility, armor and boxes say "not measured yet".
- **Withheld:** a field the tools' check publishes under 85% agreement with other references, and a move's value that
  disagrees with its reference, never reach the snapshot.
