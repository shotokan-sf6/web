<script lang="ts">
  import FlagBadge from '$lib/components/FlagBadge.svelte';
  import { page } from '$app/stores';
  import { api } from '$lib/api';
  import { rank } from '$lib/format';
  import Loading from '$lib/components/Loading.svelte';
  import Pager from '$lib/components/Pager.svelte';

  const data = api('/players');
  let filter = $state($page.url.searchParams.get('q') ?? '');   // ?q= from the header search's Enter fallback
  // sort (2026-12-08): most recent set first by default; the 1,000-name dropdown is gone (filter or search instead)
  let sortBy = $state('recent');
  const SORTS: [string, string][] = [['recent', 'Most recent set'], ['sets', 'Most sets'], ['mr', 'Highest MR'], ['name', 'Name']];
  const sorted = (list: any[]) => {
    const l = [...list];
    if (sortBy === 'recent') l.sort((a, b) => (b.last_date ?? '').localeCompare(a.last_date ?? '') || b.sets - a.sets);
    else if (sortBy === 'sets') l.sort((a, b) => b.sets - a.sets || (b.last_date ?? '').localeCompare(a.last_date ?? ''));
    else if (sortBy === 'mr') l.sort((a, b) => (b.latest_mr ?? -1) - (a.latest_mr ?? -1));
    else l.sort((a, b) => a.name.localeCompare(b.name, undefined, { sensitivity: 'base' }));
    return l;
  };
  // flag filter (2026-12-03): one flag from player_flags, grouped as notable / communities / countries
  let flagPick = $state('');
  const COUNTRY = new Set(['ca', 'do', 'fr', 'gb', 'it', 'jp', 'kr', 'mx', 'no', 'us']);
  const flagOptions = (list: any[]) => {
    const seen = new Map<string, { flag: string; label: string; n: number }>();
    for (const p of list) for (const f of p.flags ?? []) {
      if (f.flag === 'admin' || f.flag === 'display_name') continue;   // not filter categories
      const o = seen.get(f.flag) ?? { flag: f.flag, label: f.label, n: 0 }; o.n += 1; seen.set(f.flag, o);
    }
    const all = [...seen.values()].sort((a, b) => a.label.localeCompare(b.label));
    return { notable: all.filter((o) => o.flag === 'notable'), groups: all.filter((o) => o.flag !== 'notable' && !COUNTRY.has(o.flag)),
             countries: all.filter((o) => COUNTRY.has(o.flag)) };
  };
  const chars = (p: any) => (p.characters ?? []).map((c: any) => c[0]).join(' / ');
  // the table shows 25 players a page (2026-11-28); a new filter goes back to page 1
  const PER = 25;
  let pageNo = $state(1);
  $effect(() => { filter; flagPick; sortBy; pageNo = 1; });
  const paged = (list: any[]) => {
    const pages = Math.max(1, Math.ceil(list.length / PER)), page = Math.min(pageNo, pages);
    return { rows: list.slice((page - 1) * PER, page * PER), page: { page, per_page: PER, total: list.length, pages } };
  };
  const shown = (list: any[]) => {
    const f = filter.trim().toLowerCase();
    if (flagPick) list = list.filter((p) => (p.flags ?? []).some((x: any) => x.flag === flagPick));
    return f ? list.filter((p) => p.name.toLowerCase().includes(f) || chars(p).toLowerCase().includes(f) || p.cfn_id === filter.trim()) : list;
  };
</script>

<h1>Players</h1>
<p class="muted">Every player with a reviewed set.</p>

{#await data}<Loading />{:then r}
  {@const pg = paged(sorted(shown(r.data)))}
  {@const fo = flagOptions(r.data)}
  <div class="filters">
    <input type="search" placeholder="Name, character or CFN ID" bind:value={filter} aria-label="Filter players" style="min-width:220px" />
    <span class="field"><label class="small" for="flag-pick">Flag</label>
    <select id="flag-pick" bind:value={flagPick}>
      <option value="">All players</option>
      {#each fo.notable as o}<option value={o.flag}>★ {o.label} ({o.n})</option>{/each}
      {#if fo.groups.length}<optgroup label="Communities">{#each fo.groups as o}<option value={o.flag}>{o.label} ({o.n})</option>{/each}</optgroup>{/if}
      {#if fo.countries.length}<optgroup label="Countries">{#each fo.countries as o}<option value={o.flag}>{o.label} ({o.n})</option>{/each}</optgroup>{/if}
    </select></span>
    <span class="field"><label class="small" for="sort-pick">Sort</label>
    <select id="sort-pick" bind:value={sortBy}>{#each SORTS as [k, l]}<option value={k}>{l}</option>{/each}</select></span>
  </div>
  <div class="wrap card" style="padding:0"><table>
    <thead><tr><th>Player</th><th class="ph">CFN ID</th><th>Characters</th><th>Sets</th><th class="ph">Games</th><th>Rank</th><th class="ph" title="Player archetype on their main character (10+ sets), else the usual set style">Archetype</th><th class="ph">Last set</th></tr></thead>
    <tbody>{#each pg.rows as p}
      <tr><td><a href={`/players/${p.player_id}`}>{p.name}</a>{#each p.flags ?? [] as f}<FlagBadge flag={f} compact />{/each}</td><td class="small ph">{p.cfn_id ?? '—'}</td><td>{chars(p)}</td>
        <td class="nowrap">{p.sets_won}-{p.sets - p.sets_won}</td><td class="nowrap ph">{p.games_won}-{p.games_lost}</td>
        <td class="nowrap">{rank(p.latest_mr, p.latest_league)}</td><td class="ph" title={p.player_archetype ? `Player archetype on ${p.player_archetype_char} (10+ sets)` : p.archetype ? 'Usual set style (fewer than 10 sets on one character)' : ''}>{#if p.player_archetype}{p.player_archetype}{:else if p.archetype}<span class="muted">{p.archetype} <span class="small">(set style)</span></span>{:else}—{/if}</td><td class="ph">{p.last_date ?? '—'}</td></tr>
    {/each}</tbody></table></div>
  <p class="muted small legend">Open a player for their record, habits and sets. Badges after a name: ★ notable player, crown: OG (a long-time veteran), name tag: also known as, plus community logos and country flags. Hover or focus a badge for its name.
    "(set style)": the usual set style, for players with fewer than 10 sets on one character.</p>
  <Pager page={pg.page} onpage={(n) => (pageNo = n)} />
  {#if filter.trim() || flagPick}<p class="muted small">{shown(r.data).length.toLocaleString('en-US')} of {r.data.length.toLocaleString('en-US')} players match the filter.</p>{/if}
{:catch e}<Loading error={e} />{/await}


<style>
  /* phones (2026-12-09): name, characters, sets and rank fit; CFN ID, games, archetype and last set move to the player page */
  @media (max-width: 600px) { .ph { display: none; } }
</style>
