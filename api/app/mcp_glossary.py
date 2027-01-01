"""SHOTOKAN's vocabulary for the MCP server (2026-12-03): served as MCP resources (shotokan://glossary/<topic>) and through the
`glossary` tool for clients that don't read resources, and as the site's Glossary page (/glossary, 2026-12-04). Keep it in step with the tools' definitions (skill-refs
shared-core-player-spectra.md, shared_core_analyze.py lenses) and the site's About and Archetypes pages."""

GLOSSARY = {
    "terms": """# SHOTOKAN terms
- **Set:** one match between two players: a ranked FT2 (first to two games), or a block of custom-room games against the same opponent.
- **Game / round:** a set has games; a game has rounds (first to two). Timestamps are written G1 R2 @77: game 1, round 2, round timer 77 (it counts down from 99).
- **Set key:** the set's id, its replay IDs joined with `_`.
- **Quick / Full / Tournament review:** Quick = generated from the capture data only; Full = hand-written story, habits, gameplans and fixes on top; Tournament = Full plus a decision audit.
- **Blind prediction:** written before any capture or video of the set is opened, then graded.
- **Notable player:** flagged as a strong / pro player worth studying. Other flags: countries and communities (E.X. Dojo, FightRise, Newbie Fight Club, AZFGC, OG), and `clown` (shown as "bozo": left a ranked set after one game; a cosmetic badge that says nothing about skill).
- **Rank labels:** below Master the league only ("Diamond"); Master with an MR ("1850 MR"); "MR unknown" when the replay has none.
- **Decision press:** a new button, special, super or throw while the opponent isn't being hit, knocked down or getting up. Damage per press = damage dealt / decision presses (the Economy of Buttons).
- **Drive Rush classes:** raw drive rush (from neutral, 1 bar; Drive Parry > Drive Rush is raw even inside a blockstring); pressure drive rush cancel (from a blocked normal, 3 bars); combo drive rush cancel (inside a combo, 3 bars). Raw Drive Rush is fairly low risk; it's a leak only when it keeps getting checked and the player doesn't adjust.
- **Throw vs throw tech:** a throw is offensive (trying to throw); a throw tech is defensive (pressing throw to break one, on wake-up or after blocking).
- **Burnout:** Drive empty. A burnout spent on a combo that kills isn't counted.
- **Lethal chance:** a combo where a route the character has landed (the combo library) would have killed with the Drive, super, position and range at the first hit. Converted = the round ended. A miss is either a **missed confirm** (one button that hit with nothing after it; a lone light, 2MK, fireball or Drive Impact never counts, since it can't be confirmed) or a **wrong route** (the player combo'd, but another route would have killed). Since 8 Dec 2026 super-ending routes are offered too.
- **Whiff-punish chance:** a whiffed ground normal with a recovery window of 15+ frames (whiffed throws and throw techs are counted apart since 2026-12-12: throw techs punished = shimmy punishes, and whiffed throws punished) while the punisher was free and in reach (reach is approximate). Shorter windows aren't counted: lights can't be whiff-punished on reaction.
- **Block punish:** punishing a move that was blocked and is unsafe on block (the defender is in blockstun next to the attacker). A block punish window is such a move at -5 or worse at close range; "block punishes" is the one figure the site and the MCP show (2026-12-20; it was called "close punishes" before).
- **Whiff punish:** punishing the recovery of a move that missed completely (15+ frame recovery). See Whiff-punish chance.
- **Ranged block punish windows:** unsafe moves blocked at mid range (where only a Drive Rush or a long button reaches) are tracked internally and named in reviews only as a leak; they are never added to block punishes.
- **Anti-air rate:** jump-ins anti-aired / jump-ins the defender was free for (not in blockstun, a move, hitstun or knockdown).
- **Distances** are in training-room squares (the capture's 2 units = 1 square), e.g. `distance_squares`, `max_distance_squares`.
- **Cornered / cornering:** within 0.75 training-room squares of the wall with the opponent on the inner side, live play only; shares of active frames.
- **Fireball Drive Rush (FDR):** a raw Drive Rush within 30 frames of the player's own fireball's recovery.
- **Reversal timing:** pressing on the first 2 frames you're free after blocking or on wake-up (measured, not proof of intent).
- **Counter hit / punish counter (how they're spotted):** read from the game's own counter flags, which captures carry since capture_replay v3.6 (4 Dec 2026). Older captures only have an estimate (first-hit damage at least 1.15x the move's base damage = counter hit; 2+ more frames of hitstun than the same move's other counter hits = punish counter) that misses most punish counters, so since 16 Dec 2026 counter hits and punish counters are counted only over games with the flags: per round of those rounds (`cf_rounds`), per game of those games.
- **Okizeme (oki):** offense on a knocked-down opponent as they get up. **Pressure:** offense while the opponent is blocking. **Neutral:** neither player has the advantage.
- **Whiff:** a move that hits nothing. **Feint:** a deliberately whiffed light at the edge of the opponent's range, to draw a button (Footsies Handbook Element 04); not a leak unless it gets the player hit.
- **Rekka:** a special that can be followed by up to two more presses, each a separate attack with its own frame data (named after Fei Long's Rekkaken). The attacker chooses where to stop, so blocking one is a read for the defender: press after the first or second hit, or wait for the next. SF6 examples: Jamie's Freeflow Strikes and Freeflow Kicks.
- **Super insurance (SHOTOKAN term):** the value of holding super meter, an invincible super above all, while burnt out or close to it. A burnt-out player can't Drive Rush, Drive Parry or Drive Reversal, takes chip damage, and can be stunned by a Drive Impact, so an invincible super is the only reliable way out of pressure or a Drive Impact into stun. Spending the last one while burnt out (for example on a wake-up reversal that gets baited) gives the insurance up. Measured: burnt-out players holding a super bar lost about 4 points fewer of those rounds than matched players without one (matched on lead, corner and timer), worth about 465 damage (recomputed by `reversal calibrate`).
- **Frame data (SHOTOKAN's own):** measured from the replay captures per move, not copied from a frame data site (the Moves page of each character, the MCP's `get_frame_data`).
- **Normal value:** a move's frame advantage on a clean hit (or block) on its first active frame: not a meaty, counter hit, punish counter, out of a Drive Rush or against a burnt-out opponent. One number for block and one for hit. Under 3 such samples it shows "few samples", never a value from meaties.
- **State formula:** the other states come from the normal value: counter hit +2 and punish counter +4, on hit only (a blocked move can't counter hit); out of a Drive Rush +4, on block and on hit; they add up (a punish counter out of a Drive Rush is +8). It holds while the hit leaves the opponent standing; a counter hit that knocks down, crumples, launches, spins or wall splats is its own result. Damage follows the same way: a counter hit and a punish counter both do 1.2 times the normal damage (on most multi-hit moves the first hit only); the moves data shows the normal damage.
- **Hit confirm:** seeing that a button hit before committing to the follow-up. **Hit confirm window ("to confirm"):** the frames there are for that. For a cancel, from contact to the last frame a special or super still comes out of the button; for a link, the observation window minus the first button's recovery. For a clean hit on the button's first active frame. A cancel's number counts the frame of contact, a link's doesn't. Marked measured (the latest cancel seen in the captures) or calculated (from our own measured frames).
- **Hit observation window ("to see it"):** all the frames between the hit and the moment the next button has to start. **Press window ("to press"):** how many frames there are to press the next button of a link, the 4 early ones the game still accepts included; it gives no extra time to see the hit.
- **Can't be confirmed reliably:** a hit confirm window under 15 frames, and any crouching medium kick that cancels whatever its number is. A second hit before it, or a guess, can still work.
- **Hit confirm numbers (`confirm_*`):** how often a player follows up when the button hit and when it was blocked, from 25 hits and 25 blocks, in games captured since 4 Dec 2026, without hits that start with a punish counter. Cancels into something that commits (a super, or a special or target combo ender at -6 or worse on block) and Drive Rush cancels are two shares side by side (`_hit_pct`, `_block_pct`), Drive Rush cancels from 2MK on their own; light strings (2+ lights) and links also have the difference in percentage points (`_gap`). Three separate things, never one combined score. A big difference means the follow-up was mostly chosen after seeing the hit; two similar shares mean it came out about as often either way.
- **X(Y):** recovery and total frames on contact, with the whiff value in brackets when a whiff takes longer: Cammy 2MP recovery 14(17), total 23(26).
- **Active frames (measured):** a hit on active frame k adds k - 1 to the advantage, so the frames later hits connected on (with the same stun) show the move's active frames, where the samples cover every frame. Recovery = total - startup - active + 1.
- **Varies with height:** an air normal's advantage depends on how high it hit; shown as a range. **Varies with spacing:** a special whose advantage depends on the distance it hit from (Cammy Spiral Arrow: very minus up close, about 0 at its farthest); shown as the typical value with the best case.
- **Anti-air:** a move meant to hit a jumping opponent: air-invincible specials (DPs: Shoryuken, Gou Shoryuken, Cannon Spike, Ryuuenjin, Juri's Tensenrin, Rising Uppercut, Tiger Uppercut, Flash Kick and the like, every strength and OD), anti-air-invulnerable normals and some supers. A poke that catches a jump gets credit, but a non-anti-air button that loses to a jump isn't a failed anti-air.
- **Economy of Buttons (coaching theory, credit James Chen and PortaJon):** every button pressed is a turn taken, and each has a cost (risk, recovery, information given away). Most players take 45-50% of a set's decision presses; who used their share better shows in damage per decision press.
- **Structure and Conditioning (coaching theory, credit PortaJon, first called Plant and Harvest):** show something early in a set, even when it isn't the best option in that moment, so the opponent adjusts to it; later, use the option that beats their adjustment. Measured per set: how a player's pressure and oki mix shifts from the first third of the set to the last, and what the second half looks like after early oki throws landed.
- **Read or react:** okizeme and pressure are mostly reads (too fast to react to); waiting or stepping back (a shimmy) is where reactions happen, while the player isn't committed to a move.
- **Neutral frames (movement):** live play with both players on the ground and free (standing, crouching, walking, dashing), and the opponent not in hitstun, blockstun, a knockdown or wake-up. The movement spectra only use these frames.
- **Step:** one unbroken walk in one direction. Most steps are short (median about 9 frames), so rhythm is measured by **direction changes** (a step the other way within 10 frames of the last) and the share of walking done in **long stretches** (30+ frames).
- **Raw Drive Rush (movement count):** a Drive Rush started while the opponent wasn't in blockstun or hitstun.""",

    "spectra": """# Spectra (1-5 between two opposite ends, against every other player in the database, adjusted to the player's character)
Since 17 Dec 2026 (an audit of which spectra describe a player, not a result): 14 kept visible, 2 internal (set pages only).
- **Temperament (defense):** Reversal timing ↔ Delay timing. Share of after-block / wake-up choices made on reversal timing. (Ends were Impulsive ↔ Mindful until 17 Dec 2026.)
- **Temperament (offense):** Presses when minus ↔ Respects minus. After their attack is blocked and leaves them minus, how often they press again within 5 frames of being free. (Until 17 Dec 2026 every blocked attack counted, plus or minus.)
- **Risk tolerance:** Low ↔ High. Risky options per round: wake-up reversals, Drive Impacts, Drive Reversals, raw Drive Rushes (half weight), supers. (Forward jumps were taken out on 17 Dec 2026; Jumping counts them.)
- **Initiative:** Reactive ↔ Proactive. Share of neutral exchanges (after 20+ quiet frames) they start. (Until 4 Dec 2026 it also counted forward movement; that is Direction now.)
- **Jumping:** Grounded ↔ Airborne. Forward and neutral jumps per round. (Called Neutral until 17 Dec 2026.)
- **Offense mix:** Strikes ↔ Throws. Throws as a share of the hits that opened the opponent up in pressure and okizeme.
- **Defense method:** Blocks ↔ Parries. Drive Parry and Drive Reversal as a share of after-block and wake-up situations.
- **Button economy:** Patient ↔ Busy. Decision presses per round. Its qualifier is **Press value**, damage dealt per decision press: observant (high damage per press) or passive (low), in the words of the Economy of Buttons theory (the label reads e.g. "Leans patient, observant").
- **Poke volume:** Few pokes ↔ Poke-heavy. Neutral pokes per round: medium and heavy normals that can't be cancelled, pressed in neutral outside oki and pressure (since 17 Dec 2026).

Movement spectra (since 4 Dec 2026, from neutral frames in the captures; need 15+ seconds of neutral in the set):
- **Footwork rhythm:** Stutter-stepper ↔ Glider. Direction changes per neutral minute, against the share of walking done in 30+ frame stretches.
- **Direction:** Advancer ↔ Retreater. Forward share of neutral walking, plus the space gained toward the opponent per neutral minute.
- **Neutral posture:** Crouched ↔ Upright. Share of neutral frames spent crouching. Only its upright end is used, as the tell "Rarely crouches" (open to lows).
- **Gap-closing:** Walks in ↔ Dashes / rushes in. Forward dashes plus raw Drive Rushes per round.
- **Escape:** Holds ground ↔ Back-dasher. Back dashes per round.

Internal spectra (set pages only, not in profiles, trends or comparisons):
- **Space:** Gives ground ↔ Takes ground. Time cornering the opponent minus time cornered. Mostly follows who won.
- **Drive spending:** Saves ↔ Spends. Drive bars + half a point per super bar + 1 per burnout, per round. Its qualifier is **Cash-in**, the share of Drive and super spent inside combos that landed. Mostly follows who won. (Resource use and Cash-in until 17 Dec 2026.)

Dropped on 17 Dec 2026: Composure (Steady ↔ Tilts) and Adaptability (Inelastic ↔ Elastic), which were noise as player traits, and Variety (Scripted ↔ Mixed), which added little. Every spectrum is scored against the player's character: a Cammy's jumps are compared with other Cammys'.""",

    "labels": """# Style labels (combinations of spectra, since 4 Dec 2026)
A style label names a pair of spectra when both lean clearly one way: a score of 1-2 is one end, 4-5 the other, and a 3 on either gives no label. A set page shows the set's labels. A profile shows a label only when it held in most of the player's sets ("Herder in 7 of 12 sets"; since 17 Dec 2026), not from averaged scores. A player with no label in a set is **Balanced**, shown with their strongest single lean ("Balanced, back-dasher lean"). A player whose Neutral posture is 5 (upright) also gets the tell **Rarely crouches**: open to lows. Labels sit beside the spectra; they don't replace the player archetype or set style.

| Pair | Labels |
|---|---|
| Drive spending × Cash-in (set pages only) | **Converter** (spends a lot, and it lands in combos), **Loose spender** (spends a lot on things that don't become damage), **Banker** (spends little, all of it in combos), **Hoarder** (spends little, and wastes it) |
| Button economy × Press value | **Button taker** (presses a lot and it pays), **Volume presser** (presses a lot for little), **Observant** (few presses, each one counts), **Passive** (few presses, little damage) |
| Initiative × Risk tolerance | **Gambler** (starts exchanges with risky options), **Grinder** (starts them with safe options), **Reversal-happy** (waits, then takes big risks on defense; "Reversal gambler" in older data), **Cautious** (likely overly cautious: waits and takes no risks) |
| Temperament (defense) × Defense method | **Early parrier** (parries on reversal timing), **Early presser** (presses buttons on reversal timing), **Reader** (delays, then parries on purpose), **Holder** (delays and blocks) |
| Offense mix × Temperament (offense) | **Tick-thrower** (throws a lot, and throws while minus; a style, not the measured tick-throw count), **Judoka** (throws a lot, but from plus frames and oki), **Turn-Stealer** (mostly strikes, and strikes while minus), **Turn-Taker** (mostly strikes, waits for the turn) |
| Direction × Space | **Herder** (walks forward and uses the threat of moving in to corner the opponent), **Cornered advancer** (walks forward but still ends up cornered), **Controller** (walks back but takes ground with pokes and fireballs), **Pushed back** (retreats and gets cornered) |
| Jumping × Gap-closing | **Neutral skipper** (jumps, and dashes or rushes in), **Air-skipper** (jumps in, otherwise walks), **Rusher** (grounded, but dashes or rushes in), **Footsie player** (grounded and walks in) |
| Footwork rhythm × Escape | **Slippery** (stutter-steps and back dashes out), **Fencer** (stutter-steps but holds ground), **Bailer** (walks steadily, then back dashes out), **Planted** (walks steadily and holds ground) |

**Profile line** (player pages, since 17 Dec 2026): the player archetype, then the 2-3 kept-visible spectra furthest from the middle (the average over the player's sets on that character at least 0.75 from 3, 10+ sets), e.g. "Grounded, advancer, reactive".""",

    "scoring": """# How the scores are calculated
- **Spectra scores (1-5):** each spectrum's raw value for a player in a set is compared with every other player-set in the database. The cut points are the 20th, 40th, 60th and 80th percentiles of that pool, leaving out the configured player (whose sets are most of the data); each other player counts equally, and players with under 10 games count for less. Below the 20th percentile scores 1, above the 80th scores 5.
- **Character adjustment:** before the cut points, a raw value is shifted by the gap between its character's average and the all-character average, so a Cammy who jumps like an average Cammy reads as middle. A character's average is pulled toward the pool average when there's little data on it (20 player-sets of weight). Every spectrum and both qualifiers are adjusted.
- **Profile scores:** a player's profile shows the average of their set scores, rounded; the internal spectra (Space, Drive spending) are left out. The profile line uses the unrounded averages.
- **Reviewer's call:** a Full review can overrule a computed score when the video shows the number is wrong; the site shows the computed score in the tooltip.
- **Recalibration:** the cut points and character averages are recalculated as the database grows (tools spectra_calibrate.py), so a score can move a little without the player changing.
- **Player archetype:** from 10+ sets on one character: each behaviour standardised against the character's average and the MR band's, matched to each archetype's signature (the best match wins at 0.45+, otherwise Balanced); the label is the winner across 100 resamples of the player's sets, with a close second shown as "A / B".
- **Set style:** cut points from the pool's percentiles of pressing on defense, Drive Rush pressure and jumps above the character's average (aggression), and whiffs per press and anti-air rate (fundamentals).
- **Prediction grades:** right winner and score, right winner only, or wrong winner; sets left unfinished (e.g. 1-1) get no grade, and predictions written after the result was seen are left out of accuracy.""",

    "archetypes": """# Player archetypes and set styles
A **player archetype** describes a player on one character, from 10+ sets on it (v2, 8 Dec 2026). Each behaviour is measured against that character's own average and against players in the same MR band (below 1600, 1600-1799, 1800-1999, 2000+), so a low-MR player isn't a Maniac just for doing what most players at that level do; fireball volume is the exception. Each archetype is scored on its own signature; the label is the one that wins most of 100 resamples of the player's sets, and "A / B" means the player sits between two (B wins at least a fifth of the resamples). If none stands out, Balanced. A Full review can overrule it (reviewer's call).
- **Rushdown:** presses more buttons and Drive Rushes more (raw, pressure and combo cancels). The opposite end of Observer.
- **Observer:** presses few buttons and Drive Rushes little: lets the opponent act first (the observant player in the Economy of Buttons).
- **Counter-puncher:** presses on defense, often at reversal timing, and lands counter hits and punish counters. The opposite end of Wall.
- **Wall:** holds block and parries instead of pressing on defense.
- **Maniac:** big risks: wake-up reversals, Drive Impacts and OD gambles, jumps and other neutral skips.
- **Footsies Enjoyer:** whiffs little, anti-airs and whiff-punishes more.
- **Space controller:** holds more of the screen (pushes the opponent toward the corner) and Drive Reversals out of pressure.
- **Zoner:** lots of fireballs and anti-airs.
- **Grappler:** throws far above the character's average, on a character with a command grab (Zangief, Manon, Lily, Alex, E. Honda).
- **Throw-heavy:** the same on any other character.
- **Balanced:** nothing stands out.

A **set style** describes one set, against everyone in the database, from choices rather than results (v2, 8 Dec 2026): **Aggressive** (presses after blocking and on wake-up, Drive Rush pressure, jumps more than their character; the pool's top 30%), **Defensive** (the bottom 30%), **Fundamentalist** (middling aggression with few whiffs per press and a high anti-air rate; not the same as the Footsies Enjoyer player archetype), **Balanced** (the rest). Until 8 Dec, Fundamentalist was built on counter hits and punish counters, which mostly record who won the set. A player's set style moves from set to set; the player archetype is the steady label.""",

    "situations": """# Where damage was taken (the hit's "lens", from the victim's side)
- **Counter-hit at mid range:** pressed in neutral and got counter-hit on the button's startup.
- **Walked in:** walking or dashing forward into a hit.
- **Hit walking back:** hit while walking or dashing back.
- **Hit standing still:** hit in neutral while standing or crouching, not moving.
- **Thrown walking forward:** thrown in neutral while walking or dashing forward (likely a mistimed shimmy or walk-up).
- **Thrown walking back:** thrown in neutral while walking or dashing back (likely trying to walk out of throw range).
- **Thrown standing still:** thrown in neutral while standing or crouching.
  (Until 2026-12-04 all six were one lens, "Walked in"; throws after blocking or on wake-up are still "Blocking, opened up".)
- **Blocking, opened up:** was blocking (or just blocked / got up) and got hit or thrown anyway: a mixup, throw or frame trap worked.
- **Challenging pressure:** pressed inside the opponent's blockstring or pressure and got hit.
- **Challenging okizeme:** pressed on wake-up into the opponent's oki.
- **Pressed after turn ended:** their own move was blocked, then they pressed again once the attacker was free.
- **Unsafe move punished:** their move was blocked and punished in its recovery.
- **Whiff punished:** caught in the recovery of a whiffed move (punish counter). Throws are apart (the next two) since 26 Dec 2026.
- **Whiffed throw punished:** a normal throw missed and was punished in its recovery.
- **Throw tech punished:** a throw tech pressed after blocking or on wake-up missed and was punished: likely a shimmy.
- **Drive Rush / Impact checked:** hit out of their own Drive Rush or Drive Impact.
- **Jumped:** hit while airborne (anti-aired or air-to-air).
- **Jumped in on (no anti-air):** the opponent's jump-in landed.
- **Neutral skip:** hit by a move that skips footsies (teleport, Dragonlash Kick, Spin Knuckle, Hooligan...).
- **Own offense beaten by an invincible reversal:** their offense was beaten by a move the opponent started out of wake-up (or, a special or super, straight out of blockstun) that is invincible from frame 1 by frame data, armored or countering from frame 1, or a Drive Reversal.
- **Own offense beaten by a wake-up button:** the same, but the move was not invincible from frame 1: a normal (lights included), a throw, or a special or super frame data says isn't invincible (or doesn't list).
  (Until 20 Dec 2026 both were one lens, "Own offense beaten by a reversal", which counted any move out of wake-up.)
- **Unclear / super:** none of the above (often supers).
- **Armor absorbed:** the hit landed on armor (Drive Impact, E. Honda's OD Sumo Headbutt, Alex's Heavy Lariat): hit kind 'armor', no damage, not a combo or a lethal chance (16 Dec 2026).

# Decision-press situations and outcomes
Situations: neutral close / mid / far, after blocking, wake-up, own pressure, oki, after a hit, vs a jump, air button. Outcomes (first within about 70 frames): clean hit, counter hit, punish counter, throw, reversal (all "landed"), blocked, parried, whiffed / nothing, got hit / got counter hit, whiff punished. Throw presses on wake-up or after blocking count as throw techs.""",
}
