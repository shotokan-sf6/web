// About SHOTOKAN: the same text as the review dashboards' About tab (without "Which character I would play").
export type AboutItem = { section: string; title: string; body: string };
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
  "body": "Coach Juzzy for practical habits, Maj's Footsies Handbook for neutral, the FGC glossary for shared terms, character notes for what is normal for each character, and .shog's own coaching rules and theories on top (Plant and Harvest, the Economy of Buttons, read or react)."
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
  "section": "How I evaluate players",
  "title": "Spectra, not labels",
  "body": "Each player gets twenty 1-5 scores between two opposite ends: temperament on defense and on offense (impulsive to mindful), adaptability (inelastic to elastic), risk tolerance, initiative (reactive to proactive), composure, variety (which button after blocking, which non-risky wake-up option), resource use, cash-in (speculative to cashes in: how much of their Drive and super went into combos that landed), space (gives ground to takes ground), and since 3 December 2026 four style spectra: neutral (grounded to airborne: jumps), offense mix (strikes to throws), defense method (blocks to parries) and button economy (patient to busy: decision presses). Every score except composure, adaptability and variety is measured against the player's character, so a Cammy who jumps like an average Cammy reads as middle, not airborne. Composure, adaptability and variety describe one set (almost none of their spread is between players): they show on set pages and stay out of profile averages. Adaptability asks whether the opponent's best weapon in the first half of the set still worked in the second half. Since 4 December 2026 there are six more: press value (damage per decision press) and five movement spectra read from neutral frames in the captures: footwork rhythm (stutter-stepper to glider: direction changes against long stretches of walking), direction (advancer to retreater), neutral posture (crouched to upright), gap-closing (walks in to dashes or Drive Rushes in) and escape (holds ground to back-dasher). Initiative now only counts the share of neutral exchanges a player starts (forward walking moved to direction). Style labels name pairs of spectra when both lean clearly one way (1-2 or 4-5): Converter, Leaky spender, Banker and Hoarder (resource use and cash-in); Bully, Spammer, Observer-sniper and Passive (button economy and press value); Gambler, Grinder, Reversal gambler and Gun-shy (initiative and risk); Parry-masher, Masher, Reader and Holder (defensive temperament and defense method); Throw-looper, Shimmy player, Plus-frame presser and Stagger player (offense mix and offensive temperament); Herder, Walks into trouble, Controller and Pushed (direction and space); Neutral skipper, Air-skipper, Rusher and Footsie player (jumps and gap-closing); Slippery, Fencer, Bailer and Planted (footwork rhythm and escape). A player with none is Balanced, with their strongest lean, and a player who rarely crouches gets that as a tell (open to lows)."
 },
 {
  "section": "How I evaluate players",
  "title": "Where damage comes from",
  "body": "Every hit taken is tagged by what the player was doing (pressing at mid range, walking in, blocking and getting opened up, jumping, an unsafe move punished). The biggest bucket is usually the most useful thing to fix, because it's a habit rather than one bad moment."
 },
 {
  "section": "How I evaluate players",
  "title": "Archetypes",
  "body": "Two labels. A player archetype describes a player on one character, from all their sets on it (5 or more): Rushdown, Footsies Enjoyer, Space controller, Counter-puncher, Observer, Wall, Maniac, Zoner, Grappler or Balanced. Every behaviour is compared with that character's own average, so a Cammy isn't Rushdown just for being Cammy, and a Full review can overrule the numbers. A set style describes how someone played one set (Aggressive, Defensive, Fundamentalist or Balanced, set against everyone else in the database); it moves from set to set, which is why the player archetype pools them. The Archetypes page has what each looks like, how to play against it, and who is which."
 },
 {
  "section": "How I evaluate players",
  "title": "Chess or poker?",
  "body": "Each decision is judged by its type. A chess decision has a right answer (a punish, an anti-air): did they find it? A poker decision is a read: did it fit what the opponent had shown? Losing a good read isn't a mistake; winning a bad one isn't a plan."
 },
 {
  "section": "Top player habits",
  "title": "Don't get opened up on wake-up",
  "body": "Blocking is still the default, but across the reviewed sets winners don't hold block more often than losers. The difference is what happens on wake-up: winners take less of their damage there. Pick a wake-up option that fits what the attacker has shown (block, tech, a reversal you can afford) rather than the same one every time."
 },
 {
  "section": "Top player habits",
  "title": "Throw, and cash in your hits",
  "body": "The two clearest things winners do more of: they land more throws (2.0 a game to the loser's 1.3) and turn hits into damage with combo Drive Rush cancels (1.9 to 1.0). The throw is the one option that always gives a definite answer, so it belongs in the default offense."
 },
 {
  "section": "Top player habits",
  "title": "Punish everything that is punishable",
  "body": "Consistent players take every free punish and beat the opponent's buttons with their own: winners land more counter hits (5.9 a game to 4.7) and nearly twice the punish counters (0.8 to 0.4). It's the cheapest damage in the game and it changes what the opponent dares to do. The same goes for whiffs: winners convert 58% of the whiff-punish chances they get (a whiff with 15+ frames of recovery, in reach) against 48% for losers, and at 2000+ MR it's 61%."
 },
 {
  "section": "Top player habits",
  "title": "Make one adjustment at a time",
  "body": "The best players notice one pattern, change one thing, and check whether it worked. Elastic beats clever."
 },
 {
  "section": "Top player habits",
  "title": "Manage Drive and the clock",
  "body": "Keep enough Drive to defend, and spend it when it turns a hit into damage, position or a kill. Drive Reversal is mostly a losing player's tool (losers use it about twice as often): it costs 2 bars, is -6 if blocked, and usually only resets the situation, so blocking, a tech or a parry is often the cheaper answer."
 },
 {
  "section": "Top player habits",
  "title": "Finish the round when you can",
  "body": "A lethal chance is a combo where a route your character has landed in the database (same starter, position and range, within the Drive and super you had) would have killed. From 1800 MR up players convert 87% of them; below 1800, 79-80%. The dropped ones are mostly counter hits left unconfirmed, and nearly half needed no meter at all: when the opponent is low, any confirm wins the round (obs-0048)."
 },
 {
  "section": "Top player habits",
  "title": "Spend super before the round ends",
  "body": "Round winners spend about 1.1 bars of super a round; round losers 0.3, and most lost rounds end with 2 or more bars still in the gauge. A full gauge at the KO is damage that was never used. When a hit can carry into super and the round is close, cash it out."
 },
 {
  "section": "Top player habits",
  "title": "Keep the reads cheap",
  "body": "When they gamble, it's a low-cost gamble with a big payoff, and only after the opponent has shown the habit at least twice."
 },
 {
  "section": "What the data says",
  "title": "Winner vs loser, set by set",
  "body": "The traits page compares the winner and the loser of the same set, stat by stat, weighted by MR, so the opponent, matchup and day stay the same. As of 25 November 2026 that's 154 complete sets. The steadiest signals: resource use (winners are the bigger spender in 86% of sets, and they spend after hits), throws landed, combo Drive Rush cancels, counter hits and punish counters. Anti-airs, throw techs, burnouts and how often players hold block barely separate them; those track the matchup and the player more than winning. Three newer measures (27 November 2026, 268 finished sets) separate them as well: the set winner took more ground (the Space spectrum: more time cornering than cornered) in 76% of sets, put more of their Drive and super into hits that landed (Cash-in) in 68%, and adjusted more when the opponent's best weapon was working (Adaptability) in 53% against 29% the other way. Two defensive measures followed (28 November 2026, 291 sets): winners anti-aired 40% of the jump-ins they were free to answer against 31%, and converted 58% of their whiff-punish chances against 48%, but the clearer split is the other side: winners had their own whiffs punished less (1.3 a game against 1.9) in 65% of sets (obs-0040)."
 },
 {
  "section": "What the data says",
  "title": "Matchups can change the rules",
  "body": "Some characters change what defense costs. Against Arjun, blocked pressure leaves white health on your bar and his next hit cashes it all in: in every reviewed Arjun set, a quarter to a third of his damage came that way. Getting out of his turn is worth more than usual."
 },
 {
  "section": "What the data says",
  "title": "How well the reviews predict",
  "body": "Every review starts with a prediction written before the replay is analysed. Blind predictions picked the winner in 72% of 223 graded sets as of 27 November 2026: 39 of 41 at High confidence, 78% at Medium and 60% at Low. Simply picking the higher-MR player gets 71% of the 122 of those sets where both MRs are known, so the edge comes from the confident calls; close-MR sets stay coin flips. Low-confidence calls are still most useful for naming the factors that decide a set. Sets where the result was seen before the prediction was written, and incomplete sets, are left out."
 },
 {
  "section": "What the data says",
  "title": "Learning a character from a stronger player",
  "body": "Reviewing a high-level player of your character shows what to lab. Broski's A.K.I. (about 2,000 MR, 15 of 20 sets won) and Zastorial's (about 1,530 MR) won about as many neutral exchanges, but Broski threw twice as often and looped the throw after every knockdown: throws were a quarter of his damage and under a tenth of Zastorial's. Fireball Drive Rush paid for both, as long as the button after the first blocked one was a low or a throw (obs-0026, obs-0027). Move names come from the SuperCombo move lists, checked against each capture's inputs (obs-0028). A day after a written report, Zastorial's fireball and Drive habits had changed and his throws hadn't caught up (obs-0032); opponents rarely jumped out of Broski's throw loop, a read that a held wake-up jump always wins, because when they did he hit them 15 times out of 17 (obs-0031). For Mai, ll Moke ll's 43 sets show a top player who barely jumps and wins with low pokes, punishes and OD specials (obs-0033)."
 },
 {
  "section": "What the data says",
  "title": "What notable players do",
  "body": "Against their own opponents in the same sets (139 sets, a median of about 120 MR higher, so part of it is rank), the players flagged notable land more counter hits (2.3 a round to 1.7) and spend more of the round cornering than cornered (22% to 14% of live time); both held for every one of the six with enough sets. Most also throw more, put their Drive into combo cancels rather than cancels into a block, jump less and spend more super. Close punishes, throw techs and burnouts didn't separate them (obs-0039)."
 },
 {
  "section": "What the data says",
  "title": "Observations",
  "body": "Dated notes on what the data shows and how the model changed are on the Observations page. When a finding stops holding as sets are added, a new note revises the old one instead of rewriting history."
 }
];
