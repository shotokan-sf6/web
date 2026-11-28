<script lang="ts">
  // Set page, Fixes and Drills tab: the review's fixes (what to change, the drill, why) and the training plan
  // (time blocks with their focus and drills). Both are hand-written in Full and Tournament reviews.
  import { page } from '$app/stores';
  import { api } from '$lib/api';
  import Loading from '$lib/components/Loading.svelte';
  import SetHeader from '$lib/components/SetHeader.svelte';
  import TocLayout from '$lib/components/TocLayout.svelte';

  let key = $derived($page.params.setKey);
  let data = $derived(api(`/sets/${key}`));
  const TOC: [string, string][] = [['top', 'Return to top'], ['fixes', 'Fixes and drills'], ['training', 'Training plan']];
</script>

{#await data}<Loading />{:then r}
  {@const d = r.data}
  {@const fixes = d.docs.fixes ?? []}
  {@const training = d.docs.training ?? []}
  <SetHeader {d} active="fixes" />
  <TocLayout items={TOC}>
  <h2 id="fixes">Fixes and drills</h2>
  {#if fixes.length}
    <div class="grid">{#each fixes as f, i}
      <div class="card"><div class="muted small">#{f.rank ?? i + 1}{f.player ? ` · ${f.player}` : ''}</div><h3>{f.fix}</h3>
        {#if f.drill}<p class="small try">Drill: {f.drill}</p>{/if}{#if f.why}<p class="small">{f.why}</p>{/if}</div>
    {/each}</div>
  {:else}<p class="muted">No fixes written for this set (Quick reviews don't have them).</p>{/if}

  <h2 id="training">Training plan</h2>
  {#if training.length}
    {@const total = training.reduce((s: number, t: any) => s + (Number(t.minutes) || 0), 0)}
    <div class="wrap card" style="padding:0"><table>
      <thead><tr><th>Block</th><th>Focus</th><th>Drills</th><th class="n">Minutes</th></tr></thead>
      <tbody>{#each training as t}<tr><td>{t.block}</td><td>{t.focus}</td><td>{t.drills}</td><td class="n">{t.minutes ?? '—'}</td></tr>{/each}</tbody>
    </table></div>
    {#if total}<p class="muted small">{total} minutes in all.</p>{/if}
  {:else}<p class="muted">No training plan for this set.</p>{/if}
  </TocLayout>
{:catch e}<Loading error={e} />{/await}
