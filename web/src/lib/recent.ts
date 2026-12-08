// The last player page a reader opened (2026-12-08), kept in this browser only, so Home can offer a way back.
const KEY = 'shotokan:lastPlayer';
export function rememberPlayer(id: number, name: string): void {
  try { localStorage.setItem(KEY, JSON.stringify({ id, name })); } catch { /* storage off: nothing to remember */ }
}
export function lastPlayer(): { id: number; name: string } | null {
  try { const o = JSON.parse(localStorage.getItem(KEY) ?? 'null'); return o && typeof o.id === 'number' && typeof o.name === 'string' ? o : null; } catch { return null; }
}
