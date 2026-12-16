<script lang="ts">
  // One manual section (2026-12-15): /manual/<section> shows its first page, /manual/<section>/<doc> a given one; the left
  // column lists the section's pages and the open page's headings. Metrics is the live registry (metric_defs), not a doc.
  import { goto } from '$app/navigation';
  import { api } from '$lib/api';
  import { render, currentLinker, docHref, slug } from '$lib/manual';
  import Loading from '$lib/components/Loading.svelte';
  import ManualFrame from '$lib/components/ManualFrame.svelte';
  import ManualDoc from '$lib/components/ManualDoc.svelte';
  import ManualMetrics from '$lib/components/ManualMetrics.svelte';

  let { section, doc = null }: { section: string; doc?: string | null } = $props();
  $effect(() => { if (section === 'changes') goto('/manual/history', { replaceState: true }); });

  let index = $derived(api('/manual'));
  async function load(o: any, sec: string, d: string | null) {
    if (sec === 'metrics') return { kind: 'metrics', m: (await api('/manual/metrics')).data };
    const files = o.files.filter((f: any) => f.section === sec);
    const f = d ? files.find((x: any) => x.doc === d) : files[0];
    if (!f) return { kind: 'missing' };
    const r = (await api('/manual/doc', { path: f.path })).data;
    return { kind: 'doc', f, r, out: render(r.body, currentLinker(o.files)) };
  }
  let q = $state('');
</script>

{#await index}<Loading what="the manual" />{:then ir}
  {@const o = ir.data}
  {#if !o.available}
    <h1>Manual</h1><p class="notice">This snapshot was published without the manual.</p>
  {:else}
    {@const sec = o.sections.find((s: any) => s.id === section)}
    {@const files = o.files.filter((f: any) => f.section === section)}
    {#await load(o, section, doc)}<Loading what="this page" />{:then p}
      {#if p.kind === 'metrics'}
        <ManualFrame sections={o.sections} active={section} current={o.current}>
          {#snippet aside()}
            <h2>Groups</h2>
            {#each p.m.groups as g}<a href={`#g-${slug(g.group)}`}>{g.group}</a>{/each}
          {/snippet}
          <h1>Metrics</h1>
          <p class="lead">Every number the site shows, defined once in the metrics registry and read from this snapshot, so it
            matches the pages exactly. Counts are <b>per round</b> unless a page says otherwise; rates are <b>pooled</b>:
            100 × the sum of the numerator over the sum of the denominator across the sets in view, never an average of per-set rates.</p>
          <ManualMetrics groups={p.m.groups} bind:q />
        </ManualFrame>
      {:else if p.kind === 'doc'}
        <ManualFrame sections={o.sections} active={section} current={o.current}>
          {#snippet aside()}
            {#if files.length > 1}
              <h2>{sec?.title ?? 'Pages'}</h2>
              {#each files as f}<a href={docHref(f)} class:cur={f.path === p.f.path} aria-current={f.path === p.f.path ? 'page' : undefined}>{f.title}</a>{/each}
            {/if}
            {#if p.out.headings.length}
              <div class="toc-headings">
                <h2>On this page</h2>
                {#each p.out.headings.filter((h) => h.level <= 3) as h}<a href={`#${h.id}`} class:l3={h.level === 3}>{h.text}</a>{/each}
              </div>
            {/if}
          {/snippet}
          <h1>{p.out.title ?? p.f.title}</h1>
          <p class="muted small src">From {p.f.source} · <a href="/manual/history">history</a></p>
          <ManualDoc html={p.out.html} />
        </ManualFrame>
      {:else}
        <ManualFrame sections={o.sections} active={section} current={o.current}>
          <h1>Not in the manual</h1>
          <p class="notice">There's no page "{doc ?? section}" in this version of the manual. <a href="/manual">Back to the manual</a>.</p>
        </ManualFrame>
      {/if}
    {:catch e}<Loading error={e} />{/await}
  {/if}
{:catch e}<Loading error={e} />{/await}

<style>
  .lead { font-size: var(--fs-lead); max-width: 70ch; }
  .src { margin-top: 0; }
</style>
