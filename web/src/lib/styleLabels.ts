// Combination labels (2026-12-04): names for pairs of spectra. An end counts at 1-2 (left) or 4-5 (right); a 3 on
// either axis gives no label. Same rules as tools/spectra.py style_labels(): keep the two in step.
export const ENDS: Record<string, [string, string]> = {
  'Temperament (defense)': ['Impulsive', 'Mindful'], 'Temperament (offense)': ['Impulsive', 'Mindful'],
  Adaptability: ['Inelastic', 'Elastic'], 'Risk tolerance': ['Low', 'High'], Initiative: ['Reactive', 'Proactive'],
  Composure: ['Steady', 'Tilts'], Variety: ['Scripted', 'Mixed'], 'Resource use': ['Conservative', 'Spendthrift'],
  Space: ['Gives ground', 'Takes ground'], 'Cash-in': ['Speculative', 'Cashes in'],
  Neutral: ['Grounded', 'Airborne'], 'Offense mix': ['Strikes', 'Throws'], 'Defense method': ['Blocks', 'Parries'],
  'Button economy': ['Patient', 'Busy'], 'Press value': ['Low', 'High'],
  'Footwork rhythm': ['Stutter-stepper', 'Glider'], Direction: ['Advancer', 'Retreater'], 'Neutral posture': ['Crouched', 'Upright'],
  'Gap-closing': ['Walks in', 'Dashes / rushes in'], Escape: ['Holds ground', 'Back-dasher'],
};
const SET_ONLY = new Set(['Composure', 'Adaptability', 'Variety']);
const NO_LEAN = new Set(['Press value', 'Neutral posture']);

type Pair = [string, string, Record<string, string>];
const PAIRS: Pair[] = [
  ['Resource use', 'Cash-in', { 'Spendthrift|Cashes in': 'Converter', 'Spendthrift|Speculative': 'Loose spender', 'Conservative|Cashes in': 'Banker', 'Conservative|Speculative': 'Hoarder' }],
  ['Button economy', 'Press value', { 'Busy|High': 'Bully', 'Busy|Low': 'Volume presser', 'Patient|High': 'Observer-sniper', 'Patient|Low': 'Quiet' }],
  ['Initiative', 'Risk tolerance', { 'Proactive|High': 'Gambler', 'Proactive|Low': 'Grinder', 'Reactive|High': 'Reversal gambler', 'Reactive|Low': 'Cautious' }],
  ['Temperament (defense)', 'Defense method', { 'Impulsive|Parries': 'Early parrier', 'Impulsive|Blocks': 'Early presser', 'Mindful|Parries': 'Reader', 'Mindful|Blocks': 'Holder' }],
  ['Offense mix', 'Temperament (offense)', { 'Throws|Impulsive': 'Throw-looper', 'Throws|Mindful': 'Shimmy player', 'Strikes|Impulsive': 'Plus-frame presser', 'Strikes|Mindful': 'Stagger player' }],
  ['Direction', 'Space', { 'Advancer|Takes ground': 'Herder', 'Advancer|Gives ground': 'Cornered advancer', 'Retreater|Takes ground': 'Controller', 'Retreater|Gives ground': 'Pushed back' }],
  ['Neutral', 'Gap-closing', { 'Airborne|Dashes / rushes in': 'Neutral skipper', 'Airborne|Walks in': 'Air-skipper', 'Grounded|Dashes / rushes in': 'Rusher', 'Grounded|Walks in': 'Footsie player' }],
  ['Footwork rhythm', 'Escape', { 'Stutter-stepper|Back-dasher': 'Slippery', 'Stutter-stepper|Holds ground': 'Fencer', 'Glider|Back-dasher': 'Bailer', 'Glider|Holds ground': 'Planted' }],
];

// what each label means, for tooltips
export const LABEL_NOTES: Record<string, string> = {
  Converter: 'Spends a lot of Drive and super, and it lands in combos.', 'Loose spender': 'Spends a lot on rushes, parries and OD moves that don’t become damage.',
  Banker: 'Spends little, but what is spent goes into combos.', Hoarder: 'Spends little, and wastes what is spent.',
  Bully: 'Presses a lot, and the presses pay.', 'Volume presser': 'Presses a lot for little damage.', 'Observer-sniper': 'Few presses, each one counts.', 'Quiet': 'Few presses and little damage.',
  Gambler: 'Starts exchanges with risky options.', Grinder: 'Starts exchanges with safe options.', 'Reversal gambler': 'Waits, then takes big risks on defense.', 'Cautious': 'Waits and takes few risks.',
  'Early parrier': 'Drive Parries on reversal timing.', 'Early presser': 'Presses buttons on reversal timing on defense.', Reader: 'Parries on purpose, late.', Holder: 'Blocks patiently.',
  'Throw-looper': 'Throws often, right away.', 'Shimmy player': 'Throws, but delays or holds to bait techs.', 'Plus-frame presser': 'Strikes again right away.', 'Stagger player': 'Delayed strikes and frame traps.',
  Herder: 'Walks forward and uses the threat of moving in to corner the opponent.', 'Cornered advancer': 'Walks forward but still ends up cornered.',
  Controller: 'Walks back but takes ground with pokes and fireballs.', 'Pushed back': 'Retreats and gets cornered.',
  'Neutral skipper': 'Jumps, and dashes or Drive Rushes in.', 'Air-skipper': 'Jumps in; otherwise walks.', Rusher: 'Stays grounded but dashes or Drive Rushes in.', 'Footsie player': 'Stays grounded and walks in.',
  Slippery: 'Stutter-steps and back dashes out.', Fencer: 'Stutter-steps but holds ground.', Bailer: 'Walks steadily, then back dashes out.', Planted: 'Walks steadily and holds ground.',
  'Rarely crouches': 'A movement tell: open to lows.',
};

export type StyleLabel = { label: string; pair: string | null; strength: number; tell?: boolean; note?: string };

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
    const cand = Object.entries(sc).filter(([k, v]) => ENDS[k] && !SET_ONLY.has(k) && !NO_LEAN.has(k) && Math.abs(v - 3) >= 1)
      .sort((x, y) => Math.abs(y[1] - 3) - Math.abs(x[1] - 3));
    if (cand.length) { const [k, v] = cand[0]; out.push({ label: `Balanced, ${end(k, v)!.toLowerCase()} lean`, pair: k, strength: Math.abs(v - 3), note: 'No pair of spectra stands out; this is the strongest single lean.' }); }
    else out.push({ label: 'Balanced', pair: null, strength: 0, note: 'No spectrum stands out.' });
  }
  if ((sc['Neutral posture'] ?? 0) >= 5) out.push({ label: 'Rarely crouches', pair: 'Neutral posture', strength: 0, tell: true, note: LABEL_NOTES['Rarely crouches'] });
  return out;
}
