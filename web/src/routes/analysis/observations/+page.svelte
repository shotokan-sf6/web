<script lang="ts">
  // Observations, newest first, 10 a page (2026-11-28). A "revises" link to an observation on another page jumps there.
  import { api } from '$lib/api';
  import { tick } from 'svelte';
  import Loading from '$lib/components/Loading.svelte';
  import Pager from '$lib/components/Pager.svelte';
  import { md } from '$lib/md';
  let topic = $state('');
  let data = $derived(api('/analysis/observations', { topic }));
  const PER = 10;
  let pageNo = $state(1);
  $effect(() => { topic; pageNo = 1; });
  const paged = (list: any[]) => {
    const pages = Math.max(1, Math.ceil(list.length / PER)), page = Math.min(pageNo, pages);
    return { rows: list.slice((page - 1) * PER, page * PER), page: { page, per_page: PER, total: list.length, pages } };
  };
  async function goTo(list: any[], id: string, e: Event) {
    const i = list.findIndex((o) => o.obs_id === id);
    if (i < 0) return;
    e.preventDefault();
    pageNo = Math.floor(i / PER) + 1;
    await tick();
    document.getElementById(id)?.scrollIntoView();
    history.replaceState(null, '', `#${id}`);
  }
  const turn = async (n: number) => { pageNo = n; await tick(); document.getElementById('top')?.scrollIntoView(); };
</script>

<h1 id="top">Observations</h1>
<p class="muted">What makes a winning player, what makes a struggling player, and how the model's view changes over time. Revisions are kept and linked.</p>
<div class="filters"><select bind:value={topic}><option value="">All topics</option><option>Winning</option><option>Struggling</option><option>Model change</option><option>Other</option></select></div>
{#await data}<Loading />{:then r}
  {#if !r.data.length}<div class="notice">No observations published yet. They're written locally as markdown files and shipped with each snapshot (see docs/pages/observations.md).</div>{/if}
  {@const pg = paged(r.data)}
  {#if pg.page.pages > 1}<Pager page={pg.page} onpage={turn} />{/if}
  {#each pg.rows as o (o.obs_id)}
    <div class="card" style="margin-bottom:12px" id={o.obs_id}>
      <div class="muted small">{o.written_at} · {o.topic}{o.supersedes ? ' · revises ' : ''}{#if o.supersedes}<a href={`#${o.supersedes}`} onclick={(e) => goTo(r.data, o.supersedes, e)}>{o.supersedes}</a>{/if}</div>
      <h3>{o.title}</h3>
      <div class="md">{@html md(o.body)}</div>
      {#if o.evidence.length}<div class="small">{#each o.evidence as e}<span class="chip">{e}</span>{/each}</div>{/if}
    </div>
  {/each}
  {#if r.data.length}<Pager page={pg.page} onpage={turn} />{/if}
{:catch e}<Loading error={e} />{/await}

<style>
  .md :global(p) { margin: 0 0 10px; }
  .md :global(ul) { margin: 0 0 10px; padding-left: 20px; }
  .md :global(code) { font-size: 0.92em; }
</style>
