# Buckler rankings (`/rankings`, Library)

Capcom's Master ranking from Buckler's Boot Camp for the current phase (all platforms; worldwide and North America), refreshed every 12 hours (7:07 AM and PM, Arizona time).

- **Top 500:** one row per player, on their highest-MR character (Buckler `character_filter=2`). Rank, player, character, MR, CFN ID; 50 a page.
- **By character:** the top 20 of each character (`character_filter=4&character_id=<slug>`). Place on that character's list, then the player's overall MR rank. `?c=<slug>` opens a character (e.g. `/rankings?c=cammy`).
- **North America** (2026-12-09): a Worldwide / North America switch shows the same two views for North American players: the top 100 (`home_filter=2&home_category_id=5`) and the top 20 of each character. NA rank (place in North America), then the world rank. `?r=na` opens it.
- Players whose CFN ID is in the current snapshot link to their player page and show their flags. A filter box (name, character or CFN ID) and an "only players on this site" switch.
- The page says when the data was pulled, and warns when it's more than 26 hours old (the pull job stopped).

## Data flow
The rankings aren't in the snapshot (they change through the day; the snapshot doesn't).
1. On the publishing machine, the scheduled task "SHOTOKAN Buckler rankings" runs `tools/batch/rankings_hourly.ps1` every 12 hours (changed from hourly, 2026-12-09) (tools repo).
2. It runs `buckler_ranking.py --slim rankings_latest.json --slim-only`: about 94 Buckler requests (58 worldwide, 36 North America), 2.5-3.5 s apart (about 5 minutes), with retries on transient errors and a 3-minute wait on a rate limit, with the logged-in Buckler cookie that stays on that machine. The file is only written when every list came back complete.
3. It copies the file to `/srv/shotokan/data/incoming/rankings.json` as the `shotokan` user and moves it to `/srv/shotokan/data/rankings.json` (same filesystem: an atomic replace).
4. The API (`api/app/routers/rankings.py`, `GET /api/v1/rankings`) reads `rankings.json` next to `current.db` (override: `SHOTOKAN_RANKINGS`), rereads it when it changes, and joins CFN IDs to `player_profile`. Without the file it returns 404 and the page says no pull has run yet.

File format: `{pulled_at (UTC ISO), season_type, source, overall: [row], per_character: {slug: [row]}, na_overall: [row], na_per_character: {slug: [row]}}`, row = `{rank, cfn_id, name, character, character_id, mr}`; North America rows add `na_rank`, and their `rank` stays the worldwide rank. Files without the na_* lists still load (the switch is hidden).

## MCP (2026-12-10)
The MCP tool `buckler_rankings` returns the same data (both regions, per character, or one player). For the local MCP (`shotokan-local`), `rankings_hourly.ps1` also copies the file into the `shotokan-local` Docker volume as `/data/rankings.json`.
