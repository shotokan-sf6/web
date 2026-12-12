// Hand-written notes for the Stats by MR page, read from the band numbers for ranked sets (the page's default) as of
// the date below. The tables under them are live; when a note stops matching the table, rewrite the note (and its
// date) rather than the data.
export const NOTES_AS_OF = '2026-12-08';
export const NOTES_SAMPLE = 'ranked sets only: 2,563 player-sets with a known band (7 left out with MR unknown). Under Master is 106 player-sets (53 players) and Below 1400 is 63 (29 players), so read those two columns as hints. Every band from 1400 up has 200+ player-sets; 1800-1999 (754) and 2000+ (827) are the largest. Custom room and casual sets (the Other filter) are left out of the notes because training sets can be lopsided.';

export type Note = { topic: string; title: string; body: string };
export const NOTES: Note[] = [
  {
    topic: 'Button economy',
    title: 'Higher bands don\'t press more; each press earns more',
    body: 'Decision presses (new attacks started while nobody is in hitstun, blockstun or a knockdown) fall from about 14 a round below 1400 to 11.5-12.5 from 1400 up, and stay there. What climbs is what each press earns: about 575 damage a press at 1400-1599, 630-645 from 1600 to 1999 and 712 at 2000+. Damage taken a round falls from about 7,850 below 1800 to 7,370 at 1800-1999 and 6,690 at 2000+. Getting better is less about taking more turns than about getting more from the turns you take, and giving less away.'
  },
  {
    topic: 'Drive economy',
    title: 'More Drive spent, more of it on hits, fewer burnouts',
    body: 'Drive spent a round rises from about 6.3 bars at 1400-1599 to 7.3 at 2000+. OD use doesn\'t climb with it (1.5-2.0 bars a round from 1400 up; Below 1400 spends 3.1, the most of any band). Combo Drive Rush cancels jump at 1600: 0.7-0.8 a game below, 1.3-1.5 from 1600 up. Pressure cancels on block level off at about 1 a game from 1600 up, and raw Drive Rush rises from about 2.5 below 1400 to 3.5-3.6 from 1800. Burnouts fall in every band: 0.95 a game below 1400, about 0.65 at 1400-1699, 0.56 at 1800-1999 and 0.50 at 2000+. Super spent a round rises from about 0.5 to 0.85 bars, but about a third of lost rounds still end with a full super in every band.'
  },
  {
    topic: 'Offense, pressure and oki',
    title: 'Throws grow from 1800; pressure and oki are steady from 1400',
    body: 'Throws landed sit at about 1.45-1.65 a game from Below 1400 to 1700-1799, then rise to 1.84 at 1800-1999 and 1.92 at 2000+. Pressure is about 12-13% of damage dealt and oki 9-12% in every band from 1400 up; below 1400 two thirds of the damage comes from neutral. Punishes grow from 13% of damage below 1400 to about 20% from 1600 up. Counter hits stay near 4.5-5 a game, so higher bands don\'t land more of them; they get more from each hit and from the throw.'
  },
  {
    topic: 'Offense, pressure and oki',
    title: 'Lethal conversion steps up at 1800',
    body: 'Lethal chances (a combo where a route the character has landed would have killed, within the Drive and super the player had) convert 84-87% from 1400 to 1799, then 92.5% at 1800-1999 and 93.6% at 2000+. Under Master converts 76%. Counter hits are the chances dropped most (see obs-0048).'
  },
  {
    topic: 'Neutral',
    title: 'Whiff punishing and block punishing climb; jump-ins get through less',
    body: 'Updated 2026-12-12, after whiffed throws were split out of whiff punishes. The share of whiff-punish chances converted (a whiffed ground normal with 15+ frames of recovery, in reach, while free) goes from about 12% below 1400 to 24% at 1400-1599, 25-27% from 1600 to 1799, 30% at 1800-1999 and 33% at 2000+. Getting your own whiffs punished barely changes (0.34-0.42 a round in every band). Close block punish windows punished go from 46% under Master and 69-70% below 1600 to 66-74% at 1600-1799, 76% at 1800-1999 and 79% at 2000+. The anti-air rate on jump-ins a player was free to answer climbs from 28-30% below 1400 to 34% at 1400-1599, 36-39% at 1600-1799, 41% at 1800-1999 and 44% at 2000+, and jump-ins that hit a free player fall from 0.33 a round under Master to 0.14 at 1400-1599 and 0.09 from 1800 up.'
  },
  {
    topic: 'Offense, pressure and oki',
    title: 'Shimmy punishes (whiffed throw techs punished) jump at 1700',
    body: 'Added 2026-12-12. A whiffed throw tech (pressed out of blockstun or on wake-up) that gets punished is a shimmy punish, now its own row next to throws. It goes from 0.05-0.08 a round below 1600 to 0.11 at 1600-1699 and 0.22 at 1700-1799, then 0.16 from 1800 up. When the punisher was free with 15+ frames to act, about half get punished below 1400, 73% at 1400-1599 and 83-90% from 1600 up. Whiffed offensive throws punished stay at 0.05-0.09 a round in every band. Your own throw techs getting punished rises with the band too (0.07-0.08 below 1400 to 0.12-0.21 from 1400 up), since higher bands shimmy more.'
  },
  {
    topic: 'Defense',
    title: 'Higher bands press less on wake-up and parry more',
    body: 'Pressing a button on wake-up falls in every band, from about 34-35% below 1400 to 32% at 1400-1599, 29% at 1700-1799, 26% at 1800-1999 and 24% at 2000+. Holding block after a blocked string sits at about 19.5% from 1400 to 1799 and 22% from 1800 up; holding block on wake-up rises less (19-20% to 21-22%). Perfect parries double at 1800: 0.3-0.4 a game below, 0.63-0.65 from 1800 up. Anti-airs and throw techs barely change. By damage-taken lens, higher bands lose a larger share of a smaller total to being opened up while blocking (about 9.5% below 1600, 11-12% from 1700 up) and to pressing after their turn ended, and much less to being jumped in on (10% below 1600, 6% from 1600 up). Their losses come from honest guesses, not from punished jumps.'
  },
  {
    topic: 'Spectra',
    title: 'Mindful offense, spending and cashing in rise with MR',
    body: 'Temperament (offense) climbs in every band from 1400 up: 2.5 at 1400-1599, 3.1 at 1700-1799, 3.3 at 1800-1999 and 3.45 at 2000+ (mindful). Temperament (defense) moves from about 2.6-2.8 below 1800 to 3.1 from 1800 up. Resource use (2.8 to 3.4), Cash-in (2.8 to 3.5) and Press value (3.1 to 3.55) rise from 1400-1599 to 2000+. Risk tolerance eases from 3.3 to 2.7, and Footwork rhythm (2.4 at 2000+ against 3.3 at 1400-1599) and the Neutral spectrum (3.6 to 2.7) fall. Composure and Adaptability barely change across bands, so they describe the player more than the level.'
  },
  {
    topic: 'Archetypes',
    title: 'Every set style wins more at 2000+; waiting only pays at the top',
    body: 'Set styles in ranked (v2 from 8 Dec 2026, built from choices, not results): Fundamentalist wins 61-75% of its sets in every band. Aggressive is the most common read below 1800 (33-38%) and wins 40-43% there, 55% at 1800-1999 and 64% at 2000+. Defensive wins 23-37% below 2000 and 56% at 2000+, where it is the most common read (32%). Balanced wins 38-45% below 2000 and 57% at 2000+.'
  },
];
