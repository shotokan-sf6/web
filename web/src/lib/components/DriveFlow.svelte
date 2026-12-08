<script lang="ts">
  // Drive in and out per round (2026-12-08): one row per player, a diverging bar from a zero line. Left: Drive that left
  // the gauge (spent, lost blocking, lost getting hit), stacked; right: Drive gained. Both players share one scale so
  // the rows compare. Colours are categorical slots 3-6 in fixed order (slots 1-2 are the players elsewhere on the page),
  // a legend names them, the net is printed, and hover gives each value.
  type Row = { name: string; out: number[]; gained: number };
  let { rows, unit = ' bars', fmt = (v: number) => v.toFixed(1) }: { rows: Row[]; unit?: string; fmt?: (v: number) => string } = $props();
  const OUT = ['Spent', 'Lost blocking', 'Lost getting hit'];
  const COL = ['var(--df-3)', 'var(--df-4)', 'var(--df-5)'];
  const max = $derived(Math.max(1e-9, ...rows.flatMap((r) => [r.out.reduce((a, b) => a + b, 0), r.gained])));
  const sum = (xs: number[]) => xs.reduce((a, b) => a + Math.max(0, b), 0);
</script>

<div class="df">
  <div class="legend small">
    {#each OUT as p, i}<span><span class="key" style:background={COL[i]}></span>{p}</span>{/each}
    <span><span class="key" style="background:var(--df-6)"></span>Gained (hits, blocks, parries)</span>
  </div>
  <div class="head small muted"><span></span><span class="l">← Drive out</span><span class="r">Drive in →</span><span></span></div>
  {#each rows as r}
    {@const o = sum(r.out)}
    {@const net = r.gained - o}
    <div class="row" role="img" aria-label={`${r.name}: out ${OUT.map((p, i) => `${p} ${fmt(r.out[i])}`).join(', ')}; gained ${fmt(r.gained)}; net ${fmt(net)}${unit}`}>
      <div class="name small">{r.name}</div>
      <div class="side left"><div class="stack" style:width={`${(100 * o) / max}%`}>
        {#each [...r.out].reverse() as v, j}{@const i = r.out.length - 1 - j}
          {#if v > 0}<div class="seg" style:flex-grow={v} style:background={COL[i]} title={`${r.name}: ${OUT[i]} ${fmt(v)}${unit}`}></div>{/if}
        {/each}</div></div>
      <div class="side right"><div class="stack" style:width={`${(100 * Math.max(0, r.gained)) / max}%`}>
        {#if r.gained > 0}<div class="seg" style:flex-grow="1" style="background:var(--df-6)" title={`${r.name}: gained ${fmt(r.gained)}${unit}`}></div>{/if}</div></div>
      <div class="net small">net <b>{net > 0 ? '+' : ''}{fmt(net)}</b></div>
    </div>
  {/each}
</div>

<style>
  .df { --df-3: #00b894; --df-4: #f2a600; --df-5: #ee7fac; --df-6: #008a17; }
  @media (prefers-color-scheme: dark) { .df { --df-3: #00a888; --df-4: #d28e05; --df-5: #e24d8b; --df-6: #0aac23; } }
  .legend { display: flex; flex-wrap: wrap; gap: 12px; margin-bottom: 8px; }
  .key { display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 6px; vertical-align: -1px; }
  .head, .row { display: grid; grid-template-columns: 150px minmax(0, 1fr) minmax(0, 1fr) 80px; gap: 0 2px; align-items: center; }
  .head .l { text-align: right; padding-right: 8px; } .head .r { padding-left: 8px; }
  .row { margin: 8px 0; }
  .name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; padding-right: 10px; }
  .side { height: 18px; display: flex; min-width: 0; overflow: hidden; }
  .stack { flex: none; max-width: 100%; }
  .left { justify-content: flex-end; border-right: 2px solid var(--fg); }
  .stack { display: flex; gap: 2px; height: 100%; }
  .seg { flex-basis: 0; min-width: 2px; height: 100%; }
  .left .seg:first-child { border-radius: 4px 0 0 4px; }
  .right .seg { border-radius: 0 4px 4px 0; }
  .net { text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; }
  @media (max-width: 700px) {
    .head, .row { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); }
    .head > span:first-child, .head > span:last-child { display: none; }
    .name { grid-column: 1 / -1; } .net { grid-column: 1 / -1; text-align: left; }
  }
</style>
