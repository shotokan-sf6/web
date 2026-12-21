// One-line definitions for the site's own vocabulary (2026-12-08), shown where a term is used (Term.svelte) and linked to
// its Glossary section. Keep them short and in step with api/app/mcp_glossary.py, which holds the full text.
export const TERMS: Record<string, { def: string; topic: string }> = {
  'economy of buttons': { def: 'Coaching theory: every button pressed is a turn taken, with a cost. Damage per decision press shows who used their turns better.', topic: 'terms' },
  'structure and conditioning': { def: 'Coaching theory: show something early so the opponent adjusts, then use the option that beats their adjustment. Measured per set as the shift from the first third of a set to the last.', topic: 'terms' },
  'decision press': { def: 'A new attack, special, super or throw started while nobody was being hit, knocked down or getting up: a choice to take a turn.', topic: 'terms' },
  'press value': { def: 'Damage per decision press: how much each turn taken was worth. The qualifier of Button economy (patient and high value is observant).', topic: 'spectra' },
  spectra: { def: '1-5 scores between two opposite ends (e.g. grounded to airborne), measured against the player’s character: fourteen on profiles, three more on set pages.', topic: 'spectra' },
  'style label': { def: 'A name for a pair of spectra that both lean clearly one way (1-2 or 4-5) in a set, e.g. Herder. A profile shows one only when it held in most sets.', topic: 'labels' },
  archetype: { def: 'How someone plays across 10 or more sets on one character (e.g. Rushdown, Counter-puncher).', topic: 'archetypes' },
  'set style': { def: 'How someone played one set: Aggressive, Balanced, Defensive or Fundamentalist.', topic: 'archetypes' },
  'lethal chance': { def: 'A combo where a route the character has landed would have killed with the Drive, super, position and range at the first hit.', topic: 'terms' },
  'missed confirm': { def: 'One button hit with nothing after it when a combo would have killed. A lone light, 2MK, fireball or Drive Impact never counts.', topic: 'terms' },
  'wrong route': { def: 'A combo landed, but another route would have killed.', topic: 'terms' },
  'cash-in': { def: 'How much of the Drive and super spent went into combos that landed. The qualifier of Drive spending.', topic: 'spectra' },
  'punish counter': { def: 'A hit on a move’s startup or recovery: extra damage and hitstun.', topic: 'terms' },
  'block punish': { def: 'Punishing a move that was blocked and is unsafe on block (the defender is in blockstun next to the attacker).', topic: 'terms' },
  'whiff punish': { def: 'Punishing the recovery of a move that missed completely (15+ frame recovery).', topic: 'terms' },
};
