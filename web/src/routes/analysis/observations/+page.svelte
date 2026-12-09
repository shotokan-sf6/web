<script lang="ts">
  // Observations, newest first, 10 a page (2026-11-28). A "revises" link to an observation on another page jumps there.
  // Replay Desk log layout (2026-12-08): a meta column (note number, date, topic), the headline and its first paragraph, the
  // rest of the note folded; evidence split into links (players, sets, pages, other notes) and a folded list of sources
  // (scripts and tables).
  import { api } from '$lib/api';
  import { tick } from 'svelte';
  import { goto } from '$app/navigation';
  import Loading from '$lib/components/Loading.svelte';
  import Pager from '$lib/components/Pager.svelte';
  import { md } from '$lib/md';
  let topic = $state('');
  let all = $state(false);
  let data = $derived(api('/analysis/observations', { topic }));
  let topics = $state<string[]>([]);
  api('/analysis/observations').then((r: any) => { topics = [...new Set<string>(r.data.map((o: any) => o.topic))].sort(); });
  const PER = 10;
  let pageNo = $state(1);
  $effect(() => { topic; pageNo = 1; });
  const paged = (list: any[]) => {
    const pages = Math.max(1, Math.ceil(list.length / PER)), page = Math.min(pageNo, pages);
    return { rows: list.slice((page - 1) * PER, page * PER), page: { page, per_page: PER, total: list.length, pages } };
  };
  let open = $state<Record<string, boolean>>({});
  async function goTo(list: any[], id: string, e: Event) {
    const i = list.findIndex((o) => o.obs_id === id);
    if (i < 0) return;
    e.preventDefault();
    pageNo = Math.floor(i / PER) + 1;
    open[id] = true;
    await tick();
    document.getElementById(id)?.scrollIntoView();
    history.replaceState(null, '', `#${id}`);
  }
  const turn = async (n: number) => { pageNo = n; await tick(); document.getElementById('top')?.scrollIntoView(); };

  // the first block is the lead; the rest folds
  const split = (body: string) => {
    const parts = (body ?? '').replace(/\r\n/g, '\n').split(/\n\s*\n/);
    return { lead: parts[0] ?? '', rest: parts.slice(1).join('\n\n') };
  };
  const restCount = (rest: string) => rest ? rest.split(/\n\s*\n/).length : 0;
  type Ev = { kind: string; label: string; href?: string; ref?: string };
  const evidence = (list: string[]) => {
    const links: Ev[] = [], sources: string[] = [];
    for (const e of list ?? []) {
      if (/^obs-\d+/.test(e)) links.push({ kind: 'Note', label: e, ref: e });
      else if (e.startsWith('player:')) links.push({ kind: 'Player', label: e.slice(7) });
      else if (e.startsWith('set:')) links.push({ kind: 'Set', label: 'Set ' + e.slice(4).split('_')[0], href: `/sets/${e.slice(4)}` });
      else if (e.startsWith('page:')) links.push({ kind: 'Page', label: e.slice(5), href: e.slice(5) });
      else if (e.startsWith('mr-bands:')) links.push({ kind: 'Page', label: 'MR bands: ' + e.slice(9), href: '/analysis/mr-bands' });
      else if (e.startsWith('traits:')) links.push({ kind: 'Page', label: 'Traits: ' + e.slice(7), href: '/analysis/traits' });
      else sources.push(e.replace(/^(tool|db):/, (m) => (m === 'db:' ? 'table ' : '')));
    }
    return { links, sources };
  };
  async function openPlayer(name: string, e: Event) {
    e.preventDefault();
    const r = await api('/search', { q: name, limit: 1 });
    const p = r.data?.[0];
    if (p?.player_id) goto(`/players/${p.player_id}`);
  }
  const tone = (t: string) => (t === 'Winning' ? 'win' : t === 'Struggling' ? 'lose' : t === 'Model change' ? 'model' : '');
  // local file paths in a note's text ("Write-up: `work/.../findings.md`.") mean nothing to readers; the files stay as they are (2026-12-09)
  const noPaths = (t: string) => (t ?? '').replace(/\s*Write-up:\s*`[^`]+`\.?/g, '');
  // a long title becomes a headline and a dek (2026-12-09): split at the first ": " or "; " when the headline part is 25-80 chars
  const splitTitle = (t: string): [string, string] => {
    if (t.length <= 80) return [t, ''];
    const m = t.match(/^(.{25,80}?)[:;] (.+)$/);
    return m ? [m[1], m[2].charAt(0).toUpperCase() + m[2].slice(1)] : [t, ''];
  };
</script>

<h1 id="top">Observations</h1>
<p class="muted">What makes a winning player, what makes a struggling player, and how the model's view changes over time. Revisions are kept and linked.</p>
<div class="filters">
  <select bind:value={topic} aria-label="Topic"><option value="">All topics</option>{#each topics as t}<option>{t}</option>{/each}</select>
  <button type="button" class="preset" class:on={all} aria-pressed={all} onclick={() => (all = !all)}>Show full notes</button>
</div>
{#await data}<Loading />{:then r}
  {#if !r.data.length}<div class="notice">No observations yet. They appear here as findings from the reviews are written up.</div>{/if}
  {@const pg = paged(r.data)}
  {#if pg.page.pages > 1}<Pager page={pg.page} onpage={turn} />{/if}
  <div class="log">
  {#each pg.rows as o (o.obs_id)}
    {@const b = split(o.body)}
    {@const ev = evidence(o.evidence)}
    {@const n = restCount(b.rest)}
    <article class="obs" id={o.obs_id}>
      <div class="side">
        <span class="id num">{o.obs_id.replace('obs-', '#')}</span>
        <time class="small muted">{o.written_at}</time>
        <span class={`topic ${tone(o.topic)}`}>{o.topic}</span>
        {#if o.supersedes}<span class="small muted">Revises <a href={`#${o.supersedes}`} onclick={(e) => goTo(r.data, o.supersedes, e)}>{o.supersedes.replace('obs-', '#')}</a></span>{/if}
      </div>
      <div class="main">
        <h2 class:long={splitTitle(o.title)[0].length > 70}>{splitTitle(o.title)[0]}</h2>{#if splitTitle(o.title)[1]}<p class="dek">{splitTitle(o.title)[1]}</p>{/if}
        <div class="md lead">{@html md(noPaths(b.lead))}</div>
        {#if n}
          <details open={all || open[o.obs_id]}>
            <summary>{all || open[o.obs_id] ? 'The full note' : `Read the full note (${n} more ${n === 1 ? 'part' : 'parts'})`}</summary>
            <div class="md">{@html md(noPaths(b.rest))}</div>
          </details>
        {/if}
        {#if ev.links.length || ev.sources.length}
          <div class="ev small">
            {#each ev.links as l}
              {#if l.ref}<a class="chip" href={`#${l.ref}`} onclick={(e) => goTo(r.data, l.ref!, e)}>{l.label.replace('obs-', 'Note #')}</a>
              {:else if l.kind === 'Player'}<a class="chip" href="/players" onclick={(e) => openPlayer(l.label, e)}>{l.label}</a>
              {:else}<a class="chip" href={l.href}>{l.label}</a>{/if}
            {/each}
            {#if ev.sources.length}
              <details class="src"><summary>Scripts and tables behind this note ({ev.sources.length})</summary><ul>{#each ev.sources as s}<li><code>{s}</code></li>{/each}</ul></details>
            {/if}
          </div>
        {/if}
      </div>
    </article>
  {/each}
  </div>
  {#if r.data.length}<Pager page={pg.page} onpage={turn} />{/if}
{:catch e}<Loading error={e} />{/await}

<style>
  .filters { display: flex; flex-wrap: wrap; align-items: center; gap: 10px 18px; }
  .filters label { display: inline-flex; align-items: center; gap: 6px; }
  .log { border-top: 1px solid var(--line); margin-top: 8px; }
  .obs { display: grid; grid-template-columns: 9rem minmax(0, 1fr); gap: 6px 28px; padding: 22px 0; border-bottom: 1px solid var(--line); scroll-margin-top: 80px; }
  .obs:target { background: var(--chip); }
  .side { display: flex; flex-direction: column; align-items: flex-start; gap: 4px; padding-top: 3px; }
  .id { font-size: var(--fs-figure); font-weight: 700; line-height: 1; color: var(--fg); }
  .topic { font-family: var(--font-display); font-weight: 500; font-size: var(--fs-small); padding: 1px 8px; border-radius: 3px; background: var(--chip); color: var(--fg); border: 1px solid var(--chip-strong); }   /* a full tinted border, not a side bar (2026-12-09) */
  .topic.win { border-color: var(--ok); }
  .topic.lose { border-color: var(--bad); }
  .topic.model { border-color: var(--time); }
  .main { min-width: 0; max-width: 74ch; }
  h2 { font-size: var(--fs-headline); line-height: 1.2; margin: 0 0 8px; }
  .dek { margin: -2px 0 10px; color: var(--muted); font-size: var(--fs-lead); max-width: 60ch; }
  /* long headlines are sentences: the body face, not the condensed display face (DESIGN.md Plain Prose Rule, 2026-12-09) */
  h2.long { font-family: var(--font-body); font-size: var(--fs-lead); font-weight: 600; letter-spacing: 0; text-transform: none; line-height: 1.35; }
  .lead { font-size: var(--fs-lead); }
  details > summary { cursor: pointer; color: var(--fg); text-decoration: underline; text-underline-offset: 2px; font-weight: 600; font-size: var(--fs-small); margin: 2px 0 8px; width: fit-content; }
  details[open] > summary { color: var(--muted); }
  .md :global(p) { margin: 0 0 10px; }
  .md :global(ul) { margin: 0 0 10px; padding-left: 20px; }
  .md :global(code) { font-size: 0.92em; }
  .ev { display: flex; flex-wrap: wrap; align-items: baseline; gap: 6px; margin-top: 10px; }
  .ev .chip { text-decoration: none; }
  .ev .chip:hover { text-decoration: underline; }
  .src summary { color: var(--muted); font-weight: 500; margin: 0; }
  .src ul { margin: 6px 0 0; padding-left: 18px; }
  .src code { font-size: var(--fs-caption); overflow-wrap: anywhere; }
  @media (max-width: 700px) {
    .obs { grid-template-columns: minmax(0, 1fr); padding: 18px 0; }
    .side { flex-direction: row; flex-wrap: wrap; align-items: baseline; gap: 4px 10px; }
    .id { font-size: 1.25rem; }
  }
</style>
