<script lang="ts">
  // Home (2026-12-08): what the site is in one line, a way back to the last player viewed, and the latest reviewed sets as
  // the main element. Search lives in the site header, so the page has no second search box; the counts are one line.
  import { onMount } from 'svelte';
  import { api } from '$lib/api';
  import Loading from '$lib/components/Loading.svelte';
  import { lastPlayer } from '$lib/recent';
  import MatchTable from '$lib/components/MatchTable.svelte';
  const meta = api('/meta');
  let last = $state<{ id: number; name: string } | null>(null);
  onMount(() => { last = lastPlayer(); });
  const fmt = (v: any) => (typeof v === 'number' ? v.toLocaleString('en-US') : v);
</script>

<h1>SHOTOKAN</h1>
<p class="lede">Street Fighter 6 sets reviewed frame by frame from replay captures: what decided each set, each player's habits, and what to practise next.
  Search for a player or CFN ID above, or open one of the latest sets.</p>
{#if last}<p><a class="resume" href={`/players/${last.id}`}>Back to {last.name}</a></p>{/if}

{#await meta}<Loading what="the latest sets" />{:then m}
  <h2>Latest reviewed sets <a class="small muted" href="/sets" style="font-weight:400">All sets →</a></h2>
  <MatchTable sets={m.data.recent_sets} added details={false} />
  <p class="muted small">Newest review first, then newest played. Played: when the set was played; Added: when it was reviewed.
    {Object.entries(m.data.counts).map(([k, v]) => `${fmt(v)} ${k}`).join(' · ')} in the database.</p>
{:catch e}<Loading error={e} />{/await}

<style>
  .lede { font-size: var(--fs-lead); max-width: 62ch; margin: 4px 0 14px; text-wrap: pretty; }
  .resume { display: inline-block; font-weight: 600; text-decoration: none; border: 1px solid var(--line); border-radius: 999px; padding: 7px 14px; }
</style>
