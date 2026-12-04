// Helpers for the set page's stat tabs (Button Economy, Drive efficiency, Neutral / Footsies, Offense / Defense).
// Everything comes from GET /sets/{key}: players[].stats (set_stats metrics), hits, events, resources and games.
export type P = { player_id: number; name: string; character: string; stats: Record<string, number> };

export const st = (p: P, k: string): number | null => (p.stats?.[k] ?? null);
export const games = (p: P) => p.stats?.games || 1;
export const perGame = (p: P, k: string) => { const v = st(p, k); return v == null ? null : v / games(p); };
export const rate = (p: P, a: string, b: string) => { const n = st(p, b); return n ? (100 * (st(p, a) ?? 0)) / n : null; };
export const pct0 = (v: number) => `${Math.round(v)}%`;
export const f1 = (v: number) => (Math.abs(v) >= 100 ? Math.round(v).toLocaleString() : v.toFixed(1));
export const f2 = (v: number) => v.toFixed(2);
export const int = (v: number) => Math.round(v).toLocaleString();

// per-round resources summed for a player
export function res(d: any, pid: number, k: string) {
  return d.resources.filter((x: any) => x.player_id === pid).reduce((a: number, x: any) => a + (x[k] || 0), 0);
}
// supers used: resources.supers is a JSON list per round ([{move, level, bars, round_timer, ...}]), not a number
export function supersUsed(d: any, pid: number) {
  const by = { total: 0, 1: 0, 2: 0, 3: 0 } as Record<string | number, number>;
  for (const r of d.resources) {
    if (r.player_id !== pid || !r.supers) continue;
    let xs: any[] = [];
    try { xs = typeof r.supers === 'string' ? JSON.parse(r.supers) : r.supers; } catch { xs = []; }
    for (const x of Array.isArray(xs) ? xs : []) {
      by.total++;
      const lv = x.level ?? Math.min(3, Math.max(1, Math.round(x.bars ?? 1)));
      by[lv] = (by[lv] ?? 0) + 1;
    }
  }
  return by;
}
export const rounds = (d: any, pid: number) => d.resources.filter((x: any) => x.player_id === pid).length || 1;

// damage dealt (attacker) or taken (victim) grouped by a hit field
export function damageBy(d: any, pid: number, field: string, side: 'dealt' | 'taken' = 'dealt') {
  const m: Record<string, number> = {};
  for (const h of d.hits) {
    if ((side === 'dealt' ? h.attacker_id : h.victim_id) !== pid) continue;
    const k = h[field] || 'unclear';
    m[k] = (m[k] || 0) + (h.damage || 0);
  }
  return m;
}
// top starters by damage: [starter, damage, hits]
export function starters(d: any, pid: number, filter: (h: any) => boolean = () => true, n = 8) {
  const m = new Map<string, [number, number]>();
  for (const h of d.hits) if (h.attacker_id === pid && filter(h)) { const c = m.get(h.starter) ?? [0, 0]; c[0] += h.damage || 0; c[1]++; m.set(h.starter, c); }
  return [...m.entries()].map(([k, [dmg, n_]]) => [k, dmg, n_] as [string, number, number]).sort((a, b) => b[1] - a[1]).slice(0, n);
}
// throws (normal throws and command grabs): left out of the starter lists on Button Economy and Neutral, measured on Offense / Defense (2026-12-04)
export const isThrow = (h: any) => h.hit_kind === 'throw';
export const eventCount = (d: any, pid: number, type: string) => d.events.filter((e: any) => e.player_id === pid && e.type === type).length;

// lost rounds (by the games' round winners) that ended with 3 super bars unused
export function lostRoundsWithSuper(d: any, p: P) {
  let lost = 0, full = 0;
  for (const g of d.games) {
    const winners = String(g.round_winners ?? '').split(',').map((x) => x.trim());
    winners.forEach((w, i) => {
      if (!w || w === p.name) return;
      lost++;
      const r = d.resources.find((x: any) => x.player_id === p.player_id && x.replay_id === g.replay_id && x.round === i + 1);
      if (r && (r.super_end ?? 0) >= 3) full++;
    });
  }
  return { lost, full };
}

// The set narrowed to one game (replay ID), or all games with k = 1 / games so counts can be shown as per-game averages.
// One game: hits, events, resources and games filtered to it, and each player's stats from game_stats (empty for sets
// reviewed before game_stats existed; `perGameStats` says whether they're there). Rates and per-round numbers need no k.
export function scope(d: any, game: string) {
  const g = game && d.games.some((x: any) => x.replay_id === game) ? game : '';
  if (!g) return { ...d, game: '', k: 1 / Math.max(1, d.games.length), perGameStats: true };
  const only = (xs: any[]) => xs.filter((x: any) => x.replay_id === g);
  return { ...d, game: g, k: 1, games: only(d.games), hits: only(d.hits), events: only(d.events), resources: only(d.resources), lethal_chances: only(d.lethal_chances ?? []), throw_attempts: only(d.throw_attempts ?? []),
    perGameStats: d.players.every((p: any) => p.game_stats?.[g]),
    players: d.players.map((p: any) => ({ ...p, stats: p.game_stats?.[g] ?? {} })) };
}
// a count shown in scope: per-game average on All games, as is on one game
export const per = (d: any) => (v: number | null) => (v == null ? null : v * d.k);
