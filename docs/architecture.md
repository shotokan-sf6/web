# Architecture

## Goals
- Look anything up without building a new dashboard per review.
- Keep the analysis where it already runs (the local PC), and keep the server simple.
- Split each section into its own files so the codebase grows by adding modules, not by editing a few giant ones.

## Components

| Component | Choice | Why |
|---|---|---|
| Datastore | **SQLite, read-only snapshot** | See below. |
| API | **Python 3.12 + FastAPI**, served by uvicorn behind nginx | Same language as the SHOTOKAN tools repo, so spectra, profile and MR-band code can be shared rather than rewritten. Typed responses and auto-generated API docs. |
| Data access | **SQLAlchemy Core** (no ORM) with plain SQL per module | Readable queries; swapping SQLite for MariaDB later only touches the engine URL and a few dialect-specific queries. |
| Frontend | **Svelte (SvelteKit, static adapter) + Vite**, charts with d3 | Small output, one file per component, one folder per route. Built to static files, so the server needs no Node at runtime. The manual's diagrams use Mermaid (2026-12-15), loaded as its own chunk only on a page that has one. |
| Web server | **nginx** (on EC2) | Serves the static build, proxies `/api` to uvicorn, handles TLS and caching. In the Docker image the API serves the static build itself, so a local run needs no nginx. |
| Packaging | **Docker image** on GHCR | One artifact for local runs and, optionally, the server. See [docker.md](docker.md). |
| Discord bot | **Python + discord.py + the `anthropic` SDK**, its own container `shotokan-bot` (2026-12-15) | Answers questions in shog's Discord server. It is a consumer of the MCP server, like any invited AI client: Claude reaches `/mcp` through the Messages API MCP connector with the bot's own bearer token, so the bot has no database access and no query code. See [discord-bot.md](discord-bot.md). |

### Why SQLite rather than MariaDB
- **One writer, many readers.** All data is produced on the local PC. The site never writes, so a database server's concurrency features aren't needed.
- **No translation.** The local database is already SQLite. A snapshot is the same engine and schema, so there's no SQL-dump conversion, type mapping or charset issue.
- **Atomic publishing.** Upload `shotokan_web-<timestamp>.db`, check it, then point `current.db` at it. Readers either see the old snapshot or the new one, never a half-imported state. Rollback is re-pointing the link.
- **Small.** The full local database is about 7 MB today. Even with thousands of sets (mostly the per-hit tables), it stays in the hundreds of MB, well within SQLite's comfort zone for reads.
- **Nothing to secure or patch** beyond file permissions. Backups are copying a file.

**When to move to MariaDB:** if the site gains user accounts, comments, uploads from other people, or several writers. The plan keeps that door open (SQLAlchemy Core, no SQLite-only features in shared queries). MariaDB is already installed on the instance, so the switch would be: create the schema, change the publish step to load SQL (or use the same Python loader against a MariaDB URL), and change the engine URL.

Rechecked 2026-12-10 (about 1,900 sets): the heaviest queries take 1.1-1.6 s and a full publish 45 s, so SQLite stays (details in the tools repo's ARCHITECTURE.md). Not chosen: **PostgreSQL** (great, but not installed, and nothing here needs it yet) and **DuckDB** (strong for analytics, but SQLite is simpler to serve and the heavy aggregation happens at publish time anyway).

## Shared definitions with the tools (2026-12-10)
The site and the tools read one set of definitions, so a stat means the same thing everywhere:
- **Metrics registry:** every stat (label, group, numerator / denominator, how it is scaled) is defined once in the tools repo (`tools/shotokan/metrics.py`, reference `tools/docs/metrics.md`). The tools copy it into sf6.db's `metric_defs`; publish copies that into the snapshot; `api/app/metrics.py` reads it (`label()`, `group()`, `get()`, cached per snapshot). Older snapshots without the table fall back to the labels in the page code.
- **Scaling:** counts are per round (the stored `rounds` counter, else counted from `games.round_winners`); a count whose registry row names a `den` is per round of that smaller base (2026-12-16: counter hits, punish counters and burnouts from a punish-counter combo, per round of the games whose capture has the counter flags, `cf_rounds`); rates are pooled (100 x sum(numerator) / sum(denominator) over the sets in view). API keys stay as they were: the registry's `aliases` map old keys to the same metric.
- **Schema:** sf6.db's tables are defined in the tools repo (`tools/shotokan/store/schema.sql`, each with a layer in `layers.py`; reference `tools/docs/data-model.md`); `schema_tables` in the snapshot lists them.
- How the whole pipeline fits (capture, intake, review, ingest, sf6.db, publish, reports) and the rules for changing it: the tools repo's `tools/docs/ARCHITECTURE.md` and `tools/docs/architecture-diagram.md`.
- **The manual (2026-12-15):** these docs, the page specs and the tools' architecture notes are also the site's `/manual`. The tools collect, anonymize and leak-check them and store a version (at most one a day, each file body once by its hash) in a store outside the repos; publish copies it into the snapshot (`manual_*` tables, config `manual_dir`). See [pages/manual.md](pages/manual.md).

## Where the computation happens
Heavy work happens **locally at publish time**, not per request:
- the publish step computes derived tables (player profiles, archetype history, MR-band stats, archetype-vs-archetype results) and writes them into the snapshot;
- the API mostly selects from derived tables and does light filtering and paging;
- anything that needs a judgement call (observations, reviewer overrides) is written locally and shipped as data.

This keeps the server cheap (a small EC2 instance is plenty) and makes each snapshot a reproducible record of what the model said at that time.

## Repository layout (planned)

```
web/
├── README.md
├── docs/                       design docs (this folder)
├── api/                        FastAPI app
│   ├── app/
│   │   ├── main.py             creates the app, mounts routers, nothing else
│   │   ├── db.py               engine (read-only), snapshot metadata
│   │   ├── cache.py            per-snapshot result cache + background warmer (2026-12-17)
│   │   ├── settings.py         paths, CORS, cache headers
│   │   ├── routers/            one file per section, thin
│   │   │   ├── players.py      search, profile
│   │   │   ├── sets.py         set list, set detail
│   │   │   ├── head_to_head.py
│   │   │   ├── matchups.py     character matchups (placeholder)
│   │   │   ├── mr_bands.py
│   │   │   ├── traits.py       what winning players do
│   │   │   ├── observations.py
│   │   │   └── archetype_predictions.py
│   │   ├── queries/            SQL per section, mirrors routers/
│   │   └── schemas/            Pydantic response models, mirrors routers/
│   └── tests/
├── web/                        SvelteKit frontend
│   ├── src/
│   │   ├── lib/
│   │   │   ├── api.ts          typed fetch helpers
│   │   │   ├── components/     shared: SpectrumBar, ArchetypeBadge, SetCard, MrBandPicker, charts/
│   │   │   └── format.ts       rank labels, dates, set scores
│   │   └── routes/             one folder per view
│   │       ├── +page.svelte                      home + search
│   │       ├── players/[id]/+page.svelte         profile: Summary tab
│   │       ├── players/[id]/winrates/+page.svelte  profile: Win rate stats tab
│   │       ├── players/[id]/profile/+page.svelte   profile: Player Behavioral Profile tab
│   │       ├── players/[id]/sets/+page.svelte
│   │       ├── sets/[setKey]/+page.svelte
│   │       ├── h2h/[a]/[b]/+page.svelte
│   │       ├── matchups/+page.svelte             placeholder
│   │       └── analysis/
│   │           ├── mr-bands/+page.svelte
│   │           ├── traits/+page.svelte
│   │           ├── observations/+page.svelte
│   │           └── archetype-predictions/+page.svelte
│   └── package.json
├── publish/                    runs on the local PC
│   ├── publish.py              build snapshot from sf6.db, validate, upload
│   ├── derive/                 one module per derived table
│   └── schema.sql              snapshot schema (versioned)
├── bot/                        Discord bot (2026-12-15, docs/discord-bot.md): its own container, reads data only via /mcp
│   ├── shotokan_bot/           config, access + limits, claude (MCP connector call), prompt, history, state, discord_app
│   ├── tests/                  fake Anthropic client + mock transport: no API calls
│   └── bot.env.example         settings template (the real env file lives only on the server)
├── docker/
│   ├── Dockerfile              multi-stage: build web, then Python runtime serving API + static
│   ├── bot.Dockerfile          the Discord bot image (shotokan-bot)
│   └── compose.yml             local run + on-demand publish
├── .github/workflows/docker.yml  build, test and push the image on version tags
└── deploy/
    ├── nginx.conf.example
    ├── shotokan-api.service    systemd unit
    └── swap_snapshot.sh        atomic swap + reload on the server
```

Rule of thumb: a new section = one router + one queries module + one schema module + one route folder (+ one derive module if it needs a new derived table). No edits to unrelated sections.

## API conventions
- Read-only `GET` endpoints under `/api/v1/`.
- Every response includes `snapshot: {id, built_at, tool_versions}` so the page can show how fresh the data is.
- Lists are paged (`limit`, `cursor`) and filterable by date range, review level, ranked/casual, character and MR band where it makes sense.
- Small results carry `n` (sample size) and a `confidence` so the frontend can grey out thin data instead of hiding it.
- Responses are cacheable (`Cache-Control` keyed on snapshot ID); nginx can cache `/api` until the next publish.
- Pages still computed per request (Stats by MR, What winners do, group pools, notables) are cached in the API per snapshot (`api/app/cache.py`, `@cached`: keyed on snapshot ID, function and arguments; overlapping requests compute once; an older snapshot's results are dropped). A background thread per worker warms the common variants (`cache.register`: MR bands ranked / all with and without the site owner, traits all / others / me) at startup and every `SHOTOKAN_WARM_INTERVAL` seconds (default 10), so after a publish the first visitor doesn't wait (2026-12-17: these pages took 17-27 s per call and hit nginx's 60 s proxy timeout under load).

Planned endpoints (detailed per page in [pages/](pages/)):

```
GET /api/v1/search?q=                       players by name, alias or CFN ID
GET /api/v1/players                        every player (with player_archetype on their main character, flags)
GET /api/v1/players/{id}                    profile (with player_archetypes per character, schema 1.6+)
GET /api/v1/players/{id}/archetypes         set-style history, by result, deviations
GET /api/v1/players/{id}/mr                 MR over time (one point per game)
GET /api/v1/players/{id}/hit-confirms       follow-ups on hit and on block per character (T-313)
GET /api/v1/players/{id}/winrates           game win rates by opponent MR / character, head to head per opponent
GET /api/v1/players/{id}/sets               set list (filters)
GET /api/v1/players/{id}/per-game           per game average, damage pie and record, live (character, opp_character, window; stats=0 = opponents only)
GET /api/v1/sets/{set_key}                  set detail (+ prediction)
GET /api/v1/replays/{replay_id}             the set a replay (game) belongs to
GET /api/v1/h2h/{a}/{b}                     head to head
GET /api/v1/matchups/{char_a}/{char_b}      placeholder: 501 until phase 4
GET /api/v1/analysis/mr-bands               band comparison
GET /api/v1/analysis/traits                 traits of winning players
GET /api/v1/analysis/observations           dated notes
GET /api/v1/analysis/archetypes             player archetypes (who is which) + set styles: summary, head to head, spectra
GET /api/v1/analysis/archetype-predictions  old path, redirects to archetypes
GET /api/v1/meta                            snapshot info, band definitions, glossary
GET /api/v1/glossary                        glossary topics (the MCP glossary text), for the Glossary page
GET /api/v1/manual                          the manual (schema 1.9): newest version's catalog + every version; /doc?path=&date=,
                                            /metrics (metric_defs), /history (versions + CHANGELOG entries), /versions/{date},
                                            /diff?path=&date= (docs/pages/manual.md)
POST /mcp                                   MCP server (Streamable HTTP; bearer token; read-only tools over the same queries; docs/mcp.md)
```

## Discord bot (2026-12-15)
A second container on the EC2 box, `shotokan-bot`, answers questions in one Discord server ([discord-bot.md](discord-bot.md)). It sits outside the site: it calls the Anthropic Messages API with the MCP connector, and Anthropic's servers call the public `/mcp` endpoint with a bearer token labelled `discord-bot`, so the same read-only tools and snapshot answer it as any invited client. Its own state (per-user daily limits, a usage log with tokens and estimated cost) is a small SQLite file in a mounted folder, not the snapshot. Access is by server, channel and role; thread history is in memory, append-only and capped.

## Access
The data is about real players (CFN names, habits, leaks), so the site is **private**: one shared login (nginx basic auth) for now. Per-user **accounts** are a later phase (e.g. to let each user track their own players or sets); that's also the point where the app gets its own auth and may move to MariaDB for the writes. The publish step can also export an "anonymized" snapshot that replaces opponent names with stable aliases, if you ever want a public version.
