<script lang="ts">
  // Set page header shared by the set's subpages: date / context line, the players and score, and the subpage tabs.
  import { rank, contextLabel } from '$lib/format';
  import { page } from '$app/stores';
  type Tab = 'summary' | 'gameplans' | 'fixes' | 'buttons' | 'drive' | 'neutral' | 'offense';
  let { d, active }: { d: any; active: Tab } = $props();
  const s = $derived(d.summary);
  const names = $derived(Object.fromEntries(d.players.map((p: any) => [p.player_id, p.name])));
  // the stat tabs share the game filter (?game=), so their links keep it
  const game = $derived($page.url.searchParams.get('game') ?? '');
  const TABS: [Tab, string, string][] = [['summary', 'Summary', ''], ['gameplans', 'Gameplans and Habits', '/gameplans'], ['fixes', 'Fixes and Drills', '/fixes'], ['buttons', 'Button Economy', '/buttons'],
    ['drive', 'Drive efficiency', '/drive'], ['neutral', 'Neutral / Footsies', '/neutral'], ['offense', 'Offense / Defense', '/offense']];
</script>

<div class="muted small">{s.played_date} · {contextLabel[s.context] ?? s.context} · {s.format} · {s.review} review{s.note ? ` · ${s.note}` : ''}</div>
<h1 id="top"><a href={`/players/${s.p1_id}`}>{s.p1_name}</a> ({s.p1_char}) {s.p1_games} – {s.p2_games} <a href={`/players/${s.p2_id}`}>{s.p2_name}</a> ({s.p2_char})</h1>
<p class="small">Winner: <b>{names[s.winner_id] ?? 'none (unfinished)'}</b> · score after each game {s.progression} · {rank(s.p1_mr, s.p1_league)} vs {rank(s.p2_mr, s.p2_league)}
  · <a href={`/h2h/${s.p1_id}/${s.p2_id}`}>head to head</a></p>
<nav class="tabs" aria-label="Set pages">
  {#each TABS as [k, label, path]}
    <a href={`/sets/${s.set_key}${path}${game && path && path !== '/gameplans' && path !== '/fixes' ? `?game=${game}` : ''}`} class:on={active === k} aria-current={active === k ? 'page' : undefined}>{label}</a>
  {/each}
</nav>

<style>
  .tabs { display: flex; flex-wrap: wrap; gap: 4px; margin: 14px 0 16px; border-bottom: 1px solid var(--line); }
  .tabs a { padding: 7px 14px; text-decoration: none; color: var(--muted); font-size: .92rem; font-weight: 600;
            border-bottom: 2px solid transparent; margin-bottom: -1px; }
  .tabs a:hover { color: var(--accent); }
  .tabs a.on { color: var(--fg); border-bottom-color: var(--accent); }
</style>
