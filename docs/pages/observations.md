# Observations (`/analysis/observations`)

Notes on what makes a winning player, what makes a struggling player, and how the model's view changes over time.
- Each observation has a date, a topic (Winning / Struggling / Model change / Other), a title, the body (markdown), and evidence links (sets, players, analysis pages).
- **Revisions are kept:** a new note can supersede an older one; both stay visible, linked, so the change of view is part of the record.
- **Timeline** view and **by topic** view. Newest first, **10 a page** with page controls above and below (2026-11-28); a "revises" link to an observation on another page jumps to that page.
- Written locally (markdown files with front matter), shipped in the snapshot; nothing is edited on the server.
- Bodies use a small markdown subset (`web/src/lib/md.ts`): paragraphs, `- ` lists, `| a | b |` tables with a `|---|` header line (2026-12-03), **bold**, *italic* and `code`. A list or table can follow a lead-in line without a blank line between them.

As of 25 Nov 2026 there are 25 notes (obs-0001 to obs-0025), for 154 compared sets. obs-0019 to obs-0022 (25 Nov) cover unspent super in lost rounds, Drive Parry, pressing after blocking and mid-range punish windows; obs-0023 revises obs-0016 (blind predictions now edge out MR: 74% vs 70%), obs-0024 notes that a punished reversal comes back, and obs-0025 counts a day of rounds lost with super. As of 26 Nov 2026 there are 28: obs-0026 (high-level A.K.I. wins on the throw loop), obs-0027 (fireball Drive Rush value and its follow-up) and obs-0028 (A.K.I., Jamie, Alex and Elena moves renamed from the wiki; old A.K.I. "Snake Step" = Sinister Slide). As of 27 Nov 2026 there are 34: obs-0029 (corner time measured from every capture), obs-0030 (A.K.I. has two fireballs, light and OD; corrects the light / heavy advice behind obs-0027), obs-0031 (jumping out of Broski's throw loop didn't pay; a held wake-up jump always beats a throw, so it's a read), obs-0032 (Zastorial a day after his report), obs-0033 (a top Mai stays on the ground) and obs-0034 (DRD victim states mean already hit). As of 27 Nov 2026 (later) there are 39: obs-0035 (Space: set winners take more ground), obs-0036 (Adaptability redefined; revises obs-0008), obs-0037 (Cash-in), obs-0038 (archetypes recalibrated) and obs-0039 (what notable players do). obs-0010 revises obs-0004 ("winners are more patient on defense"); revised notes stay visible as the earlier view.

Front matter example:
```
---
id: obs-0007
date: 2026-11-19
topic: Model change
title: Drive discipline matters more than counter-hit volume
supersedes: obs-0003
evidence: [set:JSHO2G1_JSHO2G2_JSHO2G3, player:jon]
---
```

As of 28 Nov 2026 there are 40 notes; obs-0040 covers the anti-air rate when free, whiff-punish chances converted and own whiffs punished, winner vs loser and by MR.
