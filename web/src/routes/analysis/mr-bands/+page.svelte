<script lang="ts">
  // Stats by MR band: how players differ by MR band (GET /analysis/mr-bands). Bands are columns; each row is one measure,
  // with the band means and n, and a trend line across the bands (low to high MR) beside it. Notes at the top are
  // hand-written from these numbers (web/src/lib/mrBandsNotes.ts). A table of contents on the left jumps to each table.
  import { api } from '$lib/api';
  import { num } from '$lib/format';
  // decimals by size (2026-12-09): 1,234 / 12.3 / 1.23, so each measure reads at its own precision
  const dp = (v: number | null | undefined) => (v == null ? 0 : Math.abs(v) >= 100 ? 0 : Math.abs(v) >= 10 ? 1 : 2);
  import Loading from '$lib/components/Loading.svelte';
  import TocLayout from '$lib/components/TocLayout.svelte';
  import Spark from '$lib/components/Spark.svelte';
  import Bar from '$lib/components/Bar.svelte';
  import { NOTES, NOTES_AS_OF, NOTES_SAMPLE } from '$lib/mrBandsNotes';
  import ContextFilter from '$lib/components/ContextFilter.svelte';

  let view = $state('all');
  let detail = $state(false);   // show each cell's median and player-sets (was hover-only; phones can't hover, 2026-12-09)
  let context = $state('ranked');
  let data = $derived(api('/analysis/mr-bands', { view: view === 'others' ? 'others' : undefined, context }));
  const groups = ['Button economy', 'Drive economy', 'Offense, pressure and oki', 'Neutral', 'Defense'];
  const slug = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
  const TOC: [string, string][] = [['top', 'Return to top'], ['notes', 'What changes with MR'], ['biggest', 'Biggest differences'],
    ...groups.map((g): [string, string] => [slug(g), g]), ['damage-taken', 'Damage taken'], ['spectra', 'Spectra'], ['archetype-mix', 'Archetype mix']];
  const bandLabel = (d: any, id: string) => d.bands.find((b: any) => b.id === id)?.label ?? id;
  // archetype mix: fixed order and colour per archetype (categorical slots 1-4, validated as adjacent pairs, light and dark)
  const ARCH = ['Aggressive', 'Balanced', 'Defensive', 'Fundamentalist'];
  const ARCH_C = ['var(--am-1)', 'var(--am-2)', 'var(--am-3)', 'var(--am-4)'];
</script>

<h1 id="top">Stats by MR band</h1>
<TocLayout items={TOC}>
<p class="muted">How players differ by MR band. Each player in each reviewed set counts once, in the band of their MR at that set. A cell is the band's average ("Show medians and counts" adds each cell's median and how many player-sets it's from); the line beside each row is the same numbers from low MR to high.</p>

<ContextFilter bind:value={context} />
<div class="filters">
  <button class="preset" class:on={view === 'all'} aria-pressed={view === 'all'} onclick={() => (view = 'all')}>Everyone</button>
  <button class="preset" class:on={view === 'others'} aria-pressed={view === 'others'} onclick={() => (view = 'others')}>Without the site owner</button>
  <button class="preset" class:on={detail} aria-pressed={detail} onclick={() => (detail = !detail)}>Show medians and counts</button>
</div>

{#await data}<Loading what="the MR band numbers" />{:then r}
  {@const d = r.data}
  {@const ids = d.bands.map((b: any) => b.id)}
  {@const labels = d.bands.map((b: any) => b.label)}

  <h2 id="notes">What changes with MR</h2>
  <p class="muted small">Notes as of {NOTES_AS_OF}: {NOTES_SAMPLE}</p>
  <div class="grid">{#each NOTES as n}{@const [first, ...rest] = n.body.split(/(?<=\.)\s+(?=[A-Z])/)}
    <div class="card note"><h3>{n.title}</h3><p>{first}</p>
      {#if rest.length}<details><summary>The numbers <span class="small">({n.topic})</span></summary><p class="small">{rest.join(' ')}</p></details>{/if}</div>{/each}</div>

  {@const maxEff = Math.max(0.01, ...d.biggest_differences.map((x: any) => Math.abs(x.effect)))}
  <h2 id="biggest">Biggest differences between neighbouring bands</h2>
  <div class="wrap card" style="padding:0"><table>
    <thead><tr><th>Measure</th><th>From → to</th><th class="n">From</th><th class="n">To</th><th class="n" title="How far the band average moved, in spreads (standard deviations) of the measure">Change</th><th style="width:22%"><span class="sr">Change chart</span></th></tr></thead>
    <tbody>{#each d.biggest_differences as x}
      <tr><td>{x.label} <span class="muted small">({x.group})</span></td><td>{bandLabel(d, x.from)} → {bandLabel(d, x.to)}</td>
        <td class="n">{num(x.from_mean, dp(x.from_mean))}</td><td class="n">{num(x.to_mean, dp(x.from_mean))}</td><td class="n">{x.effect > 0 ? '+' : ''}{Number(x.effect).toFixed(1)}</td>
        <td><Bar value={50 + (50 * x.effect) / maxEff} from={50} title={`${x.effect > 0 ? 'Up' : 'Down'} ${Math.abs(x.effect)} spreads from ${bandLabel(d, x.from)} to ${bandLabel(d, x.to)}`} /></td></tr>
    {/each}</tbody></table></div>
  <p class="muted small">Change: how far the band value moved between the two bands, counted in spreads (standard deviations) of the measure across {d.pooled ? "players (each player's own pooled value in a band)" : 'all player-sets'}, so different measures compare; +1.0 is a large move (the bar: right is up, left is down, against the biggest change shown). Only neighbouring MR bands with at least {d.small} player-sets are compared; Under Master is a league group, so it isn't. {d.unknown_left_out} player-sets with no MR or league are left out. Column headers show each band's player-sets (and players, with "Show medians and counts"); dimmed: fewer than {d.small}, read as a hint.</p>

  {#snippet bandTable(id: string, title: string, rows: any[], pctRows = false)}
    <h2 {id}>{title}</h2>
    <div class="wrap card" style="padding:0"><table>
      <thead><tr><th>Measure</th>{#each d.bands as b}<th class="n" class:dim={b.player_sets < d.small} title={`${b.player_sets} player-sets, ${b.players} players`}>{b.label}<div class="muted small nh">{b.player_sets}{detail ? ` · ${b.players} players` : ''}</div></th>{/each}<th>Low → high MR</th></tr></thead>
      <tbody>{#each rows as m}
        <tr><td>{m.label}{m.high_end ? ` (high = ${m.high_end})` : ''}</td>
          {#each ids as bid}{@const c = m.bands[bid]}
            <td class="n" class:dim={!c || c.n < d.small} title={c ? (c.players != null ? `pooled ${c.value ?? c.mean} over ${c.n} player-sets; median player ${c.median} (${c.players} players)` : `mean ${c.mean}, median ${c.median}, n ${c.n}`) : 'no data'}>{c ? num(c.value ?? c.mean, pctRows ? 0 : 2) : '—'}{#if detail && c}<div class="muted small nh">med {num(c.median, pctRows ? 0 : 2)} · n {c.n}</div>{/if}</td>{/each}
          <td><Spark name={m.label} {labels} dim={ids.map((bid: string) => !m.bands[bid] || m.bands[bid].n < d.small)}
                     values={ids.map((bid: string) => m.bands[bid]?.value ?? m.bands[bid]?.mean ?? null)} fmt={(v) => num(v, pctRows ? 0 : 2)} /></td></tr>
      {/each}</tbody></table></div>
  {/snippet}

  {#each groups as g}{@render bandTable(slug(g), g, d.metrics.filter((m: any) => m.group === g))}{/each}
  <p class="muted small">{d.pooled ? "Each band's value is pooled: the band's counts summed, then per round played (counts) or as a share of its base (% rows), the metrics registry's rule; \"med\" is the median of the band's players' own values, the spread. " : 'Counts are per round played in the set; % rows are shares. '}Definitions match the tools' metrics registry.</p>
  {@render bandTable('damage-taken', 'Damage taken, by how it was taken (% of damage taken)', d.lenses, true)}
  {@render bandTable('spectra', 'Spectra (1-5)', d.spectra)}

  <h2 id="archetype-mix">Archetype mix</h2>
  <div class="card mix">
    <div class="legend small">{#each ARCH as a, i}<span><span class="key" style:background={ARCH_C[i]}></span>{a}</span>{/each}</div>
    {#each d.bands as b}
      {@const rows = d.archetypes[b.id] ?? []}
      <div class="mixrow" class:dimcard={b.player_sets < d.small}>
        <div class="small mixlabel">{b.label} <span class="muted">({b.player_sets})</span></div>
        <div class="stack" role="img" aria-label={`${b.label}: ${rows.map((x: any) => `${x.archetype} ${x.pct}%`).join(', ')}`}>
          {#each ARCH as a, i}{@const x = rows.find((y: any) => y.archetype === a)}
            {#if x && x.pct > 0}<div class="seg" style:width={`${x.pct}%`} style:background={ARCH_C[i]} title={`${b.label}: ${a} ${x.pct}% of player-sets, set win ${x.win_pct == null ? '—' : x.win_pct + '%'}`}></div>{/if}
          {/each}
        </div>
      </div>
    {/each}
    <p class="muted small">Share of each band's player-sets read as each archetype (each band's table below gives the shares and their set win rates).</p>
  </div>
  <div class="grid" style="margin-top:var(--gap)">{#each d.bands as b}
    <div class="card" class:dimcard={b.player_sets < d.small}><h3>{b.label} <span class="muted small">({b.player_sets})</span></h3>
      <table><thead><tr><th>Archetype</th><th class="n">Share</th><th class="n">Set win %</th></tr></thead>
        <tbody>{#each d.archetypes[b.id] ?? [] as a}<tr><td>{a.archetype}</td><td class="n">{a.pct}%</td><td class="n">{a.win_pct == null ? '—' : a.win_pct + '%'}</td></tr>{/each}</tbody></table>
    </div>{/each}</div>
{:catch e}<Loading error={e} />{/await}
</TocLayout>

<style>
  .note h3 { margin-top: 0; text-wrap: balance; }
  .note p { text-wrap: pretty; }
  .dim { opacity: .5; } .dimcard { opacity: .6; }
  .nh { font-weight: 400; }
  .sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }
  .mix { --am-1: var(--c1); --am-2: var(--c2); --am-3: var(--c3); --am-4: var(--c4); }
  .legend { display: flex; flex-wrap: wrap; gap: 14px; margin-bottom: 10px; }
  .key { display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 6px; vertical-align: -1px; }
  .mixrow { display: grid; grid-template-columns: 120px 1fr; gap: 10px; align-items: center; margin: 6px 0; }
  .stack { display: flex; gap: 2px; height: 16px; }
  .seg { height: 100%; border-radius: 3px; min-width: 2px; }
</style>
