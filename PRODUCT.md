# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
Street Fighter 6 players who want to understand their own sets and improve. Today that is the creator (.shog) and the training groups thanked on the About page (AZFGC training partners, Newbie Fight Club, E.X. Dojo); the intended audience is wider SF6 players (confirmed 2026-12-08). Typical jobs: look up a player and their sets, read one set's breakdown (offense, defense, lethals, habits), compare against notable players or an MR band, read a training-group report.

People read it on phones as much as on desktop (confirmed 2026-12-08): tables, charts and set breakdowns have to work on a small screen, not only at a desk.

## Product Purpose
A searchable site over every SF6 set SHOTOKAN has reviewed. The analysis runs locally from frame-by-frame replay captures; a snapshot of the results is published here, so each review doesn't need its own dashboard. Success: a player can find their set, see what cost them rounds and what worked, and know what to practise next.

## Positioning
Numbers come from frame-level replay captures (hits, damage, Drive, parries, throws, anti-airs, missed lethals with the route that would have killed), not from match results or manual notes. Findings are compared against the player's MR band, their character's baseline and flagged notable players.

## Operating Context
- Data flow: sf6.db (local) -> `publish/publish.py` snapshot -> EC2 container (FastAPI API + static SvelteKit build) behind nginx. The site only reads snapshots.
- Pages: home, players, sets (with per-set sections such as Offense), head-to-head, characters, matchups (stats by character), analysis (MR bands, archetypes, what winning players do), reports, glossary, about. An MCP server exposes the same data to AI clients.
- Readers often arrive from a training session or a review, looking for one set or one player.

## Capabilities and Constraints
- Stack: SvelteKit 2 / Svelte 5, static adapter, TypeScript, Vite; FastAPI API. No UI or chart library today.
- Currently private behind a shared login; whether that changes for a wider audience is undecided.
- Which parts of the current visual style must be kept is undecided (asked 2026-12-08, not answered).

## Brand Commitments
- Name: SHOTOKAN (Strategic Hit-confirm Oracle for Tactics, Okizeme, Knockdowns And Neutral).
- Review wording (standing rules): name players, never pronouns, and never the character for the player; distances in training-room squares; timestamps as "G1 R2 @77"; results as won/lost with rounds given separately; "throw" (offensive) and "throw tech" (defensive) never mixed; anything the data can't prove marked "likely" or "unclear". Rank labels: league below Master, "<MR> MR" at Master.

## Evidence on Hand
Real reviewed sets, players, observations (obs-NNNN) and training-group reports from sf6.db snapshots. `serve --demo` gives synthetic data for development. No testimonials, user counts or press exist; don't invent them. The data is about real players and is shared by invitation.

## Product Principles
- Measured before claimed: every number traces to the captures; uncertainty is labelled.
- Learning-focused: reports about other players encourage improvement, without calling out wins and losses.
- One set, one story: a player should get from a set to its two or three deciding facts quickly.
- Readable anywhere: a phone reader gets the same answers as a desktop reader.

## Accessibility & Inclusion
Phone use is a first-class case (dense tables need a small-screen form). No formal standard has been set.
