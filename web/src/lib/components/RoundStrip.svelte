<script lang="ts">
  // The round strip (DESIGN.md signature instrument): one cell per round in played order, grouped by game, coloured by
  // who won the round (player one Hadoken blue, player two Shoryuken orange). Reads like SF6's frame meter.
  let { games, p1, p2 }: { games: any[]; p1: string; p2: string } = $props();
  const rows = $derived((games ?? []).map((g: any) => ({
    no: g.game_no,
    rounds: String(g.round_winners ?? '').split(/,\s*/).filter(Boolean).map((w: string) => (w === p1 ? 1 : w === p2 ? 2 : 0))
  })));
  const total = $derived(rows.reduce((a, r) => a + r.rounds.length, 0));
  const label = $derived(rows.map((r) => `Game ${r.no}: ${r.rounds.map((x) => (x === 1 ? p1 : x === 2 ? p2 : 'unknown')).join(', ')}`).join('. '));
</script>

{#if total}
  <div class="strip" role="img" aria-label={`Rounds won, in order. ${label}`}>
    {#each rows as r}
      <div class="game">
        <div class="cells">{#each r.rounds as x}<i class:a={x === 1} class:b={x === 2}></i>{/each}</div>
        <span class="g num">G{r.no}</span>
      </div>
    {/each}
  </div>
{/if}

<style>
  .strip { display: flex; gap: 8px; flex-wrap: wrap; margin: 10px 0 4px; }
  .game { display: flex; flex-direction: column; gap: 3px; }
  .cells { display: flex; gap: 2px; }
  i { display: block; width: 22px; height: 14px; border-radius: 2px; background: var(--chip); }
  i.a { background: var(--s1); }
  i.b { background: var(--s2); }
  .g { font-size: var(--fs-caption); color: var(--muted); }
  @media (max-width: 700px) { i { width: 16px; } .strip { gap: 6px; } }
</style>
