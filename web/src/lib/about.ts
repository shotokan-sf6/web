// About SHOTOKAN: the site's About page (the review dashboards it was first written for were retired 2026-11-25).
// Findings with numbers live on their own pages (Stats by MR, What winners do differently, Archetypes, Observations); keep this page to how SHOTOKAN works and thinks.
export type AboutItem = { section: string; title: string; body: string; href?: string };
export const ABOUT: AboutItem[] = [
 {
  "section": "SHOTOKAN as a model",
  "title": "What SHOTOKAN is",
  "body": "SHOTOKAN is .shog's replay-review system. A REFramework script records both players' game state on every frame of a replay (moves, HP, Drive, super, positions, inputs, hitstun and blockstun). An analyzer turns that into hits, situations, timings, Drive economy and parries; a SQLite database keeps every reviewed set; and reviews like this one read it through a set of coaching lenses."
 },
 {
  "section": "SHOTOKAN as a model",
  "title": "What it measures, and what it can't",
  "body": "It measures exactly: damage, hit types, counter hits, anti-airs, throws, techs, Drive spent and lost, burnouts, timings after blocking and on wake-up, how long each player spends cornered, and every combo's route (with DR for a 1-bar Drive Rush and DRC for a Drive Rush cancel). Damage is the permanent life a hit takes, so when a hit cashes in white (recoverable) health, such as after Arjun's blocked pressure or a Drive Reversal, that counts too. It can't see intent. When the review says why something happened, that's a read on the data, and it says how confident it is."
 },
 {
  "section": "SHOTOKAN as a model",
  "title": "The lenses",
  "body": "Coach Juzzy for practical habits, Maj's Footsies Handbook for neutral, the FGC glossary for shared terms, character notes for what is normal for each character, and .shog's own coaching rules and theories on top (Structure and Conditioning, the Economy of Buttons, read or react)."
 },
 {
  "section": "How I view the game",
  "title": "Read or react",
  "body": "Most of SF6 is decided by reads, not reactions. Oki and pressure are almost always reads, because things happen faster than the 12-15 frames a human needs to react. Reactions belong to moments when you aren't committed yet: a shimmy, a wait at mid range, blocking."
 },
 {
  "section": "How I view the game",
  "title": "Risk should match the skill gap",
  "body": "If you can win without risk, don't take it: that's what consistency is. Even matches turn into more reads. The underdog has to take risks, but in the right spots: after a shown habit, or when one hit swings the round."
 },
 {
  "section": "How I view the game",
  "title": "Drive is a second health bar",
  "body": "Drive decides who gets to act. What matters is what it buys: winners spend more Drive than losers, but they spend it after a hit (combo Drive Rush cancels) or cheaply from neutral (raw Drive Rush), not on 3-bar cancels into a blocked string. Burning out on its own doesn't separate winners from losers, and a burnout spent on a combo that kills isn't counted at all."
 },
 {
  "section": "How I view the game",
  "title": "Make one adjustment at a time",
  "body": "The best players notice one pattern, change one thing, and check whether it worked. Elastic beats clever."
 },
 {
  "section": "How I view the game",
  "title": "Matchups can change the rules",
  "body": "Some characters change what defense costs. Against Arjun, blocked pressure leaves white health on your bar and his next hit cashes it all in, so getting out of his turn is worth more than usual. Judge a habit against the matchup, not only against the player's usual game."
 },
 {
  "section": "How I evaluate players",
  "title": "Spectra, not labels",
  "body": "Each player gets 1-5 scores between two opposite ends, each measured against the player's character, so a Cammy who jumps like an average Cammy reads as middle, not airborne. Since an audit on 17 December 2026 (which scores describe a player rather than who won) a profile shows fourteen: temperament on defense (presses at once to waits) and on offense (keeps pressing to pauses), risk tolerance, initiative (reactive to proactive), jumping (grounded to airborne), offense mix (strikes to throws), defense method (blocks to parries), button economy (patient to busy: decision presses, qualified by the damage each press does), poke volume (few pokes to poke-heavy) and five movement spectra read from neutral frames in the captures: footwork rhythm, direction (advancer to retreater), neutral posture, gap-closing and escape. Three more show on set pages only: variety, space and Drive spending (saves to spends, qualified by how much of it went into combos that landed), because they mostly follow who won or add little. Composure and adaptability were dropped: they were noise as player traits. A player page leads with the two or three scores furthest from the middle, in words."
 },
 {
  "section": "How I evaluate players",
  "title": "Where damage comes from",
  "body": "Every hit taken is tagged by what the player was doing (pressing at mid range, walking in, blocking and getting opened up, jumping, an unsafe move punished). The biggest bucket is usually the most useful thing to fix, because it's a habit rather than one bad moment."
 },
 {
  "section": "How I evaluate players",
  "title": "Archetypes",
  "body": "Two labels. A player archetype describes a player on one character, pooled from 10 or more sets and compared with that character's average and the player's MR band; a set style describes how someone played one set. The Archetypes page has what each looks like, how to play against it, and who is which."
 },
 {
  "section": "How I evaluate players",
  "title": "Chess or poker?",
  "body": "Each decision is judged by its type. A chess decision has a right answer (a punish, an anti-air): did they find it? A poker decision is a read: did it fit what the opponent had shown? Losing a good read isn't a mistake; winning a bad one isn't a plan."
 },
 {
  "section": "Where to find the findings",
  "title": "MR bands",
  "body": "What changes from one MR band to the next, and what the next step up looks like for your band.",
  "href": "/analysis/mr-bands"
 },
 {
  "section": "Where to find the findings",
  "title": "What winners do differently",
  "body": "The winner and the loser of the same set compared stat by stat, so the opponent, matchup and day stay the same.",
  "href": "/analysis/traits"
 },
 {
  "section": "Where to find the findings",
  "title": "Archetypes",
  "body": "Each player archetype: what it looks like in the data, how to play against it, and who is which.",
  "href": "/analysis/archetypes"
 },
 {
  "section": "Where to find the findings",
  "title": "Observations",
  "body": "Dated notes on what the data shows and how the model changed. When a finding stops holding as sets are added, a new note revises the old one instead of rewriting history.",
  "href": "/analysis/observations"
 },
 {
  "section": "Thanks",
  "title": "Thank you",
  "body": "First, the AZFGC (Arizona FGC), the community SHOTOKAN grew out of. Then Satorha and LFH, for being training partners, and Juzzy, whose coaching shaped how the model reads the game. And Newbie Fight Club and E.X. Dojo, for their contributions of data and feedback about the project."
 }
];
