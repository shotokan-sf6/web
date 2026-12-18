# Pages

One spec per view. Each maps to one API router (`api/app/routers/`) and one frontend route folder (`web/src/routes/`).

| Page | Route | API |
|---|---|---|
| [Search and home](search.md) | `/` | `/api/v1/search` |
| [Players](players.md) | `/players` | `/api/v1/players` |
| [Player profile](player-profile.md) | `/players/{id}` | `/api/v1/players/{id}`, `/archetypes` |
| [Player sets](player-sets.md) | `/players/{id}/sets` | `/api/v1/players/{id}/sets` |
| [Set search](set-search.md) (no longer in the nav; linked from the home page) | `/sets` | `/api/v1/sets` |
| [Set detail](set-detail.md) | `/sets/{set_key}` | `/api/v1/sets/{set_key}` |
| [Head to head](head-to-head.md) | `/h2h/{a}/{b}` | `/api/v1/h2h/{a}/{b}` |
| [Stats by Character](character-matchups.md) | `/matchups` | `/api/v1/matchups` |
| [Characters](characters.md) (Library; picker, then tabs: Frame data = measured moves, schema 1.12; Combo routes = combo sheet; T-131) | `/characters`, `/characters/{slug}` (Frame data), `/characters/{slug}/combos`; `/characters/{slug}/moves` redirects | `/api/v1/characters`, `/{slug}/moves`, `/{slug}` |
| [Stats by MR](mr-bands.md) | `/analysis/mr-bands` | `/api/v1/analysis/mr-bands` |
| [What winning players do](traits.md) | `/analysis/traits` | `/api/v1/analysis/traits` |
| [Observations](observations.md) | `/analysis/observations` | `/api/v1/analysis/observations` |
| [Reports](reports.md) (in the nav only when the snapshot has reports) | `/reports`, `/reports/{id}` | `/api/v1/reports` |
| [Buckler rankings](rankings.md) (Library; Buckler pull every 12 hours, not in the snapshot) | `/rankings` | `/api/v1/rankings` |
| [Archetypes](archetype-predictions.md) | `/analysis/archetypes` (old path redirects) | `/api/v1/analysis/archetypes` |
| [Manual](manual.md) (Library; 2026-12-15) | `/manual`, `/manual/{section}/{doc}`, `/manual/history/{date}` | `/api/v1/manual/*` |
| [About SHOTOKAN](about.md) | `/about` | none (static text) |

Shared components: player search box, spectrum bar (five dots between two labels), archetype badge with confidence, set card, MR band picker, sample-size badge, "data as of" snapshot footer.
