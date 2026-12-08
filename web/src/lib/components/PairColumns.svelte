<script lang="ts">
  // Two players side by side, one small panel per stat (2026-12-08): a pair of vertical bars from a zero baseline,
  // each panel on its own scale (the stats have different units, so they never share an axis). Player colours are
  // categorical slots 1-2, as in Versus and the set's spectra radar. Values are printed above the bars in text ink;
  // hover a bar for the full reading. Use it for counts and rates; a share of the set belongs in ShareSplit.
  type Item = { label: string; a: number | null; b: number | null; fmt?: (v: number) => string; note?: string };
  let { names, items, legend = true }: { names: [string, string]; items: Item[]; legend?: boolean } = $props();
  const show = (it: Item, v: number | null) => (v == null ? '—' : it.fmt ? it.fmt(v) : Number.isInteger(v) ? String(v) : v.toFixed(1));
  const h = (it: Item, v: number | null) => { const m = Math.max(it.a ?? 0, it.b ?? 0); return v == null || m <= 0 ? 0 : (100 * Math.max(0, v)) / m; };
</script>

<div class="pc">
  {#if legend}<div class="legend small">{#each names as n, k}<span><span class="key" style:background={`var(--pc-${k + 1})`}></span>{n}</span>{/each}</div>{/if}
  <div class="panels">
    {#each items as it}
      <figure class="panel" aria-label={`${it.label}: ${names[0]} ${show(it, it.a)}, ${names[1]} ${show(it, it.b)}`}>
        <div class="plot">
          {#each [it.a, it.b] as v, k}
            <div class="col" title={`${names[k]}: ${it.label} ${show(it, v)}`}>
              <span class="val">{show(it, v)}</span>
              <div class="bar" style:height={`${h(it, v)}%`} style:background={`var(--pc-${k + 1})`} class:zero={!h(it, v)}></div>
            </div>
          {/each}
        </div>
        <figcaption>{it.label}{#if it.note}<span class="muted note">({it.note})</span>{/if}</figcaption>
      </figure>
    {/each}
  </div>
</div>

<style>
  .pc { --pc-1: #257de0; --pc-2: #f47230; }
  @media (prefers-color-scheme: dark) { .pc { --pc-1: #338ced; --pc-2: #e76624; } }
  .pc { margin-top: 14px; }
  .note { display: block; font-size: .8rem; }
  .legend { display: flex; flex-wrap: wrap; gap: 14px; margin-bottom: 10px; }
  .key { display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 6px; vertical-align: -1px; }
  .panels { display: grid; gap: 12px; grid-template-columns: repeat(auto-fill, minmax(160px, 1fr)); }
  .panel { margin: 0; background: var(--panel); border: 1px solid var(--line); border-radius: var(--radius); padding: 10px 12px 10px; }
  .plot { display: flex; justify-content: center; align-items: flex-end; gap: 2px; height: 120px; border-bottom: 1px solid var(--muted); padding-top: 20px; }
  .col { position: relative; width: 48px; height: 100%; display: flex; flex-direction: column; justify-content: flex-end; align-items: center; }
  .bar { width: 100%; border-radius: 4px 4px 0 0; min-height: 0; }
  .bar.zero { height: 0 !important; }
  .val { font-size: .78rem; font-variant-numeric: tabular-nums; white-space: nowrap; margin-bottom: 3px; color: var(--fg); }
  figcaption { font-size: .85rem; margin-top: 8px; text-align: center; line-height: 1.35; }
</style>
