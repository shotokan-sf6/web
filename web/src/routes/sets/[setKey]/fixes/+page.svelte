<script lang="ts">
  // Set page, What to practise tab: the review's fixes (what to change, the drill, why) and the training plan
  // (time blocks with their focus and drills), hand-written in Full and Tournament reviews. Quick reviews have neither,
  // so the tab falls back to each player's generated habit fixes (leaks first), so every set ends on something to practise.
  import { page } from '$app/stores';
  import { api } from '$lib/api';
  import Loading from '$lib/components/Loading.svelte';
  import { habitTitle, habitFix } from '$lib/wording';
  import SetHeader from '$lib/components/SetHeader.svelte';
  import TocLayout from '$lib/components/TocLayout.svelte';
  import { charLabel } from '$lib/setStats';

  let key = $derived($page.params.setKey);
  let data = $derived(api(`/sets/${key}`));
  const KIND = ['Leak', 'Pattern', 'Strength'];
  const habitFixes = (d: any) => d.players.map((p: any) => ({ p, hs: p.habits.filter((h: any) => h.fix).sort((a: any, b: any) => KIND.indexOf(a.kind) - KIND.indexOf(b.kind) || (b.times ?? 0) - (a.times ?? 0)).slice(0, 4) }))
    .filter((x: any) => x.hs.length);
  const toc = (d: any): [string, string][] => [['top', 'Return to top'], ['fixes', 'What to practise'], ...((d.docs.training ?? []).length ? [['training', 'Training plan'] as [string, string]] : [])];
</script>

{#await data}<Loading />{:then r}
  {@const d = r.data}
  {@const fixes = d.docs.fixes ?? []}
  {@const training = d.docs.training ?? []}
  <SetHeader {d} active="fixes" />
  <TocLayout items={toc(d)}>
  <h2 id="fixes">What to practise</h2>
  {#if fixes.length}
    <div class="grid">{#each fixes as f, i}
      <div class="card"><div class="muted small">#{f.rank ?? i + 1}{f.player ? ` · ${f.player}` : ''}</div><h3>{f.fix}</h3>
        {#if f.drill}<p class="small try">Drill: {f.drill}</p>{/if}{#if f.why}<p class="small">{f.why}</p>{/if}</div>
    {/each}</div>
  {:else}
    {@const hf = habitFixes(d)}
    {#if hf.length}
      <p class="muted small">From the habits found in this set. A Full review adds hand-written fixes and drills.</p>
      {#each hf as x}
        <h3 style="margin-top:16px">{x.p.name} <span class="muted small">({charLabel(d, x.p.player_id)})</span></h3>
        <div class="grid">{#each x.hs as h}
          {@const hf = habitFix(h.fix)}
          <div class="card"><span class="chip" class:ok={h.kind === 'Strength'} class:bad={h.kind === 'Leak'}>{h.kind === 'Strength' ? 'Keep doing' : h.kind === 'Leak' ? 'Fix' : 'Pattern'}</span>
            <p class="small" style="margin:6px 0"><b>{habitTitle(h.habit, x.p.name)}</b></p><p class="small">{#if hf.forOpponent}<span class="muted">For opponents:</span> {/if}{hf.text}</p>
            {#if h.seen}<p class="small muted">Seen: {h.seen}{h.times ? ` (${h.times}×)` : ''}</p>{/if}</div>{/each}</div>
      {/each}
    {:else}<p class="muted">Nothing to practise was recorded for this set yet.</p>{/if}
  {/if}

  {#if training.length}
  <h2 id="training">Training plan</h2>
    {@const total = training.reduce((s: number, t: any) => s + (Number(t.minutes) || 0), 0)}
    <div class="wrap card" style="padding:0"><table>
      <thead><tr><th>Block</th><th>Focus</th><th>Drills</th><th class="n">Minutes</th></tr></thead>
      <tbody>{#each training as t}<tr><td>{t.block}</td><td>{t.focus}</td><td>{t.drills}</td><td class="n">{t.minutes ?? '—'}</td></tr>{/each}</tbody>
    </table></div>
    {#if total}<p class="muted small">{total} minutes in all.</p>{/if}
  {/if}
  </TocLayout>
{:catch e}<Loading error={e} />{/await}
