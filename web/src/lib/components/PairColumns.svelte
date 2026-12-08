<script lang="ts">
  // Two players side by side, one row per stat (2026-12-08, replaced the one-card-per-stat bar panels): the stat, each
  // player's value, and a split bar between them showing how the pair divides (each row on its own scale, since the stats
  // have different units). Player colours are --s1 / --s2, as in the set Summary. Use it for counts and rates; a share of
  // the set belongs in ShareSplit.
  type Item = { label: string; a: number | null; b: number | null; fmt?: (v: number) => string; note?: string };
  let { names, items }: { names: [string, string]; items: Item[]; legend?: boolean } = $props();
  const show = (it: Item, v: number | null) => (v == null ? '—' : it.fmt ? it.fmt(v) : Number.isInteger(v) ? String(v) : v.toFixed(1));
  const split = (it: Item) => { const a = Math.max(0, it.a ?? 0), b = Math.max(0, it.b ?? 0); return a + b > 0 ? (100 * a) / (a + b) : null; };
  const lead = (it: Item, k: 0 | 1) => it.a != null && it.b != null && it.a !== it.b && (k === 0 ? it.a > it.b : it.b > it.a);
</script>

<div class="wrap pc">
  <table>
    <thead><tr><th scope="col"><span class="sr">Stat</span></th><th scope="col" class="n"><i class="k k0" aria-hidden="true"></i>{names[0]}</th><th scope="col" class="bar-h"><span class="sr">Split</span></th><th scope="col"><i class="k k1" aria-hidden="true"></i>{names[1]}</th></tr></thead>
    <tbody>
      {#each items as it}
        {@const sp = split(it)}
        <tr>
          <th scope="row">{it.label}{#if it.note}<span class="muted note">{it.note}</span>{/if}</th>
          <td class="n" class:lead={lead(it, 0)}>{show(it, it.a)}</td>
          <td class="bar-c">{#if sp != null}<span class="split" role="img" aria-label={`${names[0]} ${show(it, it.a)}, ${names[1]} ${show(it, it.b)}`}><span class="sa" style:width={`${sp}%`}></span><span class="sb"></span></span>{/if}</td>
          <td class:lead={lead(it, 1)}>{show(it, it.b)}</td>
        </tr>
      {/each}
    </tbody>
  </table>
</div>

<style>
  .pc { margin-top: 14px; }
  .pc table { font-variant-numeric: lining-nums tabular-nums; }
  .pc thead th { color: var(--fg); font-weight: 600; white-space: nowrap; }
  th[scope=row] { font-weight: 500; color: var(--fg); white-space: normal; min-width: 10rem; }
  .note { display: block; font-size: .8rem; font-weight: 400; }
  td.lead { font-weight: 700; }
  .bar-h, .bar-c { width: 38%; min-width: 90px; vertical-align: middle; }
  .split { display: flex; height: 10px; border-radius: 999px; overflow: hidden; background: var(--chip); }
  .sa { background: var(--s1); }
  .sb { flex: 1; background: var(--s2); margin-left: 2px; }
  .k { display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 6px; vertical-align: -1px; }
  .k0 { background: var(--s1); } .k1 { background: var(--s2); }
  .sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }
  @media (max-width: 560px) { .bar-h, .bar-c { width: 25%; min-width: 60px; } }
</style>
