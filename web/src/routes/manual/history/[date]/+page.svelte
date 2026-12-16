<script lang="ts">
  // The manual as of one date (2026-12-15): the version's pages (new / changed that day, and whether each still reads the
  // same today); ?file=<path> opens a page as it was, &view=diff compares it with today's version.
  import { page } from '$app/state';
  import { api } from '$lib/api';
  import { render, versionLinker, longDate } from '$lib/manual';
  import Loading from '$lib/components/Loading.svelte';
  import ManualFrame from '$lib/components/ManualFrame.svelte';
  import ManualDoc from '$lib/components/ManualDoc.svelte';
  import ManualDiff from '$lib/components/ManualDiff.svelte';
  import ManualMetrics from '$lib/components/ManualMetrics.svelte';

  let date = $derived(page.params.date ?? '');
  let file = $derived(page.url.searchParams.get('file'));
  let view = $derived(page.url.searchParams.get('view') === 'diff' ? 'diff' : 'read');
  let data = $derived(Promise.all([api('/manual'), api(`/manual/versions/${date}`)]));
  async function open(v: any, path: string | null, how: string) {
    if (!path) return null;
    if (how === 'diff') return { how, d: (await api('/manual/diff', { path, date })).data };
    const r = (await api('/manual/doc', { path, date })).data;
    if (path === 'metrics.json') {
      const j = JSON.parse(r.body);
      return { how, r, metrics: j.groups.map((g: string) => ({ group: g, metrics: j.metrics.filter((m: any) => m.group === g) })) };
    }
    if (path.endsWith('.json')) return { how, r, raw: r.body };
    return { how, r, out: render(r.body, versionLinker(date, v.files)) };
  }
  const link = (path: string, how = 'read') => `/manual/history/${date}?file=${encodeURIComponent(path)}${how === 'diff' ? '&view=diff' : ''}`;
  const STATUS: Record<string, string> = { added: 'new', modified: 'changed', same: '' };
  let q = $state('');
</script>

{#await data}<Loading what="this version" />{:then [ir, vr]}
  {@const o = ir.data}
  {@const v = vr.data}
  {@const isCurrent = v.date === v.current_date}
  {@const allNew = (v.changed.added?.length ?? 0) >= v.n_files}
  <ManualFrame sections={o.sections} active="changes" current={o.current}>
    {#snippet aside()}
      {#each v.sections.filter((s: any) => v.files.some((f: any) => f.section === s.id)) as s}
        <h2>{s.title}</h2>
        {#each v.files.filter((f: any) => f.section === s.id) as f}
          <a href={link(f.path)} class:cur={f.path === file} aria-current={f.path === file ? 'page' : undefined}>{f.title}{#if STATUS[f.status] && !allNew}<span class="st {f.status}"> · {STATUS[f.status]}</span>{/if}</a>
        {/each}
      {/each}
    {/snippet}
    <h1>Manual as of {longDate(v.date)}</h1>
    <p class="muted small">
      {#if v.milestone}<span class="chip ms">{v.milestone}</span>{/if}
      {v.n_files} files · {v.changed.added?.length ?? 0} new, {v.changed.modified?.length ?? 0} changed{#if v.removed.length}, {v.removed.length} removed{/if} that day
      · {#if isCurrent}this is the current version{:else}current version: <a href="/manual">{longDate(v.current_date)}</a>{/if}
      · <a href="/manual/history">all versions</a></p>
    {#if v.note}<p>{v.note}</p>{/if}

    {#if !file}
      <p class="small">Pick a page on the left to read it as it was on {longDate(v.date)}.{#if !isCurrent} Pages marked
        <b>differs today</b> have changed since; open one and choose "Compare with today".{/if}</p>
      <div class="wrap"><table>
        <thead><tr><th>Page</th><th>That day</th><th>Today</th></tr></thead>
        <tbody>
          {#each v.files as f}
            <tr><td><a href={link(f.path)}>{f.title}</a></td><td>{STATUS[f.status] || 'unchanged'}</td>
              <td>{#if isCurrent}current{:else if f.differs_from_current}<a href={link(f.path, 'diff')}>differs today</a>{:else}same{/if}</td></tr>
          {/each}
          {#each v.removed as p}<tr><td>{p}</td><td>removed</td><td></td></tr>{/each}
        </tbody>
      </table></div>
    {:else}
      {@const f = v.files.find((x: any) => x.path === file)}
      <h2 class="ftitle">{f?.title ?? file}</h2>
      <div class="filters" role="group" aria-label="View">
        <a class="preset" class:on={view === 'read'} href={link(file)}>As of {v.date}</a>
        {#if !isCurrent && f?.differs_from_current !== false}<a class="preset" class:on={view === 'diff'} href={link(file, 'diff')}>Compare with today</a>{/if}
        {#if f && !isCurrent && f.differs_from_current === false}<span class="muted small">Reads the same today.</span>{/if}
      </div>
      {#await open(v, file, view)}<Loading what="the page" />{:then p}
        {#if p?.how === 'diff'}<ManualDiff d={p.d} />
        {:else if p?.metrics}<ManualMetrics groups={p.metrics} bind:q />
        {:else if p?.raw}<pre class="raw">{p.raw}</pre>
        {:else if p?.out}<ManualDoc html={p.out.html} />{/if}
      {:catch e}<Loading error={e} />{/await}
    {/if}
  </ManualFrame>
{:catch e}<Loading error={e} />{/await}

<style>
  .ms { background: var(--fg); color: var(--bg); font-weight: 600; }
  .ftitle { margin-top: 18px; }
  .st { font-size: var(--fs-caption); color: var(--muted); }
  .st.added { color: var(--ok); }
  .filters a { text-decoration: none; }
  .raw { font-family: var(--font-num); font-size: var(--fs-caption); background: var(--panel); border: 1px solid var(--line); border-radius: 6px; padding: 10px 12px; overflow-x: auto; }
</style>
