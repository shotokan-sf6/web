// Hand-written notes for the Archetypes page, from the archetype reads in ranked sets (the page's default) as of the
// date below, all MR bands. The tables on the page are live; rewrite a note (and its date) when it stops matching them.
// 2026-11-27: generated reads recalibrated against the pool (obs-0038), so these notes were rewritten.
// 2026-12-06: set-style notes refreshed from the ranked tables (2,098 player-sets).
// 2026-12-03: these per-set reads are now called set styles (Fundamentalist kept as a set-style name; Footsies Enjoyer is the player archetype), and player
// archetypes (pooled over 5+ sets on one character, PLAYER_ARCH_NOTES at the end) were added.
export const ARCH_NOTES_AS_OF = '2026-12-06';

export type ArchNote = { archetype: string; body: string; why: string };
export const ARCH_NOTES: ArchNote[] = [
  {
    archetype: 'Aggressive',
    body: 'About a quarter of ranked reads (26% of 2,098 player-sets), winning 54% of decided sets. These players press early after blocking and on wake-up, use Drive Rush to take the turn, and jump more than their character usually does. They lean high-risk (3.7) and spendthrift (3.7) but low on Cash-in (2.9): they spend a lot, and a fair share goes into rushes and parries that don\'t land. They beat Defensive players (79 of 95) and edge Balanced ones (80 of 140), but lose to Fundamentalists (52 of 146).',
    why: 'Characters with fast Drive Rushes or strong pressure (Luke, Cammy, Terry, Sagat, Ryu) show up here most. Jumps are judged against the character\'s norm, so a Cammy isn\'t Aggressive just for dive kicking. Being behind in a set still pushes players this way.'
  },
  {
    archetype: 'Balanced',
    body: 'The most common ranked read (28%), winning 44%. They block first, attack on purpose and change what they do between games; they take less risk than Aggressive players (3.2 against 3.7) and spend less. They beat Defensive players (76 of 109), lose a little to Aggressive ones (60 of 140) and lose badly to Fundamentalists (32 of 148). At 2000+ they are the second most common read (28%) and win 57% (108 of 189).',
    why: 'A Balanced read usually means a player who knows when the matchup and the score call for offense and when for defense. Cammy, Mai, Ryu and Luke players show up here most.'
  },
  {
    archetype: 'Fundamentalist',
    body: 'Over a quarter of ranked reads (27%) and the best record by far: 373 of 528 decided sets won (71%), including 94 of 146 against Aggressive, 116 of 148 against Balanced and 99 of 107 against Defensive players. They win exchanges with counter hits and punish counters without pressing more than most, take little risk (2.6), and score highest on Cash-in (3.9) with a high Space (3.6): their Drive and super go into hits that landed, and they keep the opponent cornered. It is the most common read at 2000+ (33%, 172 of 219 won).',
    why: 'Read the record with care: landing counter hits is part of the definition and also comes with winning, and many of these reads are notable players and high-MR sets. It describes how strong ground players win: poke, whiff punish, punish everything, and spend only on confirmed hits.'
  },
  {
    archetype: 'Defensive',
    body: '19% of ranked reads and the worst record: 83 of 363 decided sets won (23%), 8 of 107 against Fundamentalists and 16 of 95 against Aggressive players. They press little, rarely Drive Rush and spend the least (Resource use 2.2); they also give up the most ground (Space 2.4, the only style below the middle).',
    why: 'Usually not a chosen style: it shows up when a player is being run over and stops taking turns, or on characters whose plan waits for the opponent (C. Viper, Alex, Mai and Ryu show up most). Waiting works when it ends in a punish or an anti-air, which is the Fundamentalist read; when it ends in blocking more pressure in the corner, it reads Defensive.'
  },
];

export const ARCH_GENERAL = [
  'A set style is a read on one player in one set, not a label on the player: the same player can be Aggressive against a zoner and Fundamentalist against a rushdown. Players with 4+ sets match their own usual set style in only about half of them, which is why player archetypes (above) pool all of a player\'s sets on one character instead.',
  'How a read is made (since 27 November 2026): per round, how often the player presses after blocking or on wake-up, how much Drive Rush pressure they use, and how often they jump compared with their character\'s average, against every other player in the database. The top 30% on that are Aggressive and the bottom 30% Defensive; players in the top 30% on counter hits and punish counters who aren\'t aggressive are Footsies Enjoyer; the rest are Balanced. Full reviews are read by hand with the same meanings.',
  'Reads lean for four reasons: the character\'s kit, the matchup, the score (losing game 1 often makes a player press more), and MR. In ranked, the four styles are within a few points of each other from 1800 to 1999 (Fundamentalist 28%, Aggressive 26%, Balanced 25%, Defensive 21%); at 2000+ Fundamentalist leads (33%), then Balanced (28%), with Defensive and Aggressive about a fifth each.',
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
