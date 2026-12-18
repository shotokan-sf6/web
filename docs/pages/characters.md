# Characters (`/characters`, `/characters/{slug}`, `/characters/{slug}/moves`)

One combo sheet per character, built locally by `tools/character_combos.py` (tools repo) into the source table
`character_combos` (char, slug, built_at, combos, data JSON) and copied into the snapshot as is. Snapshots without the
table show an empty list.

- **API:** `GET /api/v1/characters` (each character: combos, common starters, route counts), `GET /api/v1/characters/{slug}` (the sheet).
- **Efficient combos:** per position (midscreen, corner) and start condition (clean hit, counter hit, punish counter / Drive Rush),
  the most efficient route per common starter (net = damage + position value + oki value - Drive and super spent, from
  `combo_efficiency.py`). Starters whose route continues the same way share a row, each with its own damage.
- **Utility: side switch:** routes that swap sides in half or more of their uses when the attacker starts with their own back to the wall.
- **Lethal:** the most damaging clean-hit route per starter for each Drive budget (no Drive, 1 OD, 1 DRC, 2 OD, 1 DRC + OD, 2 DRCs), with and without super.

## Moves (`/characters/{slug}/moves`, schema 1.12, 2026-12-17, T-114)

The character's moves as SHOTOKAN measured them from the replay captures: the tools' move property reference
(`frame_data/move_frames.json`, built by `cli.py frames build`), copied into the snapshot by `derive/reference.py` as
`move_list` / `move_frames` / `move_frames_meta`. Linked from the character page's contents line.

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
