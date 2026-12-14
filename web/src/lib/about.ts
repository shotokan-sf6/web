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
  "section": "How I evaluate players",
  "title": "Spectra, not labels",
  "body": "Each player gets twenty 1-5 scores between two opposite ends: temperament on defense and on offense (impulsive to mindful), adaptability (inelastic to elastic), risk tolerance, initiative (reactive to proactive), composure, variety (which button after blocking, which non-risky wake-up option), resource use, cash-in (speculative to cashes in: how much of their Drive and super went into combos that landed), space (gives ground to takes ground), and since 3 December 2026 four style spectra: neutral (grounded to airborne: jumps), offense mix (strikes to throws), defense method (blocks to parries) and button economy (patient to busy: decision presses). Every score except composure, adaptability and variety is measured against the player's character, so a Cammy who jumps like an average Cammy reads as middle, not airborne. Composure, adaptability and variety describe one set (almost none of their spread is between players): they show on set pages and stay out of profile averages. Adaptability asks whether the opponent's best weapon in the first half of the set still worked in the second half. Since 4 December 2026 there are six more: press value (damage per decision press) and five movement spectra read from neutral frames in the captures: footwork rhythm (stutter-stepper to glider: direction changes against long stretches of walking), direction (advancer to retreater), neutral posture (crouched to upright), gap-closing (walks in to dashes or Drive Rushes in) and escape (holds ground to back-dasher). Initiative now only counts the share of neutral exchanges a player starts (forward walking moved to direction). Style labels name pairs of spectra when both lean clearly one way (1-2 or 4-5): Converter, Loose spender, Banker and Hoarder (resource use and cash-in); Bully, Volume presser, Observer-sniper and Quiet (button economy and press value); Gambler, Grinder, Reversal gambler and Cautious (initiative and risk); Early parrier, Early presser, Reader and Holder (defensive temperament and defense method); Throw-looper, Shimmy player, Plus-frame presser and Stagger player (offense mix and offensive temperament); Herder, Cornered advancer, Controller and Pushed back (direction and space); Neutral skipper, Air-skipper, Rusher and Footsie player (jumps and gap-closing); Slippery, Fencer, Bailer and Planted (footwork rhythm and escape). A player with none is Balanced, with their strongest lean, and a player who rarely crouches gets that as a tell (open to lows)."
 },
 {
  "section": "How I evaluate players",
  "title": "Where damage comes from",
  "body": "Every hit taken is tagged by what the player was doing (pressing at mid range, walking in, blocking and getting opened up, jumping, an unsafe move punished). The biggest bucket is usually the most useful thing to fix, because it's a habit rather than one bad moment."
 },
 {
  "section": "How I evaluate players",
  "title": "Archetypes",
  "body": "Two labels. A player archetype describes a player on one character, from all their sets on it (10 or more): Rushdown, Observer, Counter-puncher, Wall, Maniac, Footsies Enjoyer, Space controller, Zoner, Grappler, Throw-heavy or Balanced, or two of them (\"A / B\") when the player sits between them. Every behaviour is compared with that character's own average and with players in the same MR band, so a Cammy isn't Rushdown just for being Cammy and a Diamond player isn't a Maniac for playing like most Diamond players; a Full review can overrule the numbers. A set style describes how someone played one set (Aggressive, Defensive, Fundamentalist or Balanced, set against everyone else in the database, from the choices they made rather than whether they won); it moves from set to set, which is why the player archetype pools them. The Archetypes page has what each looks like, how to play against it, and who is which."
 },
 {
  "section": "How I evaluate players",
  "title": "Chess or poker?",
  "body": "Each decision is judged by its type. A chess decision has a right answer (a punish, an anti-air): did they find it? A poker decision is a read: did it fit what the opponent had shown? Losing a good read isn't a mistake; winning a bad one isn't a plan."
 },
 {
  "section": "Top player habits",
  "title": "Don't get opened up on wake-up",
  "body": "Blocking is still the default, but across the reviewed sets winners don't hold block more often than losers. The difference is what happens on wake-up: winners take less of their damage there. Pick a wake-up option that fits what the attacker has shown (block, tech, a reversal you can afford) rather than the same one every time. Invincible reversals don't separate winners from losers (about 5.7% of wake-ups for both); notables use them on about 5% of wake-ups, a little more when the attacker has committed to a meaty or a Drive Rush, and after one gets baited they rarely do it again straight away (obs-0062)."
 },
 {
  "section": "Top player habits",
  "title": "Throw, and cash in your hits",
  "body": "The two clearest things winners do more of: they land more throws (2.06 a game to the loser's 1.52) and turn hits into damage with combo Drive Rush cancels (1.65 to 0.92). The throw is the one option that always gives a definite answer, so it belongs in the default offense."
 },
 {
  "section": "Top player habits",
  "title": "Punish everything that is punishable",
  "body": "Consistent players take every free punish and beat the opponent's buttons with their own: winners land more counter hits (5.5 a game to 4.2, in 74% of sets) and nearly twice the punish counters (0.83 to 0.45). It's the cheapest damage in the game and it changes what the opponent dares to do. The same goes for whiffs: winners convert 58% of the whiff-punish chances they get (a whiff with 15+ frames of recovery, in reach) against 48% for losers, and at 2000+ MR it's 61%."
 },
 {
  "section": "Top player habits",
  "title": "Make one adjustment at a time",
  "body": "The best players notice one pattern, change one thing, and check whether it worked. Elastic beats clever."
 },
 {
  "section": "Top player habits",
  "title": "Oki: give the defender nothing to hit",
  "body": "After a knockdown, notable Cammys and Mais win about as many oki exchanges as other players of the character but lose far fewer (13% against 17% for Cammy, 10% against 15% for Mai). They meaty-throw more and meaty-light less, stop and walk back about a quarter of the time when the first meaty is blocked, throw the player who Drive Parried on the last wake-up, and (Mai) start with a meaty 4HK and cover the wake-up with a fan. They aren't more random: everyone repeats an oki option only 11-23% of the time. The difference is picking the option that beats what the defender just showed (obs-0063)."
 },
 {
  "section": "Top player habits",
  "title": "Manage Drive and the clock",
  "body": "Keep enough Drive to defend, and spend it when it turns a hit into damage, position or a kill. Drive Reversal splits in two. On wake-up it's a losing player's habit (losers do it 0.051 times a round to the winner's 0.030): a guess that's -6 if it's blocked. In blockstun it's even between winners and losers, and aimed at the right string it nearly always works: against a pressure Drive Rush cancel or a blocked special that keeps the attacker's turn it hits 93-94% of the time, while against lights and mediums about half get blocked. Notables keep about 4 bars when they spend it (obs-0062)."
 },
 {
  "section": "Top player habits",
  "title": "Finish the round when you can",
  "body": "A lethal chance is a combo where a route your character has landed in the database (same starter, position and range, within the Drive and super you had) would have killed. From 1800 MR up players convert 87% of them; below 1800, 79-80%. The dropped ones are mostly counter hits left unconfirmed, and nearly half needed no meter at all: when the opponent is low, any confirm wins the round (obs-0048). Since 8 December 2026 a miss is split into a missed confirm (one button that hit with nothing after it; a light, 2MK, fireball or Drive Impact doesn't count) and a wrong route (a combo that went another way), and routes that end in a super count."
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
  "body": "The traits page compares the winner and the loser of the same set, stat by stat, weighted by MR, so the opponent, matchup and day stay the same. As of 6 December 2026 that's 1,105 complete sets. The steadiest signals: damage per decision press (the winner is higher in 85% of sets, 750 to 510), the corner (76%), counter hits (74%), combo Drive Rush cancels (73%), punish counters (69%), throws landed and the whiff-punish rate (65%). Resource use is the widest spectrum gap, and winners spend after hits (Cash-in). Throw techs, pressure Drive Rush cancels, how often players hold block and invincible reversals barely separate them; those track the matchup and the player more than winning. Burnouts lean to the loser (the winner burns out more in only 44% of sets with a difference), and the wake-up Drive Reversal is a loser's habit while the one in blockstun is even (obs-0061, obs-0062)."
 },
 {
  "section": "What the data says",
  "title": "Matchups can change the rules",
  "body": "Some characters change what defense costs. Against Arjun, blocked pressure leaves white health on your bar and his next hit cashes it all in: in every reviewed Arjun set, a quarter to a third of his damage came that way. Getting out of his turn is worth more than usual."
 },
 {
  "section": "What the data says",
  "title": "How well the reviews predict",
  "body": "Every review starts with a prediction written before the replay is analysed. As of 6 December 2026, blind predictions picked the winner in 68% of 945 graded sets, and 88% of the 206 High-confidence calls. Simply picking the higher-MR player gets 67% of the 885 sets where both MRs are known, so the edge comes from the confident calls; close-MR sets stay coin flips. Low-confidence calls are still most useful for naming the factors that decide a set. Sets where the result was seen before the prediction was written, and incomplete sets, are left out (obs-0061)."
 },
 {
  "section": "What the data says",
  "title": "Learning a character from a stronger player",
  "body": "Reviewing a high-level player of your character shows what to lab. Broski's A.K.I. (about 2,000 MR, 15 of 20 sets won) and Zastorial's (about 1,530 MR) won about as many neutral exchanges, but Broski threw twice as often and looped the throw after every knockdown: throws were a quarter of his damage and under a tenth of Zastorial's. Fireball Drive Rush paid for both, as long as the button after the first blocked one was a low or a throw (obs-0026, obs-0027). Move names come from the SuperCombo move lists, checked against each capture's inputs (obs-0028). A day after a written report, Zastorial's fireball and Drive habits had changed and his throws hadn't caught up (obs-0032); opponents rarely jumped out of Broski's throw loop, a read that a held wake-up jump always wins, because when they did he hit them 15 times out of 17 (obs-0031). For Mai, ll Moke ll's 43 sets show a top player who barely jumps and wins with low pokes, punishes and OD specials (obs-0033)."
 },
 {
  "section": "What the data says",
  "title": "What notable players do",
  "body": "Against their own opponents in the same sets, the players flagged notable (25 with 5 or more sets against non-notable opponents, as of 6 December 2026) land more counter hits and do more damage per press (24 of 25 each), corner more than they're cornered and spend more super (23 of 25), and throw more and use more combo Drive Rush cancels (19 of 25). Only 6 of 25 burn out more than their opponents. Part of it is rank (notables average about 120 MR above their opponents), and the edges shrink to almost nothing between evenly matched high-MR players (Dogura, obs-0061). On defense they Drive Reverse in blockstun rather than on wake-up, and on offense they lose fewer oki exchanges (obs-0062, obs-0063)."
 },
 {
  "section": "What the data says",
  "title": "Observations",
  "body": "Dated notes on what the data shows and how the model changed are on the Observations page. When a finding stops holding as sets are added, a new note revises the old one instead of rewriting history."
 },
 {
  "section": "Thanks",
  "title": "Thank you",
  "body": "SHOTOKAN wouldn't exist without the people who play, test and talk Street Fighter with .shog: the training partners in the AZFGC (Arizona FGC); the Newbie Fight Club players, for helping beta test it; and E.X. Dojo, for data gathering, discussion and training."
 }
];
