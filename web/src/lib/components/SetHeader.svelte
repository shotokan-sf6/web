<script lang="ts">
  // Set page header shared by the set's subpages: the players and score (said once), one line of details, and the subpage tabs.
  import { rank, contextLabel } from '$lib/format';
  import { page } from '$app/stores';
  import RoundStrip from './RoundStrip.svelte';
  import ResultStamp from './ResultStamp.svelte';
  import { charLabel } from '$lib/setStats';
  type Tab = 'summary' | 'gameplans' | 'fixes' | 'buttons' | 'drive' | 'neutral' | 'offense';
  let { d, active }: { d: any; active: Tab } = $props();
  const s = $derived(d.summary);
  // 'Elena (G1 Chun-Li)' when a player switched character mid-set (tools T-152); the set's character otherwise
  const c1 = $derived(charLabel(d, s.p1_id, s.p1_char)), c2 = $derived(charLabel(d, s.p2_id, s.p2_char));
  // the stat tabs share the game filter (?game=), so their links keep it
  const game = $derived($page.url.searchParams.get('game') ?? '');
  // short tab names (2026-12-09): all seven fit a phone row; the two groups are the review (story) and the stats
  const TABS: [Tab, string, string][] = [['summary', 'Summary', ''], ['gameplans', 'Gameplans', '/gameplans'], ['fixes', 'Practise', '/fixes'],
    ['offense', 'Offense', '/offense'], ['neutral', 'Neutral', '/neutral'], ['buttons', 'Buttons', '/buttons'], ['drive', 'Drive', '/drive']];
  const ctx = $derived([contextLabel[s.context] ?? s.context].find((x) => x && x !== '—') ?? '');
</script>

<div class="head">
  <h1 id="top"><a class="p1" href={`/players/${s.p1_id}`}>{s.p1_name}</a> <span class="ch">{c1}</span>
    <span class="score">{s.p1_games}–{s.p2_games}</span>
    <a class="p2" href={`/players/${s.p2_id}`}>{s.p2_name}</a> <span class="ch">{c2}</span></h1>
  <div class="side">
    <!-- the stamp on the story tabs (Summary, What to practise); the data tabs keep the header compact -->
    {#if s.winner_id != null && (active === 'summary' || active === 'fixes')}
      <ResultStamp score={`${s.p1_games}–${s.p2_games}`} won={s.winner_id === s.p1_id} who={s.p1_name} />
    {/if}
    <a class="h2h" href={`/h2h/${s.p1_id}/${s.p2_id}`}>Head to head</a>
  </div>
</div>
<RoundStrip games={d.games} p1={s.p1_name} p2={s.p2_name} />
<p class="meta small muted">{s.played_date}{ctx ? ` · ${ctx}` : ''} · {s.format}{s.winner_id == null ? ' · unfinished' : ''} · {rank(s.p1_mr, s.p1_league)} vs {rank(s.p2_mr, s.p2_league)}
  · {s.review} review · <a href={`/r/${s.set_key.split('_')[0]}`} title="A short link to this set, for sharing">short link</a></p>
{#if s.note}<p class="meta small muted">{s.note}</p>{/if}
<nav class="tabs scrollrow" aria-label="Set pages">
  {#each TABS as [k, label, path], i}
    {#if i === 3}<span class="sep" aria-hidden="true"></span>{/if}
    <a href={`/sets/${s.set_key}${path}${game && path && path !== '/gameplans' && path !== '/fixes' ? `?game=${game}` : ''}`} class:on={active === k} aria-current={active === k ? 'page' : undefined}>{label}</a>
  {/each}
</nav>

<style>
  /* names in the players' colours: player one Hadoken blue, player two Shoryuken orange */
  h1 a.p1 { color: var(--p1); text-decoration-color: color-mix(in srgb, var(--p1) 40%, transparent); }
  h1 a.p2 { color: var(--p2); text-decoration-color: color-mix(in srgb, var(--p2) 40%, transparent); }
  .head { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 6px 16px; }
  .side { display: flex; align-items: center; gap: 16px; }
  .head h1 { margin-bottom: 2px; text-wrap: balance; }
  .ch { font-family: var(--font-body); font-size: .55em; color: var(--muted); vertical-align: middle; }
  .score { font-variant-numeric: lining-nums tabular-nums; font-family: var(--font-num); font-weight: 700; padding: 0 .15em; white-space: nowrap; }
  .h2h { flex: none; font-size: var(--fs-small); font-weight: 600; text-decoration: none; border: 1px solid var(--line); border-radius: 999px; padding: 6px 14px; }
  .meta { margin: 0; max-width: none; }
  /* one row of tabs; on narrow screens it scrolls sideways instead of wrapping onto several lines */
  .tabs { display: flex; flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; gap: 4px; margin: 14px 0 16px; border-bottom: 1px solid var(--line); }
  .tabs::-webkit-scrollbar { display: none; }
  .tabs a { flex: none; white-space: nowrap; padding: 9px 14px; text-decoration: none; color: var(--muted); font-size: var(--fs-small); font-weight: 600;
            border-bottom: 2px solid transparent; margin-bottom: -1px; }
  .tabs a:hover { color: var(--accent); }
  .tabs a.on { color: var(--fg); border-bottom-color: var(--accent); }
  .tabs .sep { flex: none; width: 1px; margin: 8px 4px; background: var(--line); }
  /* phones: two rows (review tabs, then stats tabs) instead of a row that runs off the screen */
  @media (max-width: 560px) { .tabs { flex-wrap: wrap; gap: 0; overflow: visible; } .tabs a { padding: 8px 10px; } .tabs .sep { flex-basis: 100%; height: 0; margin: 0; } }
</style>
