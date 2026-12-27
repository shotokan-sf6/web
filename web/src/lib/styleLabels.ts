// Combination labels (2026-12-04): names for pairs of spectra. An end counts at 1-2 (left) or 4-5 (right); a 3 on
// either axis gives no label. Since 2026-12-17 (schema 1.10) the tools store each set's labels (table style_labels, from
// tools/spectra.py style_labels()) and the set page shows those; styleLabels() below is the fallback for older snapshots.
// Profiles show a label only when it held in most of the player's sets (player_character.profile_line_json).
// Axis order and ends follow publish/common.py (2026-12-17, T-71: Composure and Adaptability dropped, Press value and
// Cash-in folded into Button economy / Drive spending as qualifiers, Neutral renamed Jumping, Poke volume added; Variety
// dropped and the Temperament ends and two label sets renamed the same day: tools docs/GLOSSARY.md).
export const ENDS: Record<string, [string, string]> = {
  'Temperament (defense)': ['Reversal timing', 'Delay timing'], 'Temperament (offense)': ['Presses when minus', 'Respects minus'],
  'Risk tolerance': ['Low', 'High'], Initiative: ['Reactive', 'Proactive'],
  Jumping: ['Grounded', 'Airborne'], 'Offense mix': ['Strikes', 'Throws'], 'Defense method': ['Blocks', 'Parries'],
  'Button economy': ['Patient', 'Busy'], 'Poke volume': ['Few pokes', 'Poke-heavy'],
  'Footwork rhythm': ['Stutter-stepper', 'Glider'], Direction: ['Advancer', 'Retreater'], 'Neutral posture': ['Crouched', 'Upright'],
  'Gap-closing': ['Walks in', 'Dashes / rushes in'], Escape: ['Holds ground', 'Back-dasher'],
  // internal: set pages only
  Space: ['Gives ground', 'Takes ground'], 'Drive spending': ['Saves', 'Spends'],
};
export const INTERNAL = new Set(['Space', 'Drive spending']);
const NO_LEAN = new Set(['Neutral posture']);

type Pair = [string, string, Record<string, string>];
// fallback only (older snapshots): pairs whose both axes are spectra rows; the qualifier pairs (Button economy x Press value,
// Drive spending x Cash-in) need the qualifier score, which only the tools have
const PAIRS: Pair[] = [
  ['Initiative', 'Risk tolerance', { 'Proactive|High': 'Gambler', 'Proactive|Low': 'Grinder', 'Reactive|High': 'Reversal-happy', 'Reactive|Low': 'Cautious' }],
  ['Temperament (defense)', 'Defense method', { 'Reversal timing|Parries': 'Early parrier', 'Reversal timing|Blocks': 'Early presser', 'Delay timing|Parries': 'Reader', 'Delay timing|Blocks': 'Holder' }],
  ['Offense mix', 'Temperament (offense)', { 'Throws|Presses when minus': 'Tick-thrower', 'Throws|Respects minus': 'Judoka', 'Strikes|Presses when minus': 'Turn-Stealer', 'Strikes|Respects minus': 'Turn-Taker' }],
  ['Direction', 'Space', { 'Advancer|Takes ground': 'Herder', 'Advancer|Gives ground': 'Cornered advancer', 'Retreater|Takes ground': 'Controller', 'Retreater|Gives ground': 'Pushed back' }],
  ['Jumping', 'Gap-closing', { 'Airborne|Dashes / rushes in': 'Neutral skipper', 'Airborne|Walks in': 'Air-skipper', 'Grounded|Dashes / rushes in': 'Rusher', 'Grounded|Walks in': 'Footsie player' }],
  ['Footwork rhythm', 'Escape', { 'Stutter-stepper|Back-dasher': 'Slippery', 'Stutter-stepper|Holds ground': 'Fencer', 'Glider|Back-dasher': 'Bailer', 'Glider|Holds ground': 'Planted' }],
];

// what each label means, for tooltips
export const LABEL_NOTES: Record<string, string> = {
  Converter: 'Spends a lot of Drive and super, and it lands in combos.', 'Loose spender': 'Spends a lot on rushes, parries and OD moves that don’t become damage.',
  Banker: 'Spends little, but what is spent goes into combos.', Hoarder: 'Spends little, and wastes what is spent.',
  'Button taker': 'Presses a lot, and the presses pay.', 'Volume presser': 'Presses a lot for little damage.', Observant: 'Few presses, each one counts: adjusts from what they learn.', Passive: 'Few presses and little damage: rarely takes the turn back.',
  Gambler: 'Starts exchanges with risky options.', Grinder: 'Starts exchanges with safe options.', 'Reversal-happy': 'Waits, then takes big risks on defense.', 'Cautious': 'Waits and takes few risks.',
  'Early parrier': 'Drive Parries on reversal timing.', 'Early presser': 'Presses buttons on reversal timing on defense.', Reader: 'Parries on purpose, late.', Holder: 'Blocks patiently.',
  'Tick-thrower': 'Throws a lot, and throws while minus.', Judoka: 'Throws a lot, but from plus frames and oki, not while minus.', 'Turn-Stealer': 'Mostly strikes, and strikes while minus.', 'Turn-Taker': 'Mostly strikes, and waits for the turn instead of pressing while minus.',
  Herder: 'Walks forward and uses the threat of moving in to corner the opponent.', 'Cornered advancer': 'Walks forward but still ends up cornered.',
  Controller: 'Walks back but takes ground with pokes and fireballs.', 'Pushed back': 'Retreats and gets cornered.',
  'Neutral skipper': 'Jumps, and dashes or Drive Rushes in.', 'Air-skipper': 'Jumps in; otherwise walks.', Rusher: 'Stays grounded but dashes or Drive Rushes in.', 'Footsie player': 'Stays grounded and walks in.',
  Slippery: 'Stutter-steps and back dashes out.', Fencer: 'Stutter-steps but holds ground.', Bailer: 'Walks steadily, then back dashes out.', Planted: 'Walks steadily and holds ground.',
  'Rarely crouches': 'A movement tell: open to lows.',
};

// names changed since an older snapshot was built (2026-12-26): shown under the new one
const RENAMED: Record<string, string> = { 'Reversal gambler': 'Reversal-happy' };

export type StyleLabel = { label: string; pair: string | null; strength: number; tell?: boolean | number; note?: string };

/** A set's stored labels (API sets: style_labels, strongest first) with their notes; the tools write ' x ' between pair names. */
export function storedLabels(rows: { label: string; pair: string | null; strength: number; tell: number | boolean }[]): StyleLabel[] {
  return rows.map((r) => ({ ...r, label: RENAMED[r.label] ?? r.label })).map((r) => ({ label: r.label, pair: r.pair ? r.pair.replace(' x ', ' × ') : null, strength: r.strength, tell: !!r.tell,
    note: LABEL_NOTES[r.label] ?? (r.label.startsWith('Balanced') ? 'No pair of spectra stands out; this is the strongest single lean.' : undefined) }));
}

function end(axis: string, sc: number | null | undefined): string | null {
  if (sc == null || !ENDS[axis]) return null;
  if (sc <= 2) return ENDS[axis][0];
  if (sc >= 4) return ENDS[axis][1];
  return null;
}

/** Labels from a list of {axis, score} (a set's scores, or a profile's averaged ones), strongest first. */
export function styleLabels(spectra: { axis: string; score: number | null }[] | null | undefined): StyleLabel[] {
  const sc: Record<string, number> = {};
  for (const s of spectra ?? []) if (s.score != null) sc[s.axis] = s.score;
  if (!Object.keys(sc).length) return [];
  const out: StyleLabel[] = [];
  for (const [a, b, names] of PAIRS) {
    const ea = end(a, sc[a]), eb = end(b, sc[b]);
    if (ea && eb) { const label = names[`${ea}|${eb}`]; out.push({ label, pair: `${a} × ${b}`, strength: Math.abs(sc[a] - 3) + Math.abs(sc[b] - 3), note: LABEL_NOTES[label] }); }
  }
  out.sort((x, y) => y.strength - x.strength);
  if (!out.length) {
    const cand = Object.entries(sc).filter(([k, v]) => ENDS[k] && !INTERNAL.has(k) && !NO_LEAN.has(k) && Math.abs(v - 3) >= 1)
      .sort((x, y) => Math.abs(y[1] - 3) - Math.abs(x[1] - 3));
    if (cand.length) { const [k, v] = cand[0]; out.push({ label: `Balanced, ${end(k, v)!.toLowerCase()} lean`, pair: k, strength: Math.abs(v - 3), note: 'No pair of spectra stands out; this is the strongest single lean.' }); }
    else out.push({ label: 'Balanced', pair: null, strength: 0, note: 'No spectrum stands out.' });
  }
  if ((sc['Neutral posture'] ?? 0) >= 5) out.push({ label: 'Rarely crouches', pair: 'Neutral posture', strength: 0, tell: true, note: LABEL_NOTES['Rarely crouches'] });
  return out;
}
