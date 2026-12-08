// Display wording for generated habit text (2026-12-08). The review tools wrote habit titles as "Their first action..." /
// "Your first action..." and opponent fixes with a "(How to beat it)" prefix; the site names the player instead of a
// pronoun (the reviews' standing rule) and says plainly who the advice is for.
export function habitTitle(habit: string, name: string): string {
  return habit.replace(/^(Their|Your) /, `${name}'s `);
}
export function habitFix(fix: string | null | undefined): { text: string; forOpponent: boolean } {
  const t = (fix ?? '').trim();
  const m = /^(.*?)\s*\(How to beat it\)\s*(.*)$/.exec(t);
  if (!m) return { text: t, forOpponent: false };
  const rest = m[2] ? m[2][0].toUpperCase() + m[2].slice(1) : '';
  return { text: [m[1], rest].filter(Boolean).join(' '), forOpponent: true };
}
// A set read's counter note starts "How to beat this: ..." (opponent's read) or "What costs you in this set: ..." (the
// focus player's); say who it's about by name instead.
export function counterNote(note: string | null | undefined, name: string): string {
  return (note ?? '').replace(/^How to beat (this|them|him|her):\s*/i, 'What opponents can exploit: ')
    .replace(/^What costs (you|him|her|them)( in this set)?:\s*/i, `What cost ${name} in this set: `);
}
