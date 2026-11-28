// Archetype reads from a player's set timeline (GET /players/{id}/archetypes .timeline), optionally for one character.
// Same rules as the publish step's player_profile: the modal archetype (ties go to the one read most recently),
// confidence Low under 2 reads, High with 4+ reads and 75%+ agreement, else Medium.
export type TSet = { archetype: string | null; character: string | null; won: number | null };

export function archetypeOf(timeline: TSet[], character = '') {
  const reads = timeline.filter((t) => t.archetype && (!character || t.character === character));
  const cnt = new Map<string, number>();
  for (const t of reads) cnt.set(t.archetype!, (cnt.get(t.archetype!) ?? 0) + 1);
  if (!cnt.size) return { archetype: null, n: 0, reads: 0, confidence: 'Low', deviation_rate: null, deviation_n: 0 };
  const mx = Math.max(...cnt.values());
  const top = [...reads].reverse().find((t) => cnt.get(t.archetype!) === mx)!.archetype!;
  const n = cnt.get(top)!;
  const confidence = reads.length < 2 ? 'Low' : reads.length >= 4 && n / reads.length >= 0.75 ? 'High' : 'Medium';
  const dev = reads.length - n;
  return { archetype: top, n, reads: reads.length, confidence, deviation_rate: dev / reads.length, deviation_n: dev };
}

// archetype -> {sets, wins, losses}, most-read first
export function archetypeCounts(timeline: TSet[], character = '') {
  const m = new Map<string, { archetype: string; sets: number; wins: number; losses: number }>();
  for (const t of timeline) {
    if (!t.archetype || (character && t.character !== character)) continue;
    const r = m.get(t.archetype) ?? { archetype: t.archetype, sets: 0, wins: 0, losses: 0 };
    r.sets++; if (t.won === 1) r.wins++; else if (t.won === 0) r.losses++;
    m.set(t.archetype, r);
  }
  return [...m.values()].sort((a, b) => b.sets - a.sets || a.archetype.localeCompare(b.archetype));
}
