<script lang="ts">
  // Game filter for the set's stat tabs: All games (counts shown as per-game averages) or one game. The choice lives in
  // the URL (?game=<replay ID>) so it carries across the tabs (SetHeader keeps it on their links).
  import { page } from '$app/stores';
  import { goto } from '$app/navigation';
  import { winnerFirst } from '$lib/format';
  let { d }: { d: any } = $props();
  const names = $derived(Object.fromEntries(d.players.map((p: any) => [p.player_id, p.name])));
  const value = $derived($page.url.searchParams.get('game') ?? '');
  function pick(v: string) {
    const u = new URLSearchParams($page.url.searchParams);
    v ? u.set('game', v) : u.delete('game');
    goto(`${$page.url.pathname}${u.size ? `?${u}` : ''}${$page.url.hash}`, { keepFocus: true, noScroll: true, replaceState: true });
  }
</script>

<div class="filters sticky-filter">
  <label class="small" for="game-pick">Game</label>
  <select id="game-pick" value={value} onchange={(e) => pick(e.currentTarget.value)}>
    <option value="">All games ({d.games.length}): per-game averages</option>
    {#each d.games as g}<option value={g.replay_id}>Game {g.game_no}: {names[g.winner_player_id] ?? '?'} won {winnerFirst(g.round_score)} ({g.replay_id})</option>{/each}
  </select>
  <span class="muted small">{value ? 'Numbers for this game only.' : 'Counts are averages per game; rates and per-round numbers cover the whole set.'}</span>
</div>
