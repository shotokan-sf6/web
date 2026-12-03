"""SHOTOKAN's vocabulary for the MCP server (2026-12-03): served as MCP resources (shotokan://glossary/<topic>) and through the
`glossary` tool for clients that don't read resources. Keep it in step with the tools' definitions (skill-refs
shared-core-player-spectra.md, shared_core_analyze.py lenses) and the site's About and Archetypes pages."""

GLOSSARY = {
    "terms": """# SHOTOKAN terms
- **Set:** one match between two players: a ranked FT2 (first to two games), or a block of custom-room games against the same opponent.
- **Game / round:** a set has games; a game has rounds (first to two). Timestamps are written G1 R2 @77: game 1, round 2, round timer 77 (it counts down from 99).
- **Set key:** the set's id, its replay IDs joined with `_`.
- **Quick / Full / Tournament review:** Quick = generated from the capture data only; Full = hand-written story, habits, gameplans and fixes on top; Tournament = Full plus a decision audit.
- **Blind prediction:** written before any capture or video of the set is opened, then graded.
- **Notable player:** flagged as a strong / pro player worth studying. Other flags: countries and communities (E.X. Dojo, FightRise, Newbie Fight Club, AZFGC, OG).
- **Rank labels:** below Master the league only ("Diamond"); Master with an MR ("1850 MR"); "MR unknown" when the replay has none.
- **Decision press:** a new button, special, super or throw while the opponent isn't being hit, knocked down or getting up. Damage per press = damage dealt / decision presses (the Economy of Buttons).
- **Drive Rush classes:** raw drive rush (from neutral, 1 bar; Drive Parry > Drive Rush is raw even inside a blockstring); pressure drive rush cancel (from a blocked normal, 3 bars); combo drive rush cancel (inside a combo, 3 bars). Raw Drive Rush is fairly low risk; it's a leak only when it keeps getting checked and the player doesn't adjust.
- **Throw vs throw tech:** a throw is offensive (trying to throw); a throw tech is defensive (pressing throw to break one, on wake-up or after blocking).
- **Burnout:** Drive empty. A burnout spent on a combo that kills isn't counted.
- **Lethal chance:** a combo where a route the character has landed (the combo library) would have killed with the Drive, super, position and range at the first hit. Converted = the round ended.
- **Whiff-punish chance:** a whiffed ground normal or throw with a recovery window of 15+ frames while the punisher was free and in reach (reach is approximate). Shorter windows aren't counted: lights can't be whiff-punished on reaction.
- **Block-punish window:** a blocked move at -5 or worse, by range (close / mid; far isn't a block punish).
- **Anti-air rate:** jump-ins anti-aired / jump-ins the defender was free for (not in blockstun, a move, hitstun or knockdown).
- **Cornered / cornering:** within 1.5 of the wall with the opponent on the inner side, live play only; shares of active frames.
- **Fireball Drive Rush (FDR):** a raw Drive Rush within 30 frames of the player's own fireball's recovery.
- **Reversal timing:** pressing on the first 2 frames you're free after blocking or on wake-up (measured, not proof of intent).""",

    "spectra": """# Spectra (1-5 between two opposite ends, against every other player in the database, adjusted to the player's character)
- **Temperament (defense):** Impulsive ↔ Mindful. Share of after-block / wake-up choices made on reversal timing.
- **Temperament (offense):** Impulsive ↔ Mindful. After their attack is blocked, how often they press again within 3 frames of being free.
- **Adaptability:** Inelastic ↔ Elastic. Did the opponent's best weapon in the first half of the set still work in the second half? Needs 4+ rounds.
- **Risk tolerance:** Low ↔ High. Risky options per round: wake-up reversals, Drive Impacts, Drive Reversals, raw Drive Rushes (half weight), supers, forward jumps.
- **Initiative:** Reactive ↔ Proactive. Forward share of neutral movement, averaged with the share of neutral exchanges they start.
- **Composure:** Steady ↔ Tilts. Action rate after taking a 2,000+ combo or losing a round, against the rest of the time.
- **Variety:** Scripted ↔ Mixed. Spread within a kind of choice: which button after blocking, which non-risky wake-up option (reversals left out, so it doesn't re-measure risk).
- **Cash-in:** Speculative ↔ Cashes in. Share of the Drive and super they spent that went into combos that landed.
- **Space:** Gives ground ↔ Takes ground. Time cornering the opponent minus time cornered.
- **Resource use:** Conservative ↔ Spendthrift. Drive bars + half a point per super bar + 1 per burnout, per round.
- **Neutral:** Grounded ↔ Airborne. Forward and neutral jumps per round.
- **Offense mix:** Strikes ↔ Throws. Throws as a share of the hits that opened the opponent up in pressure and okizeme.
- **Defense method:** Blocks ↔ Parries. Drive Parry and Drive Reversal as a share of after-block and wake-up situations.
- **Button economy:** Patient ↔ Busy. Decision presses per round; read it with damage per press (observant vs passive).

Every axis except Composure, Adaptability and Variety is scored against the player's character (since 3 Dec 2026): a Cammy's jumps are compared with other Cammys'. Composure, Adaptability and Variety describe the set more than the player (5-7% of their spread is between players): they show on set pages only, not in profile averages or trends. Set winners score higher on Resource use (84% of sets), Cash-in (77%) and Space (76%).""",

    "archetypes": """# Player archetypes and set styles
A **player archetype** describes a player on one character, from 5+ sets on it. Each behaviour is measured against that character's own average (fireball volume is the exception), then scored against each archetype's signature; if none stands out, Balanced. A close second shows as "with ...". A Full review can overrule it (reviewer's call).
- **Rushdown:** presses and Drive Rushes more than the character's average; rarely parries on defense.
- **Footsies Enjoyer:** anti-airs, whiff-punishes and perfect-parries more; whiffs little.
- **Space controller:** Drive Reversals, throws, takes ground; presses less on defense.
- **Counter-puncher:** presses on defense at reversal timing; lands punish counters and counter hits.
- **Observer:** few buttons, little Drive Rush, parries on defense: lets the opponent act first (the observant player in the Economy of Buttons).
- **Wall:** perfect parries and throw techs well above the character; almost never presses on defense.
- **Maniac:** big risks: wake-up reversals, Drive Impacts and OD gambles, pressing when minus, jumps and other neutral skips.
- **Zoner:** lots of fireballs, fewer Drive Rushes, anti-airs; less aggressive than a Space controller.
- **Grappler:** throws and command grabs far above the character's average.
- **Balanced:** nothing stands out against the character's average.

A **set style** describes one set, against everyone in the database: **Aggressive** (presses after blocking and on wake-up, Drive Rush pressure, jumps more than their character), **Defensive** (the opposite), **Fundamentalist** (lands counter hits and punish counters without being aggressive; not the same as the Footsies Enjoyer player archetype), **Balanced** (in between). Players with 4+ sets match their usual set style in only about half their sets.""",

    "situations": """# Where damage was taken (the hit's "lens", from the victim's side)
- **Counter-hit at mid range:** pressed in neutral and got counter-hit on the button's startup.
- **Walked in:** moving (walking, dashing) into a hit or a throw.
- **Blocking, opened up:** was blocking (or just blocked / got up) and got hit or thrown anyway: a mixup, throw or frame trap worked.
- **Challenging pressure:** pressed inside the opponent's blockstring or pressure and got hit.
- **Challenging okizeme:** pressed on wake-up into the opponent's oki.
- **Pressed after turn ended:** their own move was blocked, then they pressed again once the attacker was free.
- **Unsafe move punished:** their move was blocked and punished in its recovery.
- **Whiff punished:** caught in the recovery of a whiffed move (punish counter).
- **Drive Rush / Impact checked:** hit out of their own Drive Rush or Drive Impact.
- **Jumped:** hit while airborne (anti-aired or air-to-air).
- **Jumped in on (no anti-air):** the opponent's jump-in landed.
- **Neutral skip:** hit by a move that skips footsies (teleport, Dragonlash Kick, Spin Knuckle, Hooligan...).
- **Own offense beaten by a reversal:** their offense was beaten by an invincible reversal or super.
- **Unclear / super:** none of the above (often supers).

# Decision-press situations and outcomes
Situations: neutral close / mid / far, after blocking, wake-up, own pressure, oki, after a hit, vs a jump, air button. Outcomes (first within about 70 frames): clean hit, counter hit, punish counter, throw, reversal (all "landed"), blocked, parried, whiffed / nothing, got hit / got counter hit, whiff punished. Throw presses on wake-up or after blocking count as throw techs.""",
}
