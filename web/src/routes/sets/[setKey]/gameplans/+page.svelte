<script lang="ts">
  // Set page, Gameplans and Habits tab: each player's gameplan (plan, adjustments, what worked, what would have been
  // better), then each player's habits in this set (strengths, leaks and patterns, with where they were seen and the fix).
  import { page } from '$app/stores';
  import { api } from '$lib/api';
  import Loading from '$lib/components/Loading.svelte';
  import { habitTitle, habitFix } from '$lib/wording';
  import { charLabel } from '$lib/setStats';
  import SetHeader from '$lib/components/SetHeader.svelte';
  import TocLayout from '$lib/components/TocLayout.svelte';

  let key = $derived($page.params.setKey);
  let data = $derived(api(`/sets/${key}`));
  const KIND_ORDER = ['Strength', 'Leak', 'Pattern'];
  const rank = (k: string) => { const i = KIND_ORDER.indexOf(k); return i < 0 ? 9 : i; };
  const byKind = (hs: any[]) => [...hs].sort((a, b) => rank(a.kind) - rank(b.kind) || (b.times ?? 0) - (a.times ?? 0));
  const slug = (s: string) => 'habits-' + s.toLowerCase().replace(/[^a-z0-9]+/g, '-');
  const toc = (d: any): [string, string][] => [['top', 'Return to top'], ['gameplans', 'Gameplans'], ...d.players.map((p: any): [string, string] => [slug(p.name), `${p.name}'s habits`])];
</script>

{#await data}<Loading />{:then r}
  {@const d = r.data}
  <SetHeader {d} active="gameplans" />
  <TocLayout items={toc(d)}>
  <h2 id="gameplans">Gameplans</h2>
  {#if d.docs.set_gameplan?.length}
    <div class="grid">{#each d.docs.set_gameplan as g}
      <div class="card"><h3>{g.player} ({g.character})</h3>
        <p class="small"><b>Plan:</b> {g.plan}</p>
        {#if g.adjustments}<p class="small"><b>Adjustments:</b> {g.adjustments}</p>{/if}
        {#if g.worked}<p class="small"><b>What worked:</b> {g.worked}</p>{/if}
        {#if g.better}<p class="small try">{g.better}</p>{/if}
      </div>{/each}</div>
  {:else}<p class="muted">Gameplans are written in Full reviews; this set had a Quick review. Each player's habits are below.</p>{/if}

  {#each d.players as p}
    <h2 id={slug(p.name)}>{p.name}'s habits <span class="muted small">({charLabel(d, p.player_id)}, {p.habits.length})</span></h2>
    {#if p.habits.length}
      <div class="grid">{#each byKind(p.habits) as h}
        <div class="card"><span class="chip" class:ok={h.kind === 'Strength'} class:bad={h.kind === 'Leak'}>{h.kind} · {h.area}</span>
          <p class="small" style="margin:6px 0"><b>{habitTitle(h.habit, p.name)}</b></p>
          <p class="small muted">Seen: {h.seen}{h.times ? ` (${h.times}×)` : ''}</p>
          {#if h.fix}{@const hf = habitFix(h.fix)}<p class="small try">{#if hf.forOpponent}<span class="muted">For opponents:</span> {/if}{hf.text}</p>{/if}
        </div>{/each}</div>
    {:else}<p class="muted">No habits recorded for {p.name} in this set.</p>{/if}
  {/each}
  </TocLayout>
{:catch e}<Loading error={e} />{/await}
