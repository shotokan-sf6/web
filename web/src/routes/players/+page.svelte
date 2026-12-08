<script lang="ts">
  import FlagBadge from '$lib/components/FlagBadge.svelte';
  import { goto } from '$app/navigation';
  import { api } from '$lib/api';
  import { rank } from '$lib/format';
  import Loading from '$lib/components/Loading.svelte';
  import Pager from '$lib/components/Pager.svelte';

  const data = api('/players');
  let filter = $state('');
  let pick = $state('');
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
  $effect(() => { filter; flagPick; pageNo = 1; });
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
<p class="muted">Every player with a reviewed set. Pick one to open their overview: record, archetype, spectra, habits and sets.</p>

{#await data}<Loading />{:then r}
  {@const pg = paged(shown(r.data))}
  {@const fo = flagOptions(r.data)}
  <div class="filters">
    <span class="field"><label class="small" for="player-pick">Player</label>
    <select id="player-pick" bind:value={pick} onchange={() => pick && goto(`/players/${pick}`)}>
      <option value="">Choose a player…</option>
      {#each r.data as p}<option value={String(p.player_id)}>{p.name} ({chars(p)}, {p.sets} set{p.sets === 1 ? '' : 's'})</option>{/each}
    </select></span>
    <input type="search" placeholder="Filter by name, character or CFN ID" bind:value={filter} aria-label="Filter players" style="min-width:240px" />
    <span class="field"><label class="small" for="flag-pick">Flag</label>
    <select id="flag-pick" bind:value={flagPick}>
      <option value="">All players</option>
      {#each fo.notable as o}<option value={o.flag}>★ {o.label} ({o.n})</option>{/each}
      {#if fo.groups.length}<optgroup label="Communities">{#each fo.groups as o}<option value={o.flag}>{o.label} ({o.n})</option>{/each}</optgroup>{/if}
      {#if fo.countries.length}<optgroup label="Countries">{#each fo.countries as o}<option value={o.flag}>{o.label} ({o.n})</option>{/each}</optgroup>{/if}
    </select></span>
  </div>
  <div class="wrap card" style="padding:0"><table>
    <thead><tr><th>Player</th><th>CFN ID</th><th>Characters</th><th>Sets</th><th>Games</th><th>Rank</th><th title="Player archetype on their main character (10+ sets); greyed: usual set style">Archetype</th><th>Last set</th></tr></thead>
    <tbody>{#each pg.rows as p}
      <tr><td><a href={`/players/${p.player_id}`}>{p.name}</a>{#each p.flags ?? [] as f}<FlagBadge flag={f} compact />{/each}</td><td class="small">{p.cfn_id ?? '—'}</td><td>{chars(p)}</td>
        <td class="nowrap">{p.sets_won}-{p.sets - p.sets_won}</td><td class="nowrap">{p.games_won}-{p.games_lost}</td>
        <td class="nowrap">{rank(p.latest_mr, p.latest_league)}</td><td title={p.player_archetype ? `Player archetype on ${p.player_archetype_char} (10+ sets)` : p.archetype ? 'Usual set style (fewer than 10 sets on one character)' : ''}>{#if p.player_archetype}{p.player_archetype}{:else if p.archetype}<span class="muted">{p.archetype}</span>{:else}—{/if}</td><td>{p.last_date ?? '—'}</td></tr>
    {/each}</tbody></table></div>
  <Pager page={pg.page} onpage={(n) => (pageNo = n)} />
  <p class="muted small">{shown(r.data).length} of {r.data.length} players{filter.trim() || flagPick ? ' match the filter' : ''}.</p>
{:catch e}<Loading error={e} />{/await}

