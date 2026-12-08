// Hand-written notes for the Archetypes page, from the archetype reads in ranked sets (the page's default) as of the
// date below, all MR bands. The tables on the page are live; rewrite a note (and its date) when it stops matching them.
// 2026-11-27: generated reads recalibrated against the pool (obs-0038), so these notes were rewritten.
// 2026-12-06: set-style notes refreshed from the ranked tables (2,098 player-sets).
// 2026-12-03: these per-set reads are now called set styles (Fundamentalist kept as a set-style name; Footsies Enjoyer is the player archetype), and player
// archetypes (pooled over 5+ sets on one character, PLAYER_ARCH_NOTES at the end) were added.
// 2026-12-08: set styles v2 (choices, not results: Fundamentalist no longer uses counter hits) and notes rewritten from 2,368 ranked player-sets.
export const ARCH_NOTES_AS_OF = '2026-12-08';

export type ArchNote = { archetype: string; body: string; why: string };
export const ARCH_NOTES: ArchNote[] = [
  {
    archetype: 'Aggressive',
    body: '29% of ranked reads (687 of 2,368 decided player-sets), winning 52%. These players press early after blocking and on wake-up, use Drive Rush to take the turn, and jump more than their character usually does. They lean high-risk (Risk tolerance 3.6) and spend the most (Resource use 3.6) with a middling Cash-in (2.9). They beat Defensive players (136 of 208) and lose to Fundamentalists (34 of 99). Aggression pays more higher up: 40-43% of these sets won below 1800, 64% at 2000+.',
    why: "Characters with fast Drive Rushes or strong pressure (Luke, Cammy, Sagat, Ryu, Ken, Juri) show up here most. Jumps are judged against the character's norm, so a Cammy isn't Aggressive just for dive kicking. Being behind in a set also pushes players this way."
  },
  {
    archetype: 'Balanced',
    body: 'The most common ranked read (31%), winning 47%. In the middle on pressing, Drive Rush and jumping, and not in the top 30% on fundamentals. About even with Aggressive (116 of 229) and Defensive players (94 of 189), and well behind Fundamentalists (30 of 111). It wins 57% at 2000+ and 38-45% below that.',
    why: 'A Balanced read usually means a player who mixes offense and defense without leaning hard either way. Cammy, Ryu, Mai and Luke players show up here most.'
  },
  {
    archetype: 'Defensive',
    body: '26% of ranked reads, winning 42%. They press little after blocking and on wake-up, rarely Drive Rush, take the least risk (2.4) and spend the least (Resource use 2.6), but their hits are worth the most (Cash-in 3.6, Press value 3.4). It is the losing style at low MR (23% of sets won at 1600-1799) and a winning one at 2000+ (56%), where it is also the most common read (32%).',
    why: 'Waiting is a plan for some characters (C. Viper, Mai, Kimberly) and a symptom for others: a player being run over stops taking turns. The MR split shows which: at the top, Defensive players wait for a punish; lower down they wait and get opened up. Until 8 Dec 2026 this style won only 20%, because the old Fundamentalist rule took the low-pressing winners out of it.'
  },
  {
    archetype: 'Fundamentalist',
    body: '14% of ranked reads, winning 69%: 65 of 99 against Aggressive, 81 of 111 against Balanced and 56 of 73 against Defensive players. Middling aggression with few whiffs for the buttons they press and a high anti-air rate; the highest Press value (3.8) and a high Cash-in (3.6) and Space (3.5). It wins 61-75% in every band.',
    why: 'Since 8 Dec 2026 the style is built from choices (whiffing little, anti-airing) instead of counter hits, which mostly record who won. The record is still the best of the four because clean fundamentals come with skill, so read it as "plays clean" rather than a style that wins by itself. Juri, Akuma, Mai, Ryu and Luke players show up here most.'
  },
];

export const ARCH_GENERAL = [
  "A set style is a read on one player in one set, not a label on the player: the same player can be Aggressive against a zoner and Defensive against a rushdown. Player archetypes (above) pool all of a player's sets on one character instead.",
  "How a read is made (v2, 8 December 2026): aggression = how often the player presses after blocking or on wake-up, how much Drive Rush pressure they use, and how often they jump compared with their character's average, against every other player in the database; fundamentals = few whiffs per button pressed and the anti-air rate. The top 30% on aggression are Aggressive and the bottom 30% Defensive; players in the top 30% on fundamentals with middling aggression are Fundamentalist; the rest are Balanced. Nothing in the rule depends on landing hits, so a style describes how someone played, not whether they won. Hand-written Full-review reads keep the reviewer's label.",
  "Reads lean for four reasons: the character's kit, the matchup, the score (losing game 1 often makes a player press more), and MR. In ranked, Aggressive is the most common read below 1800 (33-38%); from 1800 up, Defensive and Balanced lead (30-32% each) and every style wins more often.",
  'Custom room and casual sets (the Other filter) are often training and can be lopsided. Small bands (Under Master, Below 1400) have few players, so their mixes are hints; the counts are shown next to every number.'
];

// Player archetypes (v2, 2026-12-08, tools/player_archetype.py): one per player per character, from 10+ sets on that character.
// Every behaviour is measured against that character's own average and the player's MR band (fireball volume is the one
// exception), then scored against each archetype's signature. Signatures use only behaviours that repeat between halves of
// a player's sets and don't share them, so archetypes don't compete for the same players. The label is the winner across
// 100 resamples of the player's sets; "A / B" when B wins at least a fifth. Review: work/archetypes-2026-12-08/findings.md.
export const PLAYER_ARCH_AS_OF = '2026-12-08';
export type PlayerArchNote = { archetype: string; looks: string; beat: string };
export const PLAYER_ARCH_NOTES: PlayerArchNote[] = [
  { archetype: 'Rushdown', looks: 'Presses more buttons and Drive Rushes more than their character usually does at their level: raw rushes, pressure cancels and combo cancels.',
    beat: 'Check the rush with lights and mediums, hold block through the cancels, and punish the whiffs that come with pressing a lot.' },
  { archetype: 'Observer', looks: 'The other end of Rushdown: presses few buttons and Drive Rushes little, letting the opponent act first and learning from it (the observant player in the Economy of Buttons).',
    beat: 'Give them little to learn: change your patterns between rounds, and throw them, since they hold block a lot.' },
  { archetype: 'Counter-puncher', looks: 'Presses on defense, often on reversal timing, and lands counter hits and punish counters off it.',
    beat: 'Frame-trap and delay: a short pause or a shimmy catches the button they press to take their turn back.' },
  { archetype: 'Wall', looks: 'The other end of Counter-puncher: holds block and parries instead of pressing on defense.',
    beat: 'Throw them and shimmy: a parry or a held block loses to throws, and a tech that whiffs is free damage. Drive Impact tests them too.' },
  { archetype: 'Maniac', looks: 'Takes big risks for their level: wake-up reversals, Drive Impacts and OD gambles, jumps and other neutral skips.',
    beat: 'Block and bait: hold the reversal, react to the Drive Impact, anti-air the jumps. Every gamble that misses is a big punish.' },
  { archetype: 'Footsies Enjoyer', looks: 'Whiffs little of their own, anti-airs and whiff punishes more than their character usually does.',
    beat: "Don't feed them whiffs or jumps. Get in with Drive Rush or plus-frame pressure instead of playing their footsies, and make them block." },
  { archetype: 'Space controller', looks: 'Holds more of the screen than their character usually does (pushes the opponent toward the corner) and Drive Reversals out of pressure. Holding ground also comes with winning, so read it alongside the record.',
    beat: "Don't give up space walking back; contest the middle and bait the Drive Reversal." },
  { archetype: 'Zoner', looks: 'Lots of fireballs (counted against everyone, since zoning is partly the kit) and anti-airs.',
    beat: 'Walk and block, perfect-parry or jump the fireball you read, and save Drive for the Drive Rush that gets you in.' },
  { archetype: 'Grappler', looks: 'Throws far more than their character usually does, on a character with a command grab (Zangief, Manon, Lily, Alex, E. Honda).',
    beat: 'Jump or back-dash the grab you read, and keep them out of throw range with pokes.' },
  { archetype: 'Throw-heavy', looks: 'Throws far more than their character usually does, on a character without a command grab.',
    beat: 'Tech the throw they go to most (and only that one), and shimmy back when they walk up: a throw that whiffs is a punish.' },
  { archetype: 'Balanced', looks: 'Nothing stands out against their character and level.',
    beat: 'Play your own game plan and look for their set-by-set habits instead.' },
];
