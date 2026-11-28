<script lang="ts">
  // Spectra radar: one spoke per axis on a 1-5 scale (rings at 1-5), one outlined polygon per series (player).
  // Series colours are categorical slots 1-2 (validated light and dark); axes a series has no score for are skipped.
  // Hover a point for its score; the legend names each series, and the page's spectrum bars carry the full detail.
  let { axes, series }: { axes: string[]; series: { name: string; values: (number | null)[] }[] } = $props();
  const SLOT = ['var(--rd-1)', 'var(--rd-2)'];
  const S = 340, C = S / 2, R = 118;
  const short: Record<string, string> = { 'Temperament (defense)': 'Temper. (def)', 'Temperament (offense)': 'Temper. (off)', 'Risk tolerance': 'Risk', 'Resource use': 'Resources' };
  const ang = (i: number) => -Math.PI / 2 + (2 * Math.PI * i) / axes.length;
  const pt = (i: number, v: number) => [C + ((v - 1) / 4) * R * Math.cos(ang(i)), C + ((v - 1) / 4) * R * Math.sin(ang(i))];
  const ring = (v: number) => axes.map((_, i) => pt(i, v).join(',')).join(' ');
  let hover = $state<number | null>(null);
</script>

<div class="radar">
  <svg viewBox={`-40 -14 ${S + 80} ${S + 28}`} width="100%" style="max-width:420px" role="img"
       aria-label={`Spectra (1-5): ${series.map((s) => `${s.name}: ${axes.map((a, i) => `${a} ${s.values[i] ?? 'no data'}`).join(', ')}`).join('; ')}`}>
    {#each [1, 2, 3, 4, 5] as v}<polygon points={ring(v)} fill="none" stroke="var(--line)" stroke-width={v === 3 ? 1.4 : 1} />{/each}
    {#each axes as a, i}
      {@const [x, y] = pt(i, 5)}{@const [lx, ly] = pt(i, 5.55)}
      <line x1={C} y1={C} x2={x} y2={y} stroke="var(--line)" stroke-width="1" />
      <text x={lx} y={ly} class="lbl" text-anchor={Math.abs(lx - C) < 8 ? 'middle' : lx > C ? 'start' : 'end'} dominant-baseline="middle">{short[a] ?? a}</text>
    {/each}
    {#each series as s, k}
      {@const idx = s.values.map((v, i) => (v == null ? -1 : i)).filter((i) => i >= 0)}
      <polygon points={idx.map((i) => pt(i, s.values[i]!).join(',')).join(' ')} fill={SLOT[k]} fill-opacity={hover == null || hover === k ? 0.14 : 0.04}
               stroke={SLOT[k]} stroke-width="2" stroke-linejoin="round" opacity={hover == null || hover === k ? 1 : 0.35} />
      {#each idx as i}{@const [x, y] = pt(i, s.values[i]!)}
        <circle cx={x} cy={y} r="4" fill={SLOT[k]} stroke="var(--panel)" stroke-width="2" opacity={hover == null || hover === k ? 1 : 0.35}><title>{s.name}: {axes[i]} {s.values[i]}</title></circle>
      {/each}
    {/each}
  </svg>
  <div class="legend small">
    {#each series as s, k}<button type="button" onmouseenter={() => (hover = k)} onmouseleave={() => (hover = null)} onfocus={() => (hover = k)} onblur={() => (hover = null)}>
      <span class="key" style:background={SLOT[k]}></span>{s.name}</button>{/each}
    <span class="muted">1 (centre) to 5 (edge); the middle ring is 3</span>
  </div>
</div>

<style>
  .radar { --rd-1: #257de0; --rd-2: #f47230; }
  @media (prefers-color-scheme: dark) { .radar { --rd-1: #338ced; --rd-2: #e76624; } }
  svg { display: block; margin: 0 auto; overflow: visible; }
  .lbl { fill: var(--muted); font-size: 11px; }
  .legend { display: flex; flex-wrap: wrap; gap: 12px; justify-content: center; align-items: center; margin-top: 6px; }
  .legend button { font: inherit; background: none; border: 0; color: var(--fg); cursor: default; padding: 0; }
  .key { display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 6px; vertical-align: -1px; }
</style>
