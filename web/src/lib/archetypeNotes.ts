// Hand-written notes for the Archetypes page, from the archetype reads in ranked sets (the page's default) as of the
// date below, all MR bands. The tables on the page are live; rewrite a note (and its date) when it stops matching them.
// 2026-11-27: generated reads recalibrated against the pool (obs-0038), so these notes were rewritten.
// 2026-12-03: these per-set reads are now called set styles (Fundamentalist kept as a set-style name; Footsies Enjoyer is the player archetype), and player
// archetypes (pooled over 5+ sets on one character, PLAYER_ARCH_NOTES at the end) were added.
export const ARCH_NOTES_AS_OF = '2026-11-27';

export type ArchNote = { archetype: string; body: string; why: string };
export const ARCH_NOTES: ArchNote[] = [
  {
    archetype: 'Aggressive',
    body: 'Still the most common ranked read, but no longer the default: 38% of player-sets (it was 59% before the recalibration), winning 46% of them. These players press early after blocking and on wake-up, use Drive Rush to take the turn, and jump more than their character usually does. They lean high-risk (3.5) and spendthrift (3.5) but only middling on Cash-in (3.1): they spend a lot, and a fair share of it goes into rushes and parries that don\'t land. They beat Defensive players (15 of 20) and split mirror matches (33 of 66), but lose to Balanced (29 of 66) and especially Footsies Enjoyer players (6 of 26).',
    why: 'Characters with fast Drive Rushes or strong pressure (Cammy, A.K.I., Juri, Ken) show up here most. Jumps are now judged against the character\'s norm, so a Cammy is no longer Aggressive just for dive kicking. Being behind in a set still pushes players this way.'
  },
  {
    archetype: 'Balanced',
    body: 'A third of ranked reads (32%), winning 49%. They block first, attack on purpose, and change what they do between games; they are a little more mindful than Aggressive players on defense and offense, take less risk (3.1 against 3.5), and take more ground (Space 3.6). They beat Aggressive (37 of 66) and Defensive players (12 of 19) but lose to Footsies Enjoyers (7 of 29). Balanced is the most common read at 2000+ (39% of reads there), where Balanced players won 28 of 41 sets.',
    why: 'A Balanced read usually means a player who knows when the matchup and the score call for offense and when for defense, which is why it grows with MR. Cammy, A.K.I. and Mai players show up here most.'
  },
  {
    archetype: 'Fundamentalist',
    body: 'Now a real group: 18% of ranked reads, with the best record by far, 61 of 81 sets won (75%), including 20 of 26 against Aggressive and 22 of 29 against Balanced players. They win exchanges with counter hits and punish counters without pressing more than most, take the least risk of the common reads (2.6), and score highest on Cash-in (4.1) and Space (3.8): their Drive and super go into hits that landed, and they keep the opponent cornered.',
    why: 'Read the record with care: landing counter hits is part of the definition and also comes with winning, and many of these reads are one strong Mai player (ll Moke ll) and high-MR sets (31 of 33 won at 1800-1999). It describes how strong ground players win: poke, whiff punish, punish everything, and spend only on confirmed hits.'
  },
  {
    archetype: 'Defensive',
    body: '13% of ranked reads and the worst record: 16 of 59 sets won (27%), 1 of 14 against Fundamentalists and 5 of 20 against Aggressive players. They press little, rarely Drive Rush, and spend the least (Resource use 2.1); they also give up the most ground (Space 2.5, the only archetype below the middle).',
    why: 'Usually not a chosen style: it shows up when a player is being run over and stops taking turns, or on characters whose plan waits for the opponent. Many Defensive reads are Mai players at high MR (they still won 9 of 21 at 2000+). Waiting works when it ends in a punish or an anti-air, which is the Footsies Enjoyer read; when it ends in blocking more pressure in the corner, it reads Defensive.'
  },
];

export const ARCH_GENERAL = [
  'A set style is a read on one player in one set, not a label on the player: the same player can be Aggressive against a zoner and Fundamentalist against a rushdown. Players with 4+ sets match their own usual set style in only about half of them, which is why player archetypes (above) pool all of a player\'s sets on one character instead.',
  'How a read is made (since 27 November 2026): per round, how often the player presses after blocking or on wake-up, how much Drive Rush pressure they use, and how often they jump compared with their character\'s average, against every other player in the database. The top 30% on that are Aggressive and the bottom 30% Defensive; players in the top 30% on counter hits and punish counters who aren\'t aggressive are Footsies Enjoyer; the rest are Balanced. Full reviews are read by hand with the same meanings.',
  'Reads lean for four reasons: the character\'s kit, the matchup, the score (losing game 1 often makes a player press more), and MR. In ranked, Aggressive is the most common read from 1600 to 1999; at 2000+ Balanced leads and Footsies Enjoyer and Defensive are a fifth each.',
  'Custom room and casual sets (the Other filter) are often training and can be lopsided. Small bands (Under Master, Below 1400) have few players, so their mixes are hints; the counts are shown next to every number.'
];

// Player archetypes (2026-12-03, tools/player_archetype.py): one per player per character, from 5+ sets on that character.
// Every behaviour is measured against that character's own average (a Guile isn't a Zoner just for having Sonic Boom;
// fireball volume is the one exception), then scored against each archetype's signature. Split-half checks put the
// same player in the same style 78-97% of the time, against about 50% for one set's read.
export const PLAYER_ARCH_AS_OF = '2026-12-03';
export type PlayerArchNote = { archetype: string; looks: string; beat: string };
export const PLAYER_ARCH_NOTES: PlayerArchNote[] = [
  { archetype: 'Rushdown', looks: 'Presses more buttons and Drive Rushes more than their character usually does: raw rushes, pressure cancels and combo cancels. Rarely parries on defense.',
    beat: 'Check the rush with lights and mediums, hold block through the cancels, and punish the whiffs that come with pressing a lot.' },
  { archetype: 'Footsies Enjoyer', looks: 'Wins the ground game: anti-airs, whiff punishes and perfect parries more than the character average, and whiffs little of their own.',
    beat: "Don't feed them whiffs or jumps. Get in with Drive Rush or plus-frame pressure instead of playing their footsies, and make them block." },
  { archetype: 'Space controller', looks: 'Takes ground and keeps it: Drive Reversals out of pressure, throws, and more time cornering the opponent than being cornered. Presses less on defense.',
    beat: "Don't give up space walking back; contest the middle and bait the Drive Reversal." },
  { archetype: 'Counter-puncher', looks: 'Presses on defense, often on reversal timing, and lands punish counters and counter hits off it.',
    beat: 'Frame-trap and delay: a short pause or a shimmy catches the button they press to take their turn back.' },
  { archetype: 'Observer', looks: 'Presses few buttons, Drive Rushes little and parries on defense: lets the opponent act first and learns from it (the observant player in the Economy of Buttons).',
    beat: 'Give them little to learn: change your patterns between rounds, and throw them, since they hold block a lot.' },
  { archetype: 'Wall', looks: 'Perfect parries and throw techs well above their character, almost never presses on defense, few counter hits.',
    beat: 'Shimmy and delay: a tech or a parry attempt that whiffs is free damage. Drive Impact and throw loops test them.' },
  { archetype: 'Maniac', looks: 'Takes big risks: wake-up reversals, Drive Impacts and OD gambles, pressing when minus, jumps and other neutral skips.',
    beat: 'Block and bait: hold the reversal, react to the Drive Impact, anti-air the jumps. Every gamble that misses is a big punish.' },
  { archetype: 'Zoner', looks: 'Keeps the opponent out: lots of fireballs, fewer Drive Rushes, anti-airs. Less aggressive than a Space controller, which is how most modern zoners play.',
    beat: 'Walk and block, perfect-parry or jump the fireball you read, and save Drive for the Drive Rush that gets you in.' },
  { archetype: 'Grappler', looks: 'Throws (command grabs included) far more than the character average.',
    beat: 'Jump or back-dash the grab you read, and keep them out of throw range with pokes.' },
  { archetype: 'Balanced', looks: 'Nothing stands out against the character average.',
    beat: 'Play your own game plan and look for their set-by-set habits instead.' },
];
