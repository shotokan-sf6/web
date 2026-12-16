<script lang="ts">
  // What changed (2026-12-15): a dated timeline. Each day shows the manual version stored that day (which pages changed,
  // a milestone if one was tagged) and the CHANGELOG entries of the site, the tools and the plugin.
  import { api } from '$lib/api';
  import { md } from '$lib/md';
  import { longDate, REPOS } from '$lib/manual';
  import Loading from '$lib/components/Loading.svelte';
  import ManualFrame from '$lib/components/ManualFrame.svelte';

  let data = $derived(Promise.all([api('/manual'), api('/manual/history')]));
  let only = $state('all');   // all | versions | web | tools | claude-brain
  let shown = $state(20);
  const FILTERS: [string, string][] = [['all', 'Everything'], ['versions', 'Manual versions'], ['web', 'Site'], ['tools', 'Tools'], ['claude-brain', 'Plugin']];
  function days(all: any[]) {
    return all
      .map((d) => ({ ...d, version: only === 'all' || only === 'versions' ? d.version : null,
        entries: only === 'all' ? d.entries : only === 'versions' ? [] : d.entries.filter((e: any) => e.repo === only) }))
      .filter((d) => d.version || d.entries.length);
  }
  const HOW: Record<string, string> = { added: 'new', modified: 'changed', removed: 'removed' };
</script>

{#await data}<Loading what="the manual's history" />{:then [ir, hr]}
  {@const o = ir.data}
  {@const h = hr.data}
  {#if !o.available}
    <h1>What changed</h1><p class="notice">This snapshot was published without the manual.</p>
  {:else}
    {@const list = days(h.days)}
    <ManualFrame sections={o.sections} active="changes" current={o.current}>
      <h1>What changed</h1>
      <p class="lead">The manual is stored again whenever its text changes, at most once a day. Each day below lists the pages
        that changed in that version and the changelog entries of the site, the tools and the plugin from the same day.
        Open a version to read the manual as it was, or compare a page with today's.</p>
      <div class="filters" role="group" aria-label="Show">
        {#each FILTERS as [k, l]}
          <button type="button" class="preset" class:on={only === k} aria-pressed={only === k} onclick={() => { only = k; shown = 20; }}>{l}</button>
        {/each}
      </div>
      <ol class="days">
        {#each list.slice(0, shown) as d (d.date)}
          <li class="day">
            <h2 id={`d-${d.date}`}><time datetime={d.date}>{longDate(d.date)}</time></h2>
            {#if d.version}
              {@const v = d.version}
              <div class="card version">
                <p class="vhead"><a href="/manual/history/{v.date}"><b>Manual version {v.date}</b></a>
                  {#if v.milestone}<span class="chip ms">{v.milestone}</span>{/if}
                  {#if v.date === h.current}<span class="chip">current</span>{/if}
                  <span class="muted small">{v.n_files} files</span></p>
                {#if v.note}<p class="small">{v.note}</p>{/if}
                {#if v.pages.length}
                  <ul class="pages small">
                    {#each v.pages.filter((x: any) => x.path !== 'index.json') as pg}
                      <li><span class="how {pg.how}">{HOW[pg.how]}</span>
                        {#if pg.how === 'removed'}{pg.title}{:else}<a href="/manual/history/{v.date}?file={encodeURIComponent(pg.path)}">{pg.title}</a>{/if}</li>
                    {/each}
                  </ul>
                {/if}
              </div>
            {/if}
            {#each d.entries as e}
              <details class="entry">
                <summary><span class="chip repo">{REPOS[e.repo] ?? e.repo}{e.version ? ` ${e.version}` : ''}</span>
                  <span class="etitle">{e.title || 'Changes'}</span></summary>
                <div class="body small">{@html md(e.body)}</div>
              </details>
            {/each}
          </li>
        {/each}
      </ol>
      {#if list.length > shown}
        <button type="button" class="toggle" onclick={() => (shown += 30)}>Show older days ({list.length - shown} more)</button>
      {/if}
    </ManualFrame>
  {/if}
{:catch e}<Loading error={e} />{/await}

<style>
  .lead { font-size: var(--fs-lead); max-width: 70ch; }
  .days { list-style: none; padding: 0; margin: 0; }
  .day { margin: 0 0 18px; padding-left: 16px; border-left: 2px solid var(--line); }
  .day h2 { font-size: var(--fs-title); margin: 0 0 8px; position: relative; scroll-margin-top: calc(var(--nav-h, 56px) + 16px); }
  .day h2::before { content: ''; position: absolute; left: -22px; top: .45em; width: 10px; height: 10px; border-radius: 50%; background: var(--panel); border: 2px solid var(--muted); }
  .day h2 time { font-family: var(--font-display); font-size: inherit; letter-spacing: .01em; }
  .version { padding: 10px 14px; margin-bottom: 8px; }
  .vhead { margin: 0; display: flex; flex-wrap: wrap; gap: 6px 10px; align-items: baseline; }
  .vhead .chip { margin: 0; }
  .ms { background: var(--fg); color: var(--bg); font-weight: 600; }
  .pages { list-style: none; padding: 0; margin: 8px 0 0; columns: 2 18rem; column-gap: 24px; }
  .pages li { margin: 2px 0; break-inside: avoid; }
  .how { display: inline-block; min-width: 4.6em; font-size: var(--fs-caption); color: var(--muted); }
  .how.added { color: var(--ok); font-weight: 600; }
  .entry { border-bottom: 1px solid var(--line); padding: 5px 0; }
  .entry summary { color: var(--fg); display: flex; gap: 8px; align-items: baseline; list-style-position: outside; }
  .entry summary::-webkit-details-marker { color: var(--muted); }
  .repo { flex: none; margin: 0; }
  .etitle { min-width: 0; }
  .body { padding: 4px 0 6px 2px; }
  .body :global(li) { margin: 3px 0; max-width: 80ch; }
  .body :global(code) { font-family: var(--font-num); font-size: .86em; background: var(--chip); border-radius: 4px; padding: 0 4px; overflow-wrap: anywhere; }
</style>
