<script lang="ts">
  // Two-player comparison table: one row per stat with both players' values and a split bar between them (each side's
  // share of the two values). Player colours are categorical slots 1-2, the same as the set's spectra radar.
  type VRow = { label: string; a: number | null; b: number | null; fmt?: (v: number) => string; note?: string; noBar?: boolean };
  let { names, rows }: { names: [string, string]; rows: VRow[] } = $props();
  const show = (r: VRow, v: number | null) => (v == null ? '—' : r.fmt ? r.fmt(v) : Number.isInteger(v) ? String(v) : v.toFixed(1));
  const split = (r: VRow) => {
    const a = Math.max(0, r.a ?? 0), b = Math.max(0, r.b ?? 0), t = a + b;
    return t ? (100 * a) / t : null;
  };
</script>

<div class="wrap card vs" style="padding:0"><table>
  <thead><tr><th>Stat</th><th class="n"><span class="key" style="background:var(--vs-1)"></span>{names[0]}</th><th style="width:30%"><span class="sr">Split</span></th><th><span class="key" style="background:var(--vs-2)"></span>{names[1]}</th></tr></thead>
  <tbody>{#each rows as r}
    {@const sa = split(r)}
    <tr><td>{r.label}{#if r.note} <span class="muted small">({r.note})</span>{/if}</td>
      <td class="n">{show(r, r.a)}</td>
      <td>{#if sa != null && !r.noBar}
        <div class="split" role="img" aria-label={`${names[0]} ${show(r, r.a)}, ${names[1]} ${show(r, r.b)}`} title={`${names[0]} ${show(r, r.a)} · ${names[1]} ${show(r, r.b)}`}>
          {#if sa > 0}<div style:width={`${sa}%`} style:background="var(--vs-1)"></div>{/if}
          {#if sa < 100}<div style:width={`${100 - sa}%`} style:background="var(--vs-2)"></div>{/if}
        </div>{/if}</td>
      <td>{show(r, r.b)}</td></tr>
  {/each}</tbody></table></div>

<style>
  .vs { --vs-1: #257de0; --vs-2: #f47230; }
  @media (prefers-color-scheme: dark) { .vs { --vs-1: #338ced; --vs-2: #e76624; } }
  .split { display: flex; gap: 2px; height: 10px; min-width: 80px; }
  .split div { height: 100%; border-radius: 3px; min-width: 2px; }
  .key { display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 6px; vertical-align: -1px; }
  .sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }
</style>
