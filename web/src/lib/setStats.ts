// Helpers for the set page's stat tabs (Button Economy, Drive efficiency, Neutral / Footsies, Offense / Defense).
// Everything comes from GET /sets/{key}: players[].stats (set_stats metrics), hits, events, resources and games.
export type P = { player_id: number; name: string; character: string; stats: Record<string, number> };

export const st = (p: P, k: string): number | null => (p.stats?.[k] ?? null);
export const games = (p: P) => p.stats?.games || 1;
export const perGame = (p: P, k: string) => { const v = st(p, k); return v == null ? null : v / games(p); };
export const rate = (p: P, a: string, b: string) => { const n = st(p, b); return n ? (100 * (st(p, a) ?? 0)) / n : null; };
export const pct0 = (v: number) => `${Math.round(v)}%`;
const minus = (s: string) => s.replace(/^-/, '−');   // a true minus sign lines up with the figures (audit 2026-12-13)
export const f1 = (v: number) => minus(Math.abs(v) >= 100 ? Math.round(v).toLocaleString() : v.toFixed(1));
export const f2 = (v: number) => v.toFixed(2);
export const int = (v: number) => minus(Math.round(v).toLocaleString());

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
// ---- characters per game (tools T-152, 2026-12-19): a player can switch character between games. The set's character
// (player_set / set_summary) is the one played most, ties to the first; games carry each game's own.
const gameChar = (g: any, pid: number): string | null => (g.p1_player_id === pid ? g.p1_char : g.p2_player_id === pid ? g.p2_char : null);
// "Elena (G1 Chun-Li)" when the player switched mid-set, else the set's character; `main` is the stored set character
export function charLabel(d: any, pid: number, main?: string | null): string {
  const p = (d.players ?? []).find((x: any) => x.player_id === pid);
  const m = main ?? p?.character ?? '';
  const other: Record<string, number[]> = {};
  for (const g of d.games ?? []) { const c = gameChar(g, pid); if (c && c !== m) (other[c] ??= []).push(g.game_no); }
  const runs = (ns: number[]) => {   // [1, 2, 3, 5] -> 'G1-3, G5'
    const out: string[] = []; let a = ns[0];
    ns.forEach((x, i) => { if (ns[i + 1] !== x + 1) { out.push(a === x ? `G${a}` : `G${a}-${x}`); a = ns[i + 1]; } });
    return out.join(', ');
  };
  const parts = Object.entries(other).map(([c, ns]) => `${runs(ns)} ${c}`);
  return parts.length && (d.games ?? []).some((g: any) => gameChar(g, pid) === m) ? `${m} (${parts.join('; ')})` : m;
}

export function scope(d: any, game: string) {
  const g = game && d.games.some((x: any) => x.replay_id === game) ? game : '';
  // the players' character as shown: the switch spelled out on All games, the game's own character on one game (T-152)
  if (!g) return { ...d, game: '', k: 1 / Math.max(1, d.games.length), perGameStats: true,
    players: d.players.map((p: any) => ({ ...p, character: charLabel(d, p.player_id) })) };
  const one = d.games.find((x: any) => x.replay_id === g);
  const only = (xs: any[]) => xs.filter((x: any) => x.replay_id === g);
  return { ...d, game: g, k: 1, games: only(d.games), hits: only(d.hits), events: only(d.events), resources: only(d.resources), lethal_chances: only(d.lethal_chances ?? []), throw_attempts: only(d.throw_attempts ?? []), pokes: only(d.pokes ?? []), oki_strings: only(d.oki_strings ?? []), pressure_strings: only(d.pressure_strings ?? []),
    perGameStats: d.players.every((p: any) => p.game_stats?.[g]),
    players: d.players.map((p: any) => ({ ...p, character: gameChar(one, p.player_id) ?? p.character, stats: p.game_stats?.[g] ?? {} })) };
}
// a count shown in scope: per-game average on All games, as is on one game
export const per = (d: any) => (v: number | null) => (v == null ? null : v * d.k);

// ---- pokes, oki and pressure strings (2026-12-13; definitions in docs/situations.md)
const HIT = new Set(['hit', 'counter hit', 'punish counter']);
const top1 = (xs: (string | null)[]) => {
  const m: Record<string, number> = {};
  for (const x of xs) if (x) m[x] = (m[x] ?? 0) + 1;
  const e = Object.entries(m).sort((a, b) => b[1] - a[1])[0];
  return e ? `${e[0]} (${e[1]})` : '-';
};
// the follow-up named by the move itself (5HK, Spiral Arrow, Drive Rush) when it was a press; throws stay 'throw' (2026-12-13)
const followName = (x: any) =>
  (x.follow === 'button' || x.follow === 'special') && x.next_move ? x.next_move : x.follow === 'throw' ? 'throw' : x.follow;
// one row per poke button: count, mean range in squares, hit / got hit / whiff shares, net damage per poke, the usual follow-up
export function pokeTable(d: any, pid: number, cls = 'poke') {
  const mine = (d.pokes ?? []).filter((x: any) => x.attacker_id === pid && (x.class ?? 'poke') === cls);
  const by: Record<string, any[]> = {};
  for (const x of mine) (by[x.move] ??= []).push(x);
  const rows = Object.entries(by).map(([move, xs]) => ({
    move, n: xs.length, sq: xs.reduce((s, x) => s + (x.distance ?? 0), 0) / xs.length / 2,
    hit: (100 * xs.filter((x) => HIT.has(x.result)).length) / xs.length,
    gotHit: (100 * xs.filter((x) => String(x.result).startsWith('got')).length) / xs.length,
    whiff: (100 * xs.filter((x) => x.result === 'whiff').length) / xs.length,
    reward: xs.reduce((s, x) => s + (x.reward ?? 0), 0) / xs.length,
    follow: top1(xs.map(followName)),
  })).sort((a, b) => b.n - a.n);
  const total = mine.reduce((s: number, x: any) => s + (x.reward ?? 0), 0);
  return { rows, n: mine.length, total, per: mine.length ? total / mine.length : null };
}
// a player's oki or pressure strings: counts, frame-trap / gapped shares of the follow-ups, net damage per string, and the
// most common strings written press by press
export function stringSummary(rows: any[], pid: number) {
  const mine = (rows ?? []).filter((x: any) => x.attacker_id === pid);
  const by: Record<string, any[]> = {};
  for (const x of mine) (by[`${x.replay_id}|${x.string_no}`] ??= []).push(x);
  const strings = Object.values(by).map((xs) => xs.sort((a, b) => a.idx - b.idx));
  const fol = mine.filter((x: any) => x.idx > 1 && !['approach', 'frame kill', 'first press', 'opener'].includes(x.kind));
  const ft = fol.filter((x: any) => x.kind === 'frame trap' || x.kind === 'blockstring').length;
  const gap = fol.filter((x: any) => x.kind === 'gapped').length;
  const dmg = mine.reduce((s: number, x: any) => s + (x.damage ?? 0), 0);
  // 2026-12-14 (tools shared_core_turns._string_counts): which press landed, reversals apart from other got-hits, dealt and taken beside the net
  const dealt = mine.reduce((s: number, x: any) => s + Math.max(0, x.damage ?? 0), 0);
  const taken = -mine.reduce((s: number, x: any) => s + Math.min(0, x.damage ?? 0), 0);
  const land = { first: 0, followup: 0, throw: 0, shimmy: 0 }; let reversal = 0, gotHit = 0;
  for (const xs of strings) {
    const real = xs.filter((x) => !['approach', 'frame kill'].includes(x.kind)), first = real.length ? real[0].idx : null;
    for (const x of xs) {
      if (x.result === 'throw') land.throw++;
      else if (x.result === 'hit') x.idx === first ? land.first++ : land.followup++;
      else if (x.result === 'got hit') x.hit_kind === 'reversal' ? reversal++ : gotHit++;
      else if (x.end_reason === 'shimmy hit') land.shimmy++;
    }
  }
  const landed = land.first + land.followup + land.throw + land.shimmy, ns = strings.length;
  const label = (xs: any[]) => xs.map((x) => (x.kind === 'approach' ? x.move : x.kind === 'frame kill' ? `${x.move} (frame kill)` : `${x.move}${x.result === 'blocked' ? (x.end_reason === 'shimmy hit' ? ' (shimmy, then hit)' : '') : ` (${x.result === 'got hit' && x.hit_kind === 'reversal' ? 'beaten by a reversal' : x.result})`}`)).join(' > ');
  const common: Record<string, { n: number; dmg: number }> = {};
  for (const xs of strings) { const k = label(xs); common[k] ??= { n: 0, dmg: 0 }; common[k].n++; common[k].dmg += xs.reduce((s, x) => s + (x.damage ?? 0), 0); }
  return {
    n: strings.length, presses: mine.filter((x: any) => !['approach', 'frame kill'].includes(x.kind)).length, followups: fol.length,
    ftPct: fol.length ? (100 * ft) / fol.length : null, gapPct: fol.length ? (100 * gap) / fol.length : null,
    throws: fol.filter((x: any) => x.kind === 'throw').length, dmgPer: strings.length ? dmg / strings.length : null,
    landed, land, reversal, gotHit, landedPct: ns ? (100 * landed) / ns : null, reversalPct: ns ? (100 * reversal) / ns : null,
    gotHitPct: ns ? (100 * gotHit) / ns : null, dealtPer: ns ? dealt / ns : null, takenPer: ns ? taken / ns : null, perLanded: landed ? dealt / landed : null,
    common: Object.entries(common).sort((a, b) => b[1].n - a[1].n).slice(0, 6),
  };
}
