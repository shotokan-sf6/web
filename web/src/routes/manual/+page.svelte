<script lang="ts">
  // The manual's front page (2026-12-15): what each section holds and the latest version. The text comes from the
  // snapshot's manual tables (publish/derive/manual.py), rebuilt from the docs at every publish (docs/pages/manual.md).
  import { api } from '$lib/api';
  import { docHref, longDate } from '$lib/manual';
  import Loading from '$lib/components/Loading.svelte';
  import ManualFrame from '$lib/components/ManualFrame.svelte';

  let data = $derived(Promise.all([api('/manual'), api('/manual/metrics').catch(() => null)]));
  const BLURB: Record<string, string> = {
    overview: 'What SHOTOKAN is and how the pieces connect: capture, analyzer, review, ingest, the database, this site, reports, agents and the feedback loop.',
    pages: 'One page for each page of this site: what it shows, where its numbers come from, and the API behind it.',
    metrics: 'Every number the site shows, defined once: what it means, how it is counted (per round, or pooled as a rate) and which way is better.',
    'data-model': 'The tables behind the pages: the site snapshot, and the review database it is built from.',
    architecture: 'How replays become reviews and pages, the rules for changing the pipeline, the analysis methods, the diagrams, the agents and the feedback loop.',
    changes: 'A dated timeline: each manual version and what changed in the site, the tools and the plugin that day.'
  };
</script>

{#await data}<Loading what="the manual" />{:then [r, mx]}
  {@const o = r.data}
  {#if !o.available}
    <h1>Manual</h1>
    <p class="notice">This snapshot was published without the manual. It appears after the next publish that includes it.</p>
  {:else}
    <ManualFrame sections={o.sections} current={o.current}>
      <h1>Manual</h1>
      <p class="lead">How SHOTOKAN works: every page of this site, every metric, the data behind them and the pipeline that
        makes them. Rebuilt from the docs at every publish and kept by day, so you can read any earlier version.</p>
      <p class="muted small">This version: <a href="/manual/history/{o.current.date}">{longDate(o.current.date)}</a>
        {#if o.current.milestone}<span class="chip">{o.current.milestone}</span>{/if}
        · {o.files.length} pages · {o.versions.length} version{o.versions.length === 1 ? '' : 's'} · <a href="/manual/history">What changed</a></p>
      <div class="grid sections">
        {#each o.sections as s}
          {@const files = o.files.filter((f: any) => f.section === s.id && f.path !== 'pages/index.md')}
          <section class="card">
            <h2><a href={s.id === 'changes' ? '/manual/history' : `/manual/${s.id}`}>{s.title}</a></h2>
            <p class="small">{BLURB[s.id] ?? ''}</p>
            {#if s.id === 'metrics' && mx}
              <p class="small muted"><span class="num">{mx.data.n}</span> metrics in {mx.data.groups.length} groups.</p>
            {:else if s.id === 'changes'}
              <ul class="small">
                {#each o.versions.slice(0, 3) as v}
                  <li><a href="/manual/history/{v.date}">{longDate(v.date)}</a>{#if v.milestone} · {v.milestone}{/if}</li>
                {/each}
              </ul>
            {:else if files.length > 1}
              <ul class="small">
                {#each files.slice(0, 8) as f}<li><a href={docHref(f)}>{f.title}</a></li>{/each}
                {#if files.length > 8}<li><a href="/manual/{s.id}">All {files.length} pages</a></li>{/if}
              </ul>
            {/if}
          </section>
        {/each}
      </div>
    </ManualFrame>
  {/if}
{:catch e}<Loading error={e} />{/await}

<style>
  .lead { font-size: var(--fs-lead); max-width: 66ch; }
  .sections { margin-top: 16px; }
  .sections h2 { margin: 0 0 6px; font-size: var(--fs-title); }
  .sections h2 a { text-decoration: none; }
  .sections h2 a:hover { text-decoration: underline; }
  .sections ul { margin: 6px 0 0; padding-left: 1.1em; }
  .sections li { margin: 2px 0; }
</style>
