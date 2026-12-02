# Characters (`/characters`, `/characters/{slug}`)

One combo sheet per character, built locally by `tools/character_combos.py` (tools repo) into the source table
`character_combos` (char, slug, built_at, combos, data JSON) and copied into the snapshot as is. Snapshots without the
table show an empty list.

- **API:** `GET /api/v1/characters` (each character: combos, common starters, route counts), `GET /api/v1/characters/{slug}` (the sheet).
- **Efficient combos:** per position (midscreen, corner) and start condition (clean hit, counter hit, punish counter / Drive Rush),
  the most efficient route per common starter (net = damage + position value + oki value - Drive and super spent, from
  `combo_efficiency.py`). Starters whose route continues the same way share a row, each with its own damage.
- **Utility: side switch:** routes that swap sides in half or more of their uses when the attacker starts with their own back to the wall.
- **Lethal:** the most damaging clean-hit route per starter for each Drive budget (no Drive, 1 OD, 1 DRC, 2 OD, 1 DRC + OD, 2 DRCs), with and without super.
