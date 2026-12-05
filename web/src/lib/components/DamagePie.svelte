<script lang="ts">
  // Damage taken by situation: a donut of [label, pct] slices (top 5 + Other, summing to ~100), largest first, clockwise from 12 o'clock.
  // Slots 1-5 of the site's categorical palette (validated in ring order, wrap included, light and dark); "Other" is neutral grey.
  let { slices }: { slices: [string, number][] } = $props();
  // display names for the analyzer's lenses (2026-11-28; 'Walked in' is forward only since 2026-12-04); others show as stored
  const LABELS: Record<string, string> = { 'Jumped': 'Got anti-aired', 'Walked in': 'Hit walking forward' };
  const name = (l: string) => LABELS[l] ?? l;
  const SLOT = ['var(--dp-s1)', 'var(--dp-s2)', 'var(--dp-s3)', 'var(--dp-s4)', 'var(--dp-s5)'];
  const R = 80, r0 = 50, C = 90;   // outer / inner radius, centre
  const color = (label: string, i: number) => (label === 'Other' ? 'var(--muted)' : SLOT[i] ?? 'var(--muted)');
  let hover = $state<number | null>(null);
  const pt = (a: number, rad: number) => [C + rad * Math.sin(a), C - rad * Math.cos(a)];
  const arcs = $derived.by(() => {
    const tot = slices.reduce((s, x) => s + x[1], 0) || 1; let a = 0;
    return slices.map(([label, v], i) => {
      const a0 = a, a1 = a + (2 * Math.PI * v) / tot; a = a1;
      const big = a1 - a0 > Math.PI ? 1 : 0;
      const [x0, y0] = pt(a0, R), [x1, y1] = pt(a1, R), [x2, y2] = pt(a1, r0), [x3, y3] = pt(a0, r0);
      const d = slices.length === 1
        ? `M${C} ${C - R}A${R} ${R} 0 1 1 ${C - 0.01} ${C - R}ZM${C} ${C - r0}A${r0} ${r0} 0 1 0 ${C + 0.01} ${C - r0}Z`
        : `M${x0} ${y0}A${R} ${R} 0 ${big} 1 ${x1} ${y1}L${x2} ${y2}A${r0} ${r0} 0 ${big} 0 ${x3} ${y3}Z`;
      return { label: name(label), v, d, fill: color(label, i) };
    });
  });
  const fmt = (v: number) => `${Math.round(v)}%`;
</script>

<div class="dp card">
  <svg viewBox="0 0 180 180" width="180" height="180" role="img"
       aria-label={`Damage taken by situation: ${slices.map(([l, v]) => `${name(l)} ${fmt(v)}`).join(', ')}`}>
    {#each arcs as s, i}
      <path d={s.d} fill={s.fill} stroke="var(--panel)" stroke-width="2" fill-rule="evenodd"
            opacity={hover == null || hover === i ? 1 : 0.35} role="presentation"
            onmouseenter={() => (hover = i)} onmouseleave={() => (hover = null)}><title>{s.label}: {fmt(s.v)}</title></path>
    {/each}
    {#if hover != null}
      <text x={C} y={C - 2} text-anchor="middle" class="big">{fmt(arcs[hover].v)}</text>
      <text x={C} y={C + 14} text-anchor="middle" class="tick">of damage taken</text>
    {:else}
      <text x={C} y={C + 4} text-anchor="middle" class="tick">damage taken</text>
    {/if}
  </svg>
  <table class="legend">
    <thead><tr><th>Where it came from</th><th class="n">Share</th></tr></thead>
    <tbody>{#each arcs as s, i}
      <tr class:on={hover === i} onmouseenter={() => (hover = i)} onmouseleave={() => (hover = null)}>
        <td><span class="key" style:background={s.fill}></span>{s.label}</td><td class="n">{fmt(s.v)}</td></tr>
    {/each}</tbody>
  </table>
</div>

<style>
  .dp { display: flex; flex-wrap: wrap; gap: 20px; align-items: center;
        --dp-s1: #257de0; --dp-s2: #f47230; --dp-s3: #00b894; --dp-s4: #f2a600; --dp-s5: #ee7fac; }
  @media (prefers-color-scheme: dark) { .dp { --dp-s1: #338ced; --dp-s2: #e76624; --dp-s3: #00a888; --dp-s4: #d28e05; --dp-s5: #e24d8b; } }
  .dp svg { flex: none; }
  .dp path { cursor: default; transition: opacity .12s; }
  .big { fill: var(--fg); font-family: Georgia, serif; font-size: 22px; }
  .tick { fill: var(--muted); font-size: 11px; }
  .legend { flex: 1; min-width: 240px; width: auto; }
  .legend tr.on td { background: var(--chip); }
  .key { display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 8px; vertical-align: -1px; }
</style>
