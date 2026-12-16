# How SHOTOKAN fits together

SHOTOKAN (Strategic Hit-confirm Oracle for Tactics, Okizeme, Knockdowns And Neutral) reviews Street Fighter 6 sets from
frame-by-frame replay captures and keeps every reviewed set in one database. This site is a read-only window on that
database. Started 2026-11; this page 2026-12-15.

## The pieces

```mermaid
flowchart LR
  CAP["Replay capture<br/>REFramework script records<br/>every frame of a replay"] --> AN["Analyzer<br/>hits, situations, strings,<br/>Drive, parries, lethals"]
  AN --> REV["Review<br/>blind prediction first,<br/>then Quick or Full review"]
  REV --> ING["Ingest pipeline<br/>every derived step,<br/>in a fixed order"]
  ING --> DB[("sf6.db<br/>every reviewed set")]
  DB --> SNAP["Publish<br/>snapshot + metrics registry<br/>+ manual versions"]
  SNAP --> SITE["This site"]
  SNAP --> MCP["MCP server<br/>for invited AI clients"]
  MCP --> BOT["Discord bot<br/>Claude answers questions<br/>in one Discord server"]
  DB --> RPT["Reports<br/>built from specs"]
  RPT --> SNAP
  DB --> FB["Feedback loop<br/>tracked fixes, corrections"]
  FB --> REV
```

1. **Capture.** A REFramework script plays each replay in the game and records both players' state on every frame
   (moves, HP, Drive, super, positions, inputs, hitstun and blockstun), with a video beside it. Captures can come from
   more than one PC; a bundle carries them to the main one.
2. **Analyzer.** Turns a capture into facts: every hit and its damage, the situation it happened in (neutral, pressure,
   oki, punish, defense), combo routes, pokes, pressure and oki strings press by press, wake-ups, anti-airs, whiff and
   block punishes, Drive spent and lost, parries, projectiles, and combos that would have killed.
3. **Review.** Each set gets a blind prediction (written before any result is opened), then a Quick review (stats-based)
   or a Full review (hand-written story, habits, reads and fixes). The prediction is graded afterwards.
4. **Ingest.** One pipeline puts a set into the database and runs every derived step in order: MR changes, the
   prediction link, the lethal check, structure and conditioning, the reversal and tick-throw economies, spectra,
   baselines, combo sheets, player archetypes, and an export of the hand-written layer.
5. **Database.** One SQLite file holds every set, in layers: identity (players by CFN ID), record (sets and games),
   review (hand-written, never rebuilt), facts (from the captures) and aggregates (from the facts). Every number comes
   from one metrics registry: counts are per round, rates are pooled over the sets in view.
6. **Publish.** A snapshot of the database (minus private columns and excluded sets) with derived tables for the
   pages, the metrics registry and the manual's versions, swapped in atomically. The site and the MCP server only read it.
   A Discord bot (2026-12-15) answers questions in one Discord server: Claude reads the MCP server for it, so it
   sees exactly what the site and invited AI clients see.
7. **Reports.** Coaching write-ups built from a spec (a format, the players and comparison groups, and the hand-written
   text), filled from the database and shown on the Reports page.
8. **Agents.** A coordinator session hands work to role agents (recorder, reviewer, analyst, engineer, checker,
   researcher); one database writer at a time, and nobody opens a set's results before its prediction is stored.
9. **Feedback loop.** Tracked coaching fixes are checked on every new set against the sets before it, and every
   correction to a review is logged and routed to the rule or file that caused it.

## Where to read more

- Every site page and what it shows: [Pages](pages/README.md).
- Every metric, how it is counted and scaled: the Metrics section of this manual.
- The tables behind the pages: [snapshot data model](data-model.md).
- The site's stack and API: [architecture](architecture.md); MR bands, weighting and confidence:
  [analysis methods](analysis-methods.md); how a round is split into situations: [situations](situations.md).

## This manual

The manual is built from the docs the site and the tools already keep, so it can't drift from them: the web repo's
`docs/` (this page, the page specs, the data model, the analysis methods), the tools' architecture notes, diagrams,
agent setup and generated data model, the metrics registry, and the CHANGELOG of every repo. At every publish the
tools collect them, remove personal details (names, IDs, local paths), check that nothing private is left (a leak stops
the publish) and store a version when anything changed: at most one a day, each file stored once by its content, so
unchanged files cost nothing. "What changed" lists the versions with the CHANGELOG entries of the same days; any
version can be read as it was, and compared with today's.
