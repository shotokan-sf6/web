<script lang="ts">
  // Two players side by side, one row per stat: the stat, each player's value, and a pair of bars, one per player
  // (2026-12-08; replaced a split bar, which wrongly suggested the two values add up to a whole).
  //  - rate (a percentage of that player's own chances): each bar sits on its own 0-100% track, drawn in full, so
  //    "anti-aired 60%" and "anti-aired 25%" read as two separate scores, not a share.
  //  - count (per game, seconds, damage...): both bars share a scale that starts at zero (the row's larger value is the
  //    full width), so 1.3 vs 2.2 reads as a difference in size.
  // A true share of a whole (decision presses, live time) belongs in ShareSplit, not here.
  // `kind` is detected: a value formatted as a percentage is a rate; pass kind to override.
  import { pct0 } from '$lib/setStats';
  import { getContext, onDestroy } from 'svelte';
  type Item = { label: string; a: number | null; b: number | null; fmt?: (v: number) => string; note?: string; kind?: 'rate' | 'count' };
  let { names, items }: { names: [string, string]; items: Item[]; legend?: boolean } = $props();
  const show = (it: Item, v: number | null) => (v == null ? '—' : it.fmt ? it.fmt(v) : Number.isInteger(v) ? String(v) : v.toFixed(1));
  const kindOf = (it: Item) => it.kind ?? (it.fmt === pct0 || (it.a != null && show(it, it.a).endsWith('%')) || (it.b != null && show(it, it.b).endsWith('%')) ? 'rate' : 'count');
  const widths = (it: Item): [number, number] | null => {
    if (it.a == null && it.b == null) return null;
    const a = Math.max(0, it.a ?? 0), b = Math.max(0, it.b ?? 0);
    if (kindOf(it) === 'rate') return [Math.min(100, a), Math.min(100, b)];
    const m = Math.max(a, b);
    return m > 0 ? [(100 * a) / m, (100 * b) / m] : [0, 0];
  };
  const lead = (it: Item, k: 0 | 1) => it.a != null && it.b != null && it.a !== it.b && (k === 0 ? it.a > it.b : it.b > it.a);
  const hasRate = $derived(items.some((it) => kindOf(it) === 'rate'));
  // one explainer per page (TocLayout's claim); outside a TocLayout every table with a rate row shows it
  const claim = getContext<{ owner: number } | undefined>('pcKey');
  const me = Math.random() || 1;
  if (claim && !claim.owner && items.some((it) => kindOf(it) === 'rate')) claim.owner = me;
  onDestroy(() => { if (claim && claim.owner === me) claim.owner = 0; });
  const showKey = $derived(hasRate && (!claim || claim.owner === me));
</script>

<div class="wrap pc">
  <table>
    <thead><tr><th scope="col"><span class="sr">Stat</span></th><th scope="col" class="n"><i class="k k0" aria-hidden="true"></i>{names[0]}</th><th scope="col" class="bar-h"><span class="sr">Bars</span></th><th scope="col"><i class="k k1" aria-hidden="true"></i>{names[1]}</th></tr></thead>
    <tbody>
      {#each items as it}
        {@const w = widths(it)}
        {@const rate = kindOf(it) === 'rate'}
        <tr>
          <th scope="row">{it.label}{#if it.note}<span class="muted note">{it.note}</span>{/if}</th>
          <td class="n" class:lead={lead(it, 0)}>{show(it, it.a)}</td>
          <td class="bar-c">{#if w}
            <span class="pair" class:rate role="img" aria-label={`${names[0]} ${show(it, it.a)}, ${names[1]} ${show(it, it.b)}${rate ? ', each out of 100%' : ''}`}>
              <span class="track"><span class="fill f0" style:width={`${w[0]}%`}></span></span>
              <span class="track"><span class="fill f1" style:width={`${w[1]}%`}></span></span>
            </span>{/if}</td>
          <td class="n2" class:lead={lead(it, 1)}>{show(it, it.b)}</td>
        </tr>
      {/each}
    </tbody>
  </table>
</div>
{#if showKey}<p class="muted small key">Percentages: each player's bar is out of their own 100% (the grey track). Other rows: both bars share a scale from zero.</p>{/if}

<style>
  .pc { margin-top: 14px; }
  .pc table { font-variant-numeric: lining-nums tabular-nums; }
  .pc thead th { color: var(--fg); font-weight: 600; white-space: nowrap; }
  th[scope=row] { font-weight: 500; color: var(--fg); white-space: normal; min-width: 10rem; }
  .note { display: block; font-size: var(--fs-caption); font-weight: 400; }
  td.lead { font-weight: 700; }
  .bar-h, .bar-c { width: 38%; min-width: 90px; vertical-align: middle; }
  .pair { display: flex; flex-direction: column; gap: 3px; }
  .track { display: block; height: 7px; border-radius: 2px; }
  .rate .track { background: var(--chip); }          /* a rate's track is its 100% */
  .fill { display: block; height: 100%; border-radius: 2px; min-width: 0; }
  .f0 { background: var(--s1); } .f1 { background: var(--s2); }
  .k { display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 6px; vertical-align: -1px; }
  .k0 { background: var(--s1); } .k1 { background: var(--s2); }
  .key { margin-top: 4px; }
  .sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }
  .n2 { font-family: var(--font-num); font-size: .94em; white-space: nowrap; }   /* player two's figure in the numeric face too (2026-12-09) */
  /* phones (2026-12-09): the stat gets its own full-width line, then figure | bars | figure, so player two stays on screen */
  @media (max-width: 560px) {
    .pc thead tr, .pc tbody tr { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: center; column-gap: 10px; }
    .pc thead th:first-child { display: none; }
    .pc thead th.bar-h { visibility: hidden; }
    th[scope=row] { grid-column: 1 / -1; min-width: 0; padding-bottom: 2px; border: 0; }
    .pc td, .pc th { padding-top: 2px; padding-bottom: 2px; }
    .pc tbody tr { padding: 6px 0; border-bottom: 1px solid var(--line); }
    .bar-h, .bar-c { width: auto; min-width: 0; }
  }
</style>
