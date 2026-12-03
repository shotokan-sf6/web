# Players (`/players`)

Every player with a reviewed set, next to Sets in the navigation.
- A **Player** picker (name, characters, number of sets): choosing one opens that player's overview (`/players/{id}`).
- A **Flag** dropdown (2026-12-03): All players, ★ Notable player, then Communities and Countries, each with its player count, built from the players' flags (the admin flag is left out). It combines with the filter box.
- A filter box (name, character or CFN ID) and a table (player, **CFN ID**, characters, ...), **25 players a page** with page controls (2026-11-28; a new filter goes back to page 1): sets and games won-lost, rank (per the rank rules: MR, league name, or "MR unknown"; since 2026-11-27 the highest MR among each character's most recent rated set, so a player trying a new character keeps their main's rank), archetype (since 2026-12-03 the player archetype on their main character, 5+ sets; greyed: the usual set style for players without one) and last set date.
- API: `GET /api/v1/players` returns every `player_profile` row, sorted by name, with `flags` and (snapshot 1.6+) `player_archetype` / `player_archetype_char`.
