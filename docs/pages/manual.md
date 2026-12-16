# Manual (`/manual`)

Added 2026-12-15. How SHOTOKAN works, for readers of the site: every page, every metric, the data behind them and the
pipeline that makes them, kept by day so earlier versions stay readable. In the nav under Library, next to Glossary and About.

## Routes

| Route | Shows |
|---|---|
| `/manual` | The sections (Overview, Pages, Metrics, Data model, Architecture, What changed), what each holds, and the current version |
| `/manual/{section}` | The section's first page; `/manual/metrics` is the metrics reference; `/manual/changes` goes to the history |
| `/manual/{section}/{doc}` | One page, with the section's pages and the page's headings on the left (a short block above the page on phones) |
| `/manual/history` | What changed: a dated timeline of manual versions (pages new / changed that day, milestone) and CHANGELOG entries of the site, the tools and the plugin; filters for each; 20 days, then "Show older days" |
| `/manual/history/{date}` | The manual as of that date: its pages, new / changed that day, and whether each still reads the same today. `?file=<path>` opens a page as it was, `&view=diff` compares it with today's (a line diff: + added, − removed, unchanged runs folded) |

## Sections and where they come from

| Section | Pages | Source |
|---|---|---|
| Overview | How SHOTOKAN fits together | this repo's `docs/overview.md` |
| Pages | one per site page | this repo's `docs/pages/*.md` (README.md is the section's index) |
| Metrics | every metric: label, key, group, scaling (per round / pooled rate / ratio / share), what it is computed from, which way is better, meaning, since | live: the snapshot's `metric_defs` (`/api/v1/manual/metrics`); older versions: their `metrics.json` from the registry |
| Data model | the snapshot; the review database | this repo's `docs/data-model.md`; the tools' generated `docs/data-model.md` |
| Architecture | the site's stack, the pipeline and its rules, diagrams (Mermaid), analysis methods, situations, agents, the feedback loop | this repo's `docs/architecture.md`, `analysis-methods.md`, `situations.md`; the tools' `ARCHITECTURE.md` (its "Feedback loop" section also as a page), `architecture-diagram.md`, `agents.md` |
| What changed | the timeline | the CHANGELOG.md of the web, tools and claude-brain repos |

Links between docs point at the manual page they name; links to code files keep their text. Mermaid diagrams render in
the browser (the library loads only on a page with a diagram, coloured from the site's tokens); until then, or if one
fails, the diagram's source shows as code.

## How it is built and versioned

At publish the tools (`py tools/cli.py manual build`, run by `cli.py publish`; `tools/shotokan/manual.py`) collect the
sources, remove personal details (the owner's name and in-game name, the CFN ID, local paths, the site host, review
database player names, local-only skills) and run a leak check (private strings, CFN-like numbers, drive paths, replay
IDs and set keys, review folders, the host, local skills, player names); a leak stops the publish. Then they store a
version when anything changed: a version is a small manifest (date, note, milestone, file -> sha256); each file body
is stored once, gzipped, by its hash, so unchanged files are shared. At most one version a day: later changes the same
day roll into that day's version. The store lives outside the repos (the tools' `manual\` folder: `versions.json`,
`blobs/`, `timeline.json`); publish copies it whole into each snapshot (`manual_versions`, `manual_blobs`,
`manual_timeline`, schema 1.9, `publish/derive/manual.py`, config `manual_dir`), and validation checks every hash and
refuses CFN-like numbers or drive paths. A snapshot built without `manual_dir` has no manual: the pages say so.

## API

```
GET /api/v1/manual                          newest version's catalog (sections, files with titles) + every version's summary
GET /api/v1/manual/doc?path=&date=          one file as of a version (newest by default)
GET /api/v1/manual/metrics                  every metric definition, grouped (metric_defs)
GET /api/v1/manual/history                  versions + CHANGELOG entries by date, newest first
GET /api/v1/manual/versions/{date}          one version: catalog with new / changed / same and differs-from-today per file
GET /api/v1/manual/diff?path=&date=         one file's line diff, that version -> newest
```
