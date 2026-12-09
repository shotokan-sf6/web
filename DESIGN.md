---
name: SHOTOKAN
description: Reviewed Street Fighter 6 sets, read like a replay analyst's desk.
colors:
  black-belt: "#0f1115"
  belt-panel: "#161920"
  belt-raised: "#1f232c"
  belt-hairline: "#2a2f3a"
  gi-white: "#ebe8e1"
  gi-muted: "#9ba1ae"
  hadoken-blue: "#3d8fe6"
  hadoken-blue-text: "#6cb6ff"
  shoryuken-orange: "#e8731c"
  shoryuken-orange-text: "#ffa04d"
  headband-red: "#f0564a"
  round-timer-yellow: "#e9cf5c"
  win-green: "#62c98c"
  day-canvas: "#f3f2ee"
  day-panel: "#ffffff"
  day-raised: "#e8e7e2"
  day-hairline: "#d9d8d2"
  day-ink: "#17191e"
  day-muted: "#5a5f6a"
  day-hadoken-blue: "#2a78d6"
  day-hadoken-blue-text: "#1d63b8"
  day-shoryuken-orange: "#d9620f"
  day-shoryuken-orange-text: "#a84a08"
  day-headband-red: "#c32c20"
  day-round-timer: "#7d6200"
  day-win-green: "#1d7340"
  category-teal: "#00b39a"
  category-gold: "#c08c0a"
  category-violet: "#9887ef"
  category-pink: "#e46fa0"
  category-green: "#4fb83e"
  day-category-teal: "#00a88a"
  day-category-gold: "#bd8100"
  day-category-violet: "#6a4ce2"
  day-category-pink: "#e26a9c"
  day-category-green: "#3c9a2e"
typography:
  display:
    fontFamily: "Barlow Condensed, Arial Narrow, sans-serif"
    fontSize: "clamp(1.75rem, 1.3rem + 2vw, 2.4rem)"
    fontWeight: 700
    lineHeight: 1.1
  headline:
    fontFamily: "Barlow Condensed, Arial Narrow, sans-serif"
    fontSize: "1.375rem"
    fontWeight: 700
    lineHeight: 1.2
  title:
    fontFamily: "Barlow Condensed, Arial Narrow, sans-serif"
    fontSize: "1.0625rem"
    fontWeight: 700
    lineHeight: 1.3
  body:
    fontFamily: "Barlow, system-ui, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.55
  label:
    fontFamily: "Barlow Condensed, Arial Narrow, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 500
    lineHeight: 1.3
  numeric:
    fontFamily: "JetBrains Mono, ui-monospace, monospace"
    fontSize: "0.85rem"
    fontWeight: 400
    lineHeight: 1.4
    fontFeature: "\"tnum\", \"lnum\""
  score:
    fontFamily: "JetBrains Mono, ui-monospace, monospace"
    fontSize: "2.1rem"
    fontWeight: 700
    lineHeight: 1
rounded:
  cell: "2px"
  panel: "6px"
  pill: "999px"
  stamp: "50%"
spacing:
  hair: "2px"
  xs: "4px"
  sm: "8px"
  md: "12px"
  lg: "18px"
  xl: "30px"
components:
  panel:
    backgroundColor: "{colors.belt-panel}"
    textColor: "{colors.gi-white}"
    rounded: "{rounded.panel}"
    padding: "10px 12px"
  meter-cell-p1:
    backgroundColor: "{colors.hadoken-blue}"
    rounded: "{rounded.cell}"
    height: "14px"
  meter-cell-p2:
    backgroundColor: "{colors.shoryuken-orange}"
    rounded: "{rounded.cell}"
    height: "14px"
  meter-cell-empty:
    backgroundColor: "{colors.belt-raised}"
    rounded: "{rounded.cell}"
    height: "14px"
  result-stamp:
    textColor: "{colors.headband-red}"
    typography: "{typography.headline}"
    rounded: "{rounded.stamp}"
    size: "78px"
  lesson-numeral:
    textColor: "{colors.headband-red}"
    typography: "{typography.score}"
  timestamp:
    textColor: "{colors.round-timer-yellow}"
    typography: "{typography.numeric}"
  nav-pill:
    backgroundColor: "{colors.belt-raised}"
    textColor: "{colors.gi-white}"
    rounded: "{rounded.pill}"
    padding: "6px 12px"
  nav-pill-active:
    backgroundColor: "{colors.gi-white}"
    textColor: "{colors.black-belt}"
    rounded: "{rounded.pill}"
    padding: "6px 12px"
  input:
    backgroundColor: "{colors.belt-panel}"
    textColor: "{colors.gi-white}"
    rounded: "{rounded.panel}"
    padding: "6px 10px"
---

<!-- DIRECTION: chosen by the site owner on 2026-12-08 from three mockups (Training Log, Replay Desk, Dojo Board): Replay Desk as the base, with the Dojo Board's numbered lessons and result stamp. The live site does not use these tokens yet; app.css still holds the earlier light/dark warm-neutral system. Everything here is provisional, including the player colours and contrast values (site owner, 2026-12-08); open to /impeccable typeset and colorize. A light "desk by day" theme is designed alongside the dark desk; both follow the device setting. -->

# Design System: SHOTOKAN

## Overview

**Creative North Star: "The Replay Desk"**

SHOTOKAN reads like the station an analyst sits at after a session: a dark desk, the set laid out as instruments, every number traceable to a frame. It borrows the game's own vocabulary (the frame meter, the round timer, the blue and orange of two players) so an SF6 player recognises it as Street Fighter data before reading a word. Density is welcome on data pages; the instruments carry it, not decoration.

Two moments come from the gym wall instead of the desk. The result of a set is a **stamp**, and the things to take away are **numbered lessons** in big red numerals. These are where the site speaks to the player as a coach: warm, direct, short. Everywhere else stays quiet and precise.

The site has two kinds of pages, and the system serves both. **Story pages** (set Summary, What to practise, reports) lead with the stamp and the lessons. **Data pages** (Offense, Drive, Neutral, Every hit, Stats) are panels of instruments: split bars, meter strips, timestamped events and tables.

**Key Characteristics:**
- Two desks, dark and light ("desk by day"), following the device setting; panels a step apart in tone from the page, separated by hairlines.
- Player one is Hadoken Blue (Ryu) and player two is Shoryuken Orange (Ken) on set pages: charts, dots, strips and names.
- Numbers, timestamps and scores in a monospaced face with tabular figures; headings in a condensed face; prose in a regular-width face.
- The round strip (one cell per round, coloured by who won it) is the signature instrument.
- Headband red is reserved for the stamp, lesson numerals and a lost result.

## Colors

Street Fighter's oldest pairing, read as a palette: Ryu's white gi and black belt as the two desks, his red headband as the coach's ink, and the two signature specials as the two players. Validated with the dataviz palette checker (colour-blind separation, lightness band, 3:1 marks) and 4.5:1 for every text role on every surface, in both themes.

### Primary
- **Hadoken Blue** (bars #3d8fe6, text #6cb6ff; by day #2a78d6 / #1d63b8): player one: names, dots, strip cells, bars. Ryu's fireball.
- **Shoryuken Orange** (bars #e8731c, text #ffa04d; by day #d9620f / #a84a08): player two. Ken's flaming dragon punch.

### Secondary
- **Headband Red** (#f0564a; by day #c32c20): the coach's ink: the result stamp, lesson numerals, and a lost result.
- **Round Timer Yellow** (#e9cf5c; by day #7d6200): "G1 R2 @77" timestamps and event tags.
- **Win Green** (#62c98c; by day #1d7340): a won result, "keep doing", positive deltas; always with a word beside it.

### Neutral
- **Black Belt** (#0f1115) page, **Belt Panel** (#161920) panels and inputs, **Belt Raised** (#1f232c) chips, empty cells and nav pills, **Belt Hairline** (#2a2f3a) borders.
- **Gi White** (#ebe8e1): body text, and the interactive accent on the dark desk (active nav pill, focus ring, link hover). **Gi Muted** (#9ba1ae): captions and meta.
- By day: **Day Canvas** (#f3f2ee) page, white panels, **Day Raised** (#e8e7e2), **Day Hairline** (#d9d8d2), **Day Ink** (#17191e) text and interactive accent, **Day Muted** (#5a5f6a).

### Named Rules
**The Two Corners Rule.** On set pages, Hadoken Blue is player one and Shoryuken Orange is player two: chart series, dots, strips, names. Never swap them. Outcome bars inside one player's row (converted / missed, won / lost) do not use them; that row already belongs to a player.

**The Coach's Ink Rule.** Headband Red marks the stamp, lesson numerals and a lost result. It is never a chart series or decoration.

**The Belt and Gi Rule.** Interactive states (active nav, pressed toggles, focus, hover) are ink on gi: Gi White on the dark desk, Day Ink by day. Colour is spent on players and results, not on chrome.

### Categories
- **Teal, Gold, Violet, Pink, Green** (dark #00b39a, #c08c0a, #9887ef, #e46fa0, #4fb83e; by day #00a88a, #bd8100, #6a4ce2, #e26a9c, #3c9a2e), in that fixed order, then grey for "Other": anything that is not a player (damage by situation, options after blocking, archetype mix). Validated as adjacent pairs in both themes. Outcome bars use meaning instead: Win Green for converted / punished / landed, Gold for a miss, grey for none.

### Desk by day (light theme)
Follows the device setting. The same roles on a gi-white canvas with white panels; the player hues step darker so text holds 4.5:1 on white.

## Typography

**Display Font:** Barlow Condensed (with Arial Narrow, sans-serif)
**Body Font:** Barlow (with system-ui)
**Delivery:** self-hosted through @fontsource (Barlow 400/600, Barlow Condensed 500/700, JetBrains Mono 400/700); no requests to Google. Every font-size in the site uses a role token in app.css (`--fs-*`).
**Numeric Font:** JetBrains Mono (with ui-monospace)

**Character:** condensed headings like a broadcast lower third, a monospaced face for anything measured, and a plain regular-width sans so long notes stay easy to read.

### Hierarchy
- **Display** (700, 1.75–2.4rem fluid, 1.1): page titles and player names in the set header.
- **Score** (JetBrains Mono 700, 2.1rem): the set score between the names, in Text White.
- **Headline** (700, 1.375rem): section headings.
- **Title** (700, 1.0625rem): card and panel headings, sentence case. Table headers and row labels use the condensed face at 500.
- **Body** (Barlow 400, 1rem, 1.55): habits, notes, reports; capped at 75ch.
- **Numeric** (JetBrains Mono 400/700, 0.94em of its context, tabular): table figures, tile figures, scores, MR, chart ticks. A right-aligned cell holding words stays in the body face.
- **Small** (0.875rem; 0.9375rem on phones) and **Caption** (0.8125rem; 0.875rem on phones): tables and controls; meta lines, legends and chips.

### Named Rules
**The Measured Figure Rule.** Anything the captures measured (counts, damage, MR, frames, timestamps) is set in the numeric face with tabular figures, so columns line up and a number reads as data.

**The Plain Prose Rule.** Paragraphs never use the condensed or monospaced faces. Panel headings are sentence case, not tracked capitals.

## Layout

One column up to 1100px with a table of contents on the left from 820px up; phones are first-class (PRODUCT.md). Panels stack with 12px between them and 10-12px inside. Data pages may run dense; story pages give the stamp and lessons room (18-30px around them). On phones (700px and under) tables become stacked rows or keep their first column pinned while the rest scrolls; comparison tables fit 390px without scrolling. Rhythm: 2 / 4 / 8 / 12 / 18 / 30px.

## Elevation & Depth

Flat. Depth comes from tone: Black Belt page, Belt Panel panels, Belt Raised cells, Belt Hairline borders. Shadows appear only on things that float above the page: dropdown menus and tooltips (`0 8px 24px rgba(0,0,0,.35)`).

**The Desk Is Flat Rule.** Panels never cast shadows; a panel is a lighter tone with a hairline, nothing more.

## Shapes

Small, technical corners: 2px on meter cells and bars, 6px on panels and inputs, full pills only for nav items and toggles. The result stamp is the one circle, set at a slight angle (-8deg) like a hand-pressed stamp.

## Components

### Round strip (signature)
`RoundStrip.svelte`: one cell per round, grouped by game in played order, coloured by who won it (Hadoken Blue or Shoryuken Orange; Belt Raised when unknown). 22px wide (16px on phones), 14px tall, 2px gaps and corners, 8px between games, a "G1" caption under each game. Sits under the names on every set tab; its accessible label lists every round's winner by name.

### Result stamp
`ResultStamp.svelte`: an 80px circle (64px on phones) with a 3px Headband Red border, the score in the numeric face and "Won" or "Lost" under it in the display face, rotated -8deg. From player one's side. Shown at the top right of the set header on the story tabs (Summary, What to practise) when the set has a winner; data tabs keep the header compact.

### Numbered lessons
"What decided it" is a numbered list: a 1.6rem Headband Red numeral (numeric face) in a 2.2rem column beside each point in lead-size body text. Up to three points, most important first, so the numbers are a real sequence, not decoration.

### Panels
Belt Panel, 1px Belt Hairline border, 6px corners, 10px 12px padding, Title-style heading. No shadow.

### Which chart for which number
Pick the chart from what the number is, never from looks:

| The number is | Show it as | Component |
|---|---|---|
| A **rate** of each player's own chances (anti-aired 50%, converted 67%) | One bar per player, each on its own full 0-100% grey track | `PairColumns` (detected from a % format) |
| A **count or amount** (jump-ins faced 1.3 vs 2.2, seconds, damage) | One bar per player on a shared scale that starts at zero | `PairColumns` |
| A **share of one whole** that the two players split (decision presses, live time cornering) | One 100% split bar with a 50% mark | `ShareSplit`, or `StackBar pct` with a neutral middle |
| **Outcomes** of one player's chances (converted / missed / wrong route) | A stacked bar per player; parts coloured by meaning | `StackBar` |
| **Situations or categories** that are not players | Category colours in fixed order, grey for Other | `StackBar`, `DamagePie` |
| **Change over time** | A line per series | `MrChart` |

**The Honest Scale Rule.** Bars start at zero. Two percentages are never drawn as a split unless they add up to 100% of one thing. A rate always shows its 100% track so the empty part is visible.

### Paired bars
`PairColumns`: each stat is a label, player one's figure, two thin bars stacked (7px, 3px apart; blue above orange) and player two's figure, figures in the numeric face, the larger figure bold. A note under the table says how to read the bars when the table mixes rates and counts.

### Timestamped events
A two-column row: the timestamp in Round Timer Yellow (numeric face), the event in body text.

### Navigation
Pills in Belt Raised with Gi White text; the active page inverts (Gi White pill, Black Belt text; by day Day Ink pill, white text). Phones: the header scrolls away and sub-pages are one sideways row.

### Inputs
Belt Panel fill, Belt Hairline border, 6px corners; focus shows a 2px ring in the interactive accent (Gi White / Day Ink).

## Reports: the Dojo Board
Reports (coaching write-ups, Library > Reports) are the one place the Dojo Board look leads: the site direction keeps Dojo Board for "results stamp and lessons", and a report is all lessons.
- Each report is a stand-alone HTML file with its own stylesheet; the API restyles it when serving it (`api/app/report_theme.py`), so the files never need editing. A new report only needs the shared class vocabulary below to look right.
- **Wall and sheets:** the page is the desk wall (Black Belt by night, Belt Raised by day); every `<h2>` section directly in `<body>` or `<main>` becomes a paper sheet (#fbf8f1, ink #1b1a17, muted #5a5449, 4px corners, soft drop shadow). The title sheet carries a 6px Headband Red top rule.
- **Type:** Barlow Condensed 700 headings (title fluid 2-2.9rem, sections 1.75rem), Barlow body at 16px, JetBrains Mono for `.num` and code. Paper ink colours: red #b3261b, green #1d6b3c, blue #1d5fb0, orange #9c4507, gold #7d6200 (all 4.5:1+ on paper).
- **Numbered lessons:** every ordered list (outside the contents) gets Headband Red numerals in the numeric face; use `<ol>` only for a real order (priorities, steps).
- **Belts:** the contents list, `.chip` and `.flag` are black belts (ink pills with paper text); `.flag.u` is an orange belt.
- **Tallies:** tables have no grid, a 2px ink rule under the header (display face, no caps) and hairline rows; `.num` cells right-aligned.
- **Classes:** `.better`/`.good` green, `.worse`/`.bad` red (always with a word); `.verdict` a small tilted stamp; `.try` a practise card (red left edge), `.caveat` (gold edge), `.box` (ink edge); `.lede`, `.byline`, `.meta`, `.note`.
- Fonts come from `/fonts/` (copies of the @fontsource files); the report CSP allows `font-src 'self'` and nothing else external.

## Do's and Don'ts

### Do:
- **Do** keep player one Hadoken Blue and player two Shoryuken Orange on every set element.
- **Do** set measured figures and timestamps in JetBrains Mono with tabular figures.
- **Do** lead story pages with the result stamp and numbered lessons, and data pages with panels of instruments.
- **Do** keep text at least 4.5:1 against its background in both themes.
- **Do** make every comparison fit a 390px screen.

### Don't:
- **Don't** use Headband Red for chart series or decoration.
- **Don't** add shadows to panels or cards.
- **Don't** put long prose in the condensed or monospaced faces.
- **Don't** use tracked all-caps labels above headings.
- **Don't** show a result by colour alone; the stamp and chips always say won or lost.
