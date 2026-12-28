<script lang="ts">
  // Player page, Tendencies tab (2026-12-09, GET /players/{id}/tendencies): round openers (the first button of each round,
  // the player's and opponents' against them) and the strength mix (L / M / H / OD) of each special by situation, with the
  // character-wide mix when a character is picked. Strengths are read from the inputs (analyzer, 2026-12-09).
  import { api } from '$lib/api';
  import StackBar from '$lib/components/StackBar.svelte';

  let { pid, characters, start = '' }: { pid: number | string; characters: string[]; start?: string } = $props();

  let ranked = $state(false);
  let pick = $state(start);   // starts on the character played last ('' = all)
  let d: any = $state(null);
  let loading = $state(true);
  let error = $state('');
  const ST = ['L', 'M', 'H', 'OD'];
  const SMALL = 10;   // fewer uses / rounds than this: dimmed

  $effect(() => {
    const id = pid, ctx = ranked ? 'ranked' : undefined, ch = pick || undefined;
    loading = true; error = '';
    api(`/players/${id}/tendencies`, { context: ctx, character: ch }).then((r: any) => { d = r.data; loading = false; })
      .catch((e: any) => { error = String(e?.message ?? e); loading = false; });
  });
  const mixRow = (name: string, m: any) => ({ name: `${name} (${m.n})`, values: ST.map((s) => m[`${s}_pct`] ?? 0) });
</script>

<div class="filters sticky-filter">
  <button class="preset" class:on={!ranked} aria-pressed={!ranked} onclick={() => (ranked = false)}>All reviewed sets</button>
  <button class="preset" class:on={ranked} aria-pressed={ranked} onclick={() => (ranked = true)}>Ranked only</button>
  {#if characters.length}
    <label class="small" for="td-char" style="margin-left:8px">Character</label>
    <select id="td-char" bind:value={pick}><option value="">All characters</option>{#each characters as c}<option value={c}>{c}</option>{/each}</select>
  {/if}
</div>

{#if loading}<p class="muted small">Loading…</p>
{:else if error}<p class="bad small">{error}</p>
{:else if d}
  <div class="card">
    <h3>Round openers</h3>
    {#if d.openers?.mine?.rounds}
      {@const m = d.openers.mine}
      <p class="small">First button of the round in {m.rounds} rounds: landed {m.landed_pct}%, blocked {m.blocked_pct}%, got hit {m.got_hit_pct}%,
        net {m.net_damage > 0 ? '+' : ''}{m.net_damage} damage per round start. The most common opener is {m.most_common_share_pct}% of rounds{m.most_common_share_pct >= 40 ? ': easy to scout' : ''}.</p>
      <div class="grid pair">
        {#each [['Mine', d.openers.mine], ['Opponents against me', d.openers.opponents_vs_me]] as [label, b]}
          <div>
            <h4>{label}</h4>
            {#if b.rounds}
              <div class="wrap"><table><thead><tr><th>Opener</th><th class="n">Share</th><th class="n">Landed</th><th class="n">Blocked</th><th class="n">Got hit</th><th class="n">Net dmg</th></tr></thead>
                <tbody>{#each b.openers as o (o.move)}
                  <tr class:dim={o.n < SMALL} title={`${o.move}: ${o.n} rounds`}><td>{o.move}</td><td class="n">{o.share_pct}%</td><td class="n">{o.landed_pct}%</td>
                    <td class="n">{o.blocked_pct}%</td><td class="n">{o.got_hit_pct}%</td><td class="n" class:ok={o.net_damage > 0} class:bad={o.net_damage < 0}>{o.net_damage > 0 ? '+' : ''}{o.net_damage}</td></tr>
                {/each}</tbody></table></div>
            {:else}<p class="muted small">No round starts.</p>{/if}
          </div>
        {/each}
      </div>
      <p class="muted small">The first decision press in a round's first 4 seconds. Net damage per round start: dealt minus taken from that exchange.
        A first press can be a reaction to the opponent's first move, so read these as tendencies. Dimmed: fewer than {SMALL} rounds.</p>
    {:else}<p class="muted small">No round openers in this snapshot yet.</p>{/if}
  </div>

  <div class="card">
    <h3>Special strengths</h3>
    {#if d.special_strengths?.specials?.length}
      {#each d.special_strengths.specials as s (s.special)}
        {@const rows = Object.entries(s.by_situation).map(([k, m]: [string, any]) => mixRow(k, m))}
        <h4>{s.special} <span class="muted small">{s.overall.n} uses</span></h4>
        <StackBar parts={ST} {rows} pct={true} />
        {#if s.character_avg && Object.keys(s.character_avg).length}
          <details class="small"><summary>Everyone on {d.character}</summary>
            <StackBar parts={ST} rows={Object.entries(s.character_avg).map(([k, m]: [string, any]) => mixRow(k, m))} pct={true} /></details>
        {/if}
      {/each}
      <p class="muted small">Share of each strength by situation. Anti-air: pressed against a jump (a few are juggles). In combos: any step
        after the starter. Strength comes from the button pressed (since 2026-12-09). {d.character ? '' : 'Pick a character to compare with everyone on it.'}</p>
    {:else}<p class="muted small">No specials with a strength recorded.</p>{/if}
  </div>
{/if}

<style>
  .pair { align-items: start; }
  h4 { margin: 12px 0 4px; }
  tr.dim td { opacity: .55; }
  td.ok { color: var(--ok, inherit); }
  td.bad { color: var(--bad, inherit); }
</style>
