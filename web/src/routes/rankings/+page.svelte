<script lang="ts">
  // Buckler rankings (2026-12-09): Capcom's Master ranking for the current phase, all platforms and regions. Two views: the top 500
  // players overall (one row per player, their highest-MR character) and the top 20 of each character. The API reads a file the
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
  let filter = $state('');
  let siteOnly = $state(false);
  let pageNo = $state(1);
  const PER = 50;
  $effect(() => { filter; siteOnly; view; pageNo = 1; });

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
<p class="muted">Capcom's Master ranking from Buckler's Boot Camp for the current phase, all platforms and regions: the top 500 players by MR
  (each player once, on their highest-rated character) and the top 20 of every character. Pulled from Buckler every 12 hours.
  Players with sets on this site link to their page.</p>
{#await data}<Loading />{:then r}
  {@const d = r.data}
  {@const cur = d.characters.find((c: any) => c.id === char) ?? d.characters[0]}
  <p class="small"><strong>Updated {when(d.pulled_at)}</strong>{#if stale(d.pulled_at)} <span class="muted">· not refreshed for over a day, so these may be out of date</span>{/if}
    · {d.on_site} of the top {d.overall.length} have sets on this site</p>
  <div class="filters">
    <button class="preset" class:on={view === 'top'} aria-pressed={view === 'top'} onclick={() => (view = 'top')}>Top {d.overall.length}</button>
    <button class="preset" class:on={view === 'char'} aria-pressed={view === 'char'} onclick={() => { view = 'char'; char ||= d.characters[0]?.id ?? ''; }}>By character</button>
    {#if view === 'char'}
      <span class="field"><label class="small" for="char-pick">Character</label>
      <select id="char-pick" bind:value={char}>{#each d.characters as c}<option value={c.id}>{c.name}</option>{/each}</select></span>
    {/if}
    <input type="search" placeholder="Name, character or CFN ID" bind:value={filter} aria-label="Filter the ranking" />
    <label class="small nowrap"><input type="checkbox" bind:checked={siteOnly} /> Only players on this site</label>
  </div>
  {@const list = shown(view === 'top' ? d.overall : (cur?.rows ?? []))}
  {@const pg = view === 'top' ? paged(list) : { rows: list, page: null }}
  <div class="wrap card" style="padding:0"><table>
    <thead><tr><th class="num">{view === 'top' ? 'Rank' : 'Place'}</th><th>Player</th>{#if view === 'top'}<th>Character</th>{:else}<th class="num" title="Place among all Master players by MR">Overall rank</th>{/if}<th class="num">MR</th><th class="ph">CFN ID</th></tr></thead>
    <tbody>{#each pg.rows as x (x.cfn_id + x.character_id)}
      <tr><td class="num">{view === 'top' ? (x.rank ?? '—') : x.place}</td>
        <td>{#if x.player_id}<a href={`/players/${x.player_id}`}>{x.name}</a>{:else}{x.name}{/if}{#each x.flags ?? [] as f}<FlagBadge flag={f} compact />{/each}</td>
        {#if view === 'top'}<td>{x.character}</td>{:else}<td class="num muted">{x.rank ?? '—'}</td>{/if}
        <td class="num">{x.mr ?? '—'}</td><td class="small ph muted">{x.cfn_id}</td></tr>
    {:else}<tr><td colspan="5" class="muted">No players match the filter.</td></tr>{/each}</tbody></table></div>
  {#if pg.page}<Pager page={pg.page} onpage={(n) => (pageNo = n)} />{/if}
  <p class="muted small legend">Rank and MR are Buckler's at the time of the pull. In the by-character view, Place is the player's place on that
    character's ranking and Overall rank their place among all Master players. Badges after a name are this site's flags (★ notable player, communities, countries).</p>
{:catch e}
  {#if e?.status === 404}<div class="notice">No rankings yet. They appear here after the first pull from Buckler.</div>
  {:else}<Loading error={e} />{/if}
{/await}

<style>
  .num { text-align: right; font-variant-numeric: tabular-nums; }
  @media (max-width: 600px) { .ph { display: none; } }
</style>
