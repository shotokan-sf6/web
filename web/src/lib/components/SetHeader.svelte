<script lang="ts">
  // Set page header shared by the set's subpages: the players and score (said once), one line of details, and the subpage tabs.
  import { rank, contextLabel } from '$lib/format';
  import { page } from '$app/stores';
  import RoundStrip from './RoundStrip.svelte';
  import ResultStamp from './ResultStamp.svelte';
  type Tab = 'summary' | 'gameplans' | 'fixes' | 'buttons' | 'drive' | 'neutral' | 'offense';
  let { d, active }: { d: any; active: Tab } = $props();
  const s = $derived(d.summary);
  // the stat tabs share the game filter (?game=), so their links keep it
  const game = $derived($page.url.searchParams.get('game') ?? '');
  const TABS: [Tab, string, string][] = [['summary', 'Summary', ''], ['gameplans', 'Gameplans and habits', '/gameplans'], ['fixes', 'What to practise', '/fixes'],
    ['offense', 'Offense and defense', '/offense'], ['neutral', 'Neutral and footsies', '/neutral'], ['buttons', 'Button economy', '/buttons'], ['drive', 'Drive efficiency', '/drive']];
  const ctx = $derived([contextLabel[s.context] ?? s.context].find((x) => x && x !== '—') ?? '');
  const rounds = $derived((d.games ?? []).reduce((a: [number, number], g: any) => {
    const w = String(g.round_winners ?? '').split(/,\s*/);
    return [a[0] + w.filter((x: string) => x === s.p1_name).length, a[1] + w.filter((x: string) => x === s.p2_name).length];
  }, [0, 0] as [number, number]));
</script>

<div class="head">
  <h1 id="top"><a class="p1" href={`/players/${s.p1_id}`}>{s.p1_name}</a> <span class="ch">{s.p1_char}</span>
    <span class="score">{s.p1_games}–{s.p2_games}</span>
    <a class="p2" href={`/players/${s.p2_id}`}>{s.p2_name}</a> <span class="ch">{s.p2_char}</span></h1>
  <div class="side">
    <!-- the stamp on the story tabs (Summary, What to practise); the data tabs keep the header compact -->
    {#if s.winner_id != null && (active === 'summary' || active === 'fixes')}
      <ResultStamp score={`${s.p1_games}–${s.p2_games}`} won={s.winner_id === s.p1_id} who={s.p1_name} />
    {/if}
    <a class="h2h" href={`/h2h/${s.p1_id}/${s.p2_id}`}>Head to head</a>
  </div>
</div>
<RoundStrip games={d.games} p1={s.p1_name} p2={s.p2_name} />
<p class="meta small muted">{s.played_date}{ctx ? ` · ${ctx}` : ''} · {s.format}{s.winner_id == null ? ' · unfinished' : ''}
  {#if rounds[0] + rounds[1]} · rounds {rounds[0]}–{rounds[1]}{/if} · games {s.progression} · {rank(s.p1_mr, s.p1_league)} vs {rank(s.p2_mr, s.p2_league)}
  · {s.review} review{s.note ? ` · ${s.note}` : ''}
  · <a href={`/r/${s.set_key.split('_')[0]}`} title="A short link to this set, for sharing">short link</a></p>
<nav class="tabs scrollrow" aria-label="Set pages">
  {#each TABS as [k, label, path]}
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
</style>
