<script lang="ts">
  import { page } from '$app/stores';
  import { goto } from '$app/navigation';
  import { api } from '$lib/api';
  import { rank, contextLabel, parseJSON } from '$lib/format';
  import SetTable from '$lib/components/SetTable.svelte';
  import MatchTable from '$lib/components/MatchTable.svelte';
  import Pager from '$lib/components/Pager.svelte';
  import Loading from '$lib/components/Loading.svelte';

  // state lives in the URL (?q=&player=&page=&result=&review=&context=) so a list can be bookmarked or shared
  let sp = $derived($page.url.searchParams);
  let params = $derived({ q: sp.get('q') ?? '', player: sp.get('player') ?? '', page: sp.get('page') ?? '1',
    result: sp.get('result') ?? '', review: sp.get('review') ?? '', context: sp.get('context') ?? '' });
  let data = $derived(api('/sets', params));
  let q = $state('');
  $effect(() => { q = params.q; });

  function update(changes: Record<string, string>, resetPage = true) {
    const u = new URLSearchParams($page.url.searchParams);
    for (const [k, v] of Object.entries(changes)) v ? u.set(k, v) : u.delete(k);
    if (resetPage && !('page' in changes)) u.delete('page');
    goto(`/sets${u.size ? `?${u}` : ''}`, { keepFocus: true, noScroll: !('page' in changes) });
  }
  // one search field (2026-12-09): a replay ID (9 letters and digits, with at least one of each) opens its set; anything else,
  // or a replay ID no reviewed set has, searches player names and CFN IDs
  let ridMsg = $state('');
  const looksLikeReplay = (t: string) => /^[A-Za-z0-9]{9}$/.test(t) && /\d/.test(t) && /[A-Za-z]/.test(t);
  async function search() {
    const t = q.trim();
    ridMsg = '';
    if (looksLikeReplay(t)) {
      try { const r: any = await api(`/replays/${encodeURIComponent(t.toUpperCase())}`); goto(`/sets/${r.data.set_key}`); return; }
      catch (e: any) { if (e?.status !== 404) { ridMsg = String(e?.message ?? e); return; } ridMsg = `No reviewed set has replay ${t.toUpperCase()}; searched players instead.`; }
    }
    update({ q: t, player: '' });
  }
  const pick = (id: number) => update({ player: String(id), q: '' });
</script>

<h1>Sets</h1>
<form class="filters" onsubmit={(e) => { e.preventDefault(); search(); }}>
  <label class="small muted" for="set-q">Search sets</label>
  <input id="set-q" type="search" placeholder="Player, CFN ID or replay ID" bind:value={q} style="min-width:260px" />
  <button class="btn" type="submit">Search</button>
  {#if params.player || params.q}<button class="btn ghost" type="button" onclick={() => { ridMsg = ''; update({ q: '', player: '' }); }}>All sets</button>{/if}
  {#if ridMsg}<span class="muted small" role="status">{ridMsg}</span>{/if}
</form>

{#await data}<Loading />{:then r}
  {#if r.candidates?.length && !r.player}
    <p class="muted">{r.candidates.length} players match “{params.q}”. Choose one:</p>
    <ul class="pick" role="listbox" aria-label="Matching players">
      {#each r.candidates as c}
        <li><button role="option" aria-selected="false" onclick={() => pick(c.player_id)}>
          <b>{c.name}</b> <span class="muted small">{parseJSON(c.characters, [])[0]?.[0] ?? ''} · {c.latest_band_label} · {c.sets} set{c.sets === 1 ? '' : 's'}{c.cfn_id ? ` · CFN ${c.cfn_id}` : ''}{c.other_names ? ` · also ${c.other_names}` : ''}</span>
        </button></li>
      {/each}
    </ul>
  {:else if params.q && !r.player && !r.data.length}
    <div class="notice">No player matches “{params.q}”.</div>
  {:else}
    {#if r.player}
      <p><a href={`/players/${r.player.player_id}`}><b>{r.player.name}</b></a>
        <span class="muted small">{r.player.characters.map((c: any) => c[0]).join(' / ')}{r.player.cfn_id ? ` · CFN ${r.player.cfn_id}` : ''}</span>
        · {r.totals.won}-{r.totals.lost} in sets · {r.totals.games_won}-{r.totals.games_lost} in games</p>
    {/if}
    <div class="filters">
      {#if r.player}<select value={params.result} onchange={(e) => update({ result: e.currentTarget.value })}><option value="">Any result</option><option value="won">Won</option><option value="lost">Lost</option></select>{/if}
      <select value={params.review} onchange={(e) => update({ review: e.currentTarget.value })}><option value="">Any review</option><option>Quick</option><option>Full</option><option>Tournament</option></select>
      <select value={params.context} onchange={(e) => update({ context: e.currentTarget.value })}><option value="">Any context</option><option value="ranked">Ranked</option><option value="casual">Casual</option><option value="local">Local</option><option value="tournament">Tournament</option></select>
    </div>
    <Pager page={r.page} onpage={(n) => update({ page: String(n) }, false)} />
    {#if r.player}
      <SetTable sets={r.data} />
    {:else}
      <MatchTable sets={r.data} />
    {/if}
    {#if r.page.pages > 1}<Pager page={r.page} onpage={(n) => update({ page: String(n) }, false)} />{/if}
  {/if}
{:catch e}<Loading error={e} />{/await}

<style>
  .pick { list-style: none; padding: 0; margin: 0 0 12px; display: grid; gap: 6px; }
  .pick button { all: unset; display: block; width: 100%; box-sizing: border-box; padding: 10px 12px; border: 1px solid var(--line); border-radius: 8px; background: var(--panel); cursor: pointer; }
  .pick button:hover, .pick button:focus-visible { border-color: var(--accent); }
  .btn { font: inherit; padding: 6px 12px; border-radius: 8px; border: 1px solid var(--accent); background: var(--accent); color: var(--on-accent); cursor: pointer; }
  .btn.ghost { background: transparent; color: var(--fg); border-color: var(--line); }
</style>
