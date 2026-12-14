<script lang="ts">
  // Damage taken by situation (2026-12-08): a donut plus a bar per situation with its share and raw damage.
  // slices: [label, pct, damage total | null], every situation, largest share first (publish/derive taken_pie).
  // The donut names each situation at 5%+ (up to the palette's 8 slots, fixed order, never cycled) and folds the rest
  // into a grey "Other"; "Show all" lists every situation in the bars. A bar wears its slice's colour, so colour follows
  // the situation; situations inside Other are grey. Older snapshots send [label, pct] with an "Other" row: still drawn.
  let { slices, games = 0 }: { slices: [string, number, (number | null)?][]; games?: number } = $props();
  // display names for the analyzer's lenses (2026-11-28; 'Walked in' is forward only since 2026-12-04); others show as stored
  const LABELS: Record<string, string> = { 'Jumped': 'Got anti-aired', 'Walked in': 'Hit walking forward' };
  const name = (l: string) => LABELS[l] ?? l;
  const SLOT = ['var(--c1)', 'var(--c2)', 'var(--c3)', 'var(--c4)', 'var(--c5)'];   // situations are not players: no blue / orange
  const MIN = 5;   // a situation gets its own slice at 5% of the damage or more
  const R = 80, r0 = 50, C = 90;   // outer / inner radius, centre

  type Row = { key: string; label: string; v: number; dmg: number | null; fill: string; slice: number };
  // every situation with its colour and the donut slice it belongs to
  const rows = $derived.by(() => {
    const own = slices.filter(([l, v]) => l !== 'Other' && v >= MIN).slice(0, SLOT.length).map(([l]) => l);
    return slices.map(([l, v, d], i): Row => {
      const k = own.indexOf(l);
      return { key: l, label: l === 'Other' ? 'Other' : name(l), v, dmg: d ?? null, fill: k >= 0 ? SLOT[k] : 'var(--muted)', slice: k >= 0 ? k : own.length };
    });
  });
  // donut slices: the named ones, then Other (everything under 5%)
  const groups = $derived.by(() => {
    const named = rows.filter((r) => r.fill !== 'var(--muted)');
    const rest = rows.filter((r) => r.fill === 'var(--muted)');
    const g = named.map((r) => ({ label: r.label, v: r.v, dmg: r.dmg, fill: r.fill, n: 1 }));
    if (rest.length) g.push({ label: 'Other', v: rest.reduce((s, r) => s + r.v, 0), dmg: rest.some((r) => r.dmg != null) ? rest.reduce((s, r) => s + (r.dmg ?? 0), 0) : null, fill: 'var(--muted)', n: rest.length });
    return g;
  });
  const pt = (a: number, rad: number) => [C + rad * Math.sin(a), C - rad * Math.cos(a)];
  const arcs = $derived.by(() => {
    const tot = groups.reduce((s, x) => s + x.v, 0) || 1; let a = 0;
    return groups.map((g) => {
      const a0 = a, a1 = a + (2 * Math.PI * g.v) / tot; a = a1;
      const big = a1 - a0 > Math.PI ? 1 : 0;
      const [x0, y0] = pt(a0, R), [x1, y1] = pt(a1, R), [x2, y2] = pt(a1, r0), [x3, y3] = pt(a0, r0);
      const d = groups.length === 1
        ? `M${C} ${C - R}A${R} ${R} 0 1 1 ${C - 0.01} ${C - R}ZM${C} ${C - r0}A${r0} ${r0} 0 1 0 ${C + 0.01} ${C - r0}Z`
        : `M${x0} ${y0}A${R} ${R} 0 ${big} 1 ${x1} ${y1}L${x2} ${y2}A${r0} ${r0} 0 ${big} 0 ${x3} ${y3}Z`;
      return { ...g, d };
    });
  });

  let hover = $state<number | null>(null);   // donut slice index
  let all = $state(false);
  const hasDmg = $derived(rows.some((r) => r.dmg != null));
  const maxV = $derived(Math.max(...rows.map((r) => r.v), 1));
  const shown = $derived(all ? rows : rows.filter((r) => r.fill !== 'var(--muted)'));
  const hidden = $derived(rows.length - rows.filter((r) => r.fill !== 'var(--muted)').length);
  const pctf = (v: number) => `${v < 10 ? v.toFixed(1) : Math.round(v)}%`;
  const int = (v: number) => Math.round(v).toLocaleString('en-US');
  const perGame = (d: number | null) => (d == null || !games ? null : d / games);
</script>

<div class="dp card">
  <div class="top">
    <svg viewBox="0 0 180 180" width="180" height="180" role="img"
         aria-label={`Damage taken by situation: ${groups.map((g) => `${g.label} ${pctf(g.v)}`).join(', ')}`}>
      {#each arcs as s, i}
        <path d={s.d} fill={s.fill} stroke="var(--panel)" stroke-width="2" fill-rule="evenodd"
              opacity={hover == null || hover === i ? 1 : 0.35} role="presentation"
              onmouseenter={() => (hover = i)} onmouseleave={() => (hover = null)}><title>{s.label}: {pctf(s.v)}{s.n > 1 ? ` (${s.n} situations under ${MIN}%)` : ''}</title></path>
      {/each}
      {#if hover != null}
        <text x={C} y={C - 2} text-anchor="middle" class="big">{pctf(arcs[hover].v)}</text>
        <text x={C} y={C + 14} text-anchor="middle" class="tick">of damage taken</text>
      {:else}
        <text x={C} y={C + 4} text-anchor="middle" class="tick">damage taken</text>
      {/if}
    </svg>
    <ul class="legend">
      {#each arcs as s, i}
        <li class:on={hover === i} onmouseenter={() => (hover = i)} onmouseleave={() => (hover = null)}>
          <span class="key" style:background={s.fill}></span>{s.label}{#if s.n > 1}<span class="muted sub">({s.n} under {MIN}%)</span>{/if}
          <span class="pv">{pctf(s.v)}</span></li>
      {/each}
    </ul>
  </div>

  <table class="bars">
    <thead><tr><th>Situation</th><th class="barcol">Share of damage taken</th>{#if hasDmg}<th class="n">Per game</th><th class="n">Total</th>{/if}</tr></thead>
    <tbody>{#each shown as r}
      <tr class:on={hover != null && hover === r.slice && r.fill !== 'var(--muted)'} class:minor={r.fill === 'var(--muted)'}
          onmouseenter={() => { if (r.fill !== 'var(--muted)') hover = r.slice; }} onmouseleave={() => (hover = null)}>
        <td class="lbl"><span class="key" style:background={r.fill}></span>{r.label}</td>
        <td class="barcol"><div class="track" title={`${r.label}: ${pctf(r.v)} of damage taken${r.dmg != null ? `, ${int(r.dmg)} damage` : ''}`}>
          <div class="barbox"><div class="fill" style:width={`${(100 * r.v) / maxV}%`} style:background={r.fill}></div></div>
          <span class="pv">{pctf(r.v)}</span></div></td>
        {#if hasDmg}<td class="n">{perGame(r.dmg) != null ? int(perGame(r.dmg)!) : '—'}</td><td class="n">{r.dmg != null ? int(r.dmg) : '—'}</td>{/if}
      </tr>
    {/each}</tbody>
  </table>
  {#if hidden > 0}
    <button type="button" class="more" aria-expanded={all} onclick={() => (all = !all)}>
      {all ? `Show only situations at ${MIN}% or more` : `Show all ${rows.length} situations (${hidden} more under ${MIN}%)`}</button>
  {/if}
</div>

<style>
  .top { display: flex; flex-wrap: wrap; gap: 16px 24px; align-items: center; margin-bottom: 14px; }
  .top svg { flex: none; }
  .dp path { cursor: default; transition: opacity .12s; }
  .big { fill: var(--fg); font-family: var(--font-num); font-weight: 700; font-size: 22px; }
  .tick { fill: var(--muted); font-family: var(--font-num); font-size: var(--fs-chart); }
  .legend { list-style: none; margin: 0; padding: 0; flex: 1; min-width: 220px; columns: 2 220px; column-gap: 24px; font-size: var(--fs-small); }
  .legend li { display: flex; align-items: baseline; gap: 0; padding: 3px 6px; border-radius: 6px; break-inside: avoid; max-width: none; }
  .legend li.on { background: var(--chip); }
  .legend .sub { margin-left: .35em; }
  .legend .pv { margin-left: auto; padding-left: 10px; font-variant-numeric: tabular-nums; color: var(--fg); }
  .key { display: inline-block; flex: none; width: 10px; height: 10px; border-radius: 3px; margin-right: 8px; vertical-align: -1px; }
  .bars td { vertical-align: middle; }
  .bars .lbl { white-space: nowrap; }
  .bars tr.on td { background: var(--chip); }
  .bars tr.minor .lbl { color: var(--muted); }
  .barcol { width: 45%; }
  .track { display: flex; align-items: center; gap: 8px; }
  .fill { height: 12px; min-width: 2px; border-radius: 0 4px 4px 0; flex: none; }
  .track .pv { font-variant-numeric: tabular-nums; white-space: nowrap; flex: none; min-width: 3.2em; text-align: right; }
  .barbox { flex: 1; min-width: 0; }   /* the bar scales inside its own box, so the % beside it never overlaps (2026-12-09) */
  .legend .pv { flex: none; }
  .more { margin-top: 10px; font: inherit; font-size: var(--fs-small); color: var(--fg); background: var(--chip); border: 1px solid var(--line); border-radius: 999px; padding: 6px 14px; cursor: pointer; }
  .more:hover { border-color: var(--accent); color: var(--accent); }
  @media (max-width: 700px) {
    .legend { columns: 1; min-width: 0; flex: 1 1 100%; }   /* under the pie, full width: beside it the legend got ~117px and long labels pushed the % off-screen (audit 2026-12-13) */
    /* bars stack under their label so the bar keeps a usable width */
    .bars thead { display: none; }
    .bars tr { display: grid; grid-template-columns: minmax(0, 1fr) auto auto; gap: 2px 12px;   /* minmax(0): the bar column gives way instead of pushing the row past the screen (audit 2026-12-13) */
              padding: 8px 0; border-bottom: 1px solid var(--line); }
    .bars td { border: 0; padding: 0; }
    .bars .lbl { grid-column: 1 / -1; white-space: normal; }
    .bars .barcol { width: auto; }
    .bars td.n::before { color: var(--muted); font-size: var(--fs-caption); margin-right: 4px; }
    .bars td.n:nth-child(3)::before { content: 'per game'; }
    .bars td.n:nth-child(4)::before { content: 'total'; }
  }
</style>
