<script lang="ts">
  // Buckler rankings (2026-12-09): Capcom's Master ranking for the current phase, all platforms. Two views: the top 500 players
  // worldwide (one row per player, their highest-MR character) and the top 20 of each character; and the same for North America
  // (top 100, top 20 per character), picked with the region switch. The API reads a file the
  // Buckler pull every 12 hours replaces (api/app/routers/rankings.py); players already on this site link to their page.
  import { page } from '$app/stores';
  import { api } from '$lib/api';
  import FlagBadge from '$lib/components/FlagBadge.svelte';
  import Loading from '$lib/components/Loading.svelte';
  import Pager from '$lib/components/Pager.svelte';

  const data = api('/rankings');
  const q = $page.url.searchParams;
  let view = $state(q.get('c') ? 'char' : 'top');
  let char = $state(q.get('c') ?? '');
  let region = $state(q.get('r') === 'na' ? 'na' : 'world');
  let filter = $state('');
  let siteOnly = $state(false);
  let pageNo = $state(1);
  const PER = 50;
  $effect(() => { filter; siteOnly; view; region; pageNo = 1; });

  const shown = (list: any[]) => {
    const f = filter.trim().toLowerCase();
    return list.filter((r) => (!siteOnly || r.player_id) &&
      (!f || (r.name ?? '').toLowerCase().includes(f) || (r.character ?? '').toLowerCase().includes(f) || String(r.cfn_id) === f));
  };
  const paged = (list: any[]) => {
    const pages = Math.max(1, Math.ceil(list.length / PER)), p = Math.min(pageNo, pages);
    return { rows: list.slice((p - 1) * PER, p * PER), page: { page: p, per_page: PER, total: list.length, pages } };
  };
  const when = (iso: string | null) => {
    if (!iso) return 'unknown';
    const d = new Date(iso);
    return isNaN(+d) ? iso : d.toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' });
  };
  // the pull runs every 12 hours; data more than about 26 hours old means it has stopped (PC off, cookie expired, Buckler maintenance)
  const stale = (iso: string | null) => !!iso && Date.now() - +new Date(iso) > 26 * 3600 * 1000;
</script>

<h1>Buckler rankings</h1>
<p class="muted">Capcom's Master ranking from Buckler's Boot Camp for the current phase, all platforms. Worldwide: the top 500 players by MR
  (each player once, on their highest-rated character) and the top 20 of every character. North America: the top 100 and the top 20 of every
  character among North American players. Pulled from Buckler every 12 hours. Players with sets on this site link to their page.</p>
{#await data}<Loading />{:then r}
  {@const d = r.data}
  {@const na = region === 'na' && (d.na_overall?.length || d.na_characters?.length)}
  {@const top = na ? d.na_overall : d.overall}
  {@const chars = na ? d.na_characters : d.characters}
  {@const cur = chars.find((c: any) => c.id === char) ?? chars[0]}
  <p class="small"><strong>Updated {when(d.pulled_at)}</strong>{#if stale(d.pulled_at)} <span class="muted">· not refreshed for over a day, so these may be out of date</span>{/if}
    · {na ? d.na_on_site : d.on_site} of the top {top.length}{na ? ' in North America' : ''} have sets on this site</p>
  <div class="filters">
    {#if d.na_overall?.length || d.na_characters?.length}
      <span class="seg" role="group" aria-label="Region">
        <button class="preset" class:on={!na} aria-pressed={!na} onclick={() => (region = 'world')}>Worldwide</button>
        <button class="preset" class:on={!!na} aria-pressed={!!na} onclick={() => (region = 'na')}>North America</button>
      </span>
    {/if}
    <button class="preset" class:on={view === 'top'} aria-pressed={view === 'top'} onclick={() => (view = 'top')}>Top {top.length}</button>
    <button class="preset" class:on={view === 'char'} aria-pressed={view === 'char'} onclick={() => { view = 'char'; char ||= chars[0]?.id ?? ''; }}>By character</button>
    {#if view === 'char'}
      <span class="field"><label class="small" for="char-pick">Character</label>
      <select id="char-pick" bind:value={char}>{#each chars as c}<option value={c.id}>{c.name}</option>{/each}</select></span>
    {/if}
    <input type="search" placeholder="Name, character or CFN ID" bind:value={filter} aria-label="Filter the ranking" />
    <label class="small nowrap"><input type="checkbox" bind:checked={siteOnly} /> Only players on this site</label>
  </div>
  {@const list = shown(view === 'top' ? top : (cur?.rows ?? []))}
  {@const pg = view === 'top' ? paged(list) : { rows: list, page: null }}
  <div class="wrap card" style="padding:0"><table>
    <thead><tr><th class="num">{view === 'top' ? (na ? 'NA rank' : 'Rank') : 'Place'}</th><th>Player</th>{#if view === 'top'}<th>Character</th>{/if}{#if view === 'char' || na}<th class="num" title="Place among all Master players worldwide by MR">World rank</th>{/if}<th class="num">MR</th><th class="ph">CFN ID</th></tr></thead>
    <tbody>{#each pg.rows as x (x.cfn_id + x.character_id)}
      <tr><td class="num">{view === 'top' ? ((na ? x.na_rank : x.rank) ?? '—') : x.place}</td>
        <td>{#if x.player_id}<a href={`/players/${x.player_id}`}>{x.name}</a>{:else}{x.name}{/if}{#each x.flags ?? [] as f}<FlagBadge flag={f} compact />{/each}</td>
        {#if view === 'top'}<td>{x.character}</td>{/if}{#if view === 'char' || na}<td class="num muted">{x.rank ?? '—'}</td>{/if}
        <td class="num">{x.mr ?? '—'}</td><td class="small ph muted">{x.cfn_id}</td></tr>
    {:else}<tr><td colspan="6" class="muted">No players match the filter.</td></tr>{/each}</tbody></table></div>
  {#if pg.page}<Pager page={pg.page} onpage={(n) => (pageNo = n)} />{/if}
  <p class="muted small legend">Rank and MR are Buckler's at the time of the pull. In the by-character view, Place is the player's place on that
    character's ranking (worldwide or in North America); World rank is their place among all Master players worldwide. North America is Buckler's
    region filter (players whose home is in North America, Central America or the Caribbean). Badges after a name are this site's flags (★ notable player, communities, countries).</p>
{:catch e}
  {#if e?.status === 404}<div class="notice">No rankings yet. They appear here after the first pull from Buckler.</div>
  {:else}<Loading error={e} />{/if}
{/await}

<style>
  .num { text-align: right; font-variant-numeric: tabular-nums; }
  .seg { display: inline-flex; gap: 4px; margin-right: 8px; }
  @media (max-width: 600px) { .ph { display: none; } }
</style>
