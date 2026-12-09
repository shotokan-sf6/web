<script lang="ts">
  // Reports: standalone write-ups (coaching reports for a training group), newest first. They're written locally as
  // HTML files and shipped in the snapshot (docs/pages/reports.md); the site has none unless the publish config names a folder.
  import { api } from '$lib/api';
  import Loading from '$lib/components/Loading.svelte';
  let data = $derived(api('/reports'));
</script>

<h1>Reports</h1>
<p class="muted">Write-ups on players and sets, built from the same capture data as the rest of the site.</p>
{#await data}<Loading />{:then r}
  {#if !r.data.length}<div class="notice">No reports yet. Training-group reports appear here when they are published.</div>{/if}
  {#each r.data as x (x.report_id)}
    <a class="card report" href={`/reports/${x.report_id}`}>
      <div class="muted small">{x.written_at}{#if x.players.length} · {x.players.map((p: any) => p.name).join(', ')}{/if}</div>
      <h3>{x.title}</h3>
      {#if x.summary}<p>{x.summary}</p>{/if}
    </a>
  {/each}
{:catch e}<Loading error={e} />{/await}

<style>
  /* each report is a Dojo Board sheet: the headband-red rule matches the title sheet inside the report */
  .report { display: block; margin-bottom: 12px; text-decoration: none; color: inherit; border-top: 4px solid var(--fg); }   /* ink, not headband red: red is kept for the stamp, lesson numerals and losses (Coach's Ink Rule, 2026-12-09) */
  .report:hover h3 { color: var(--accent); }
  .report h3 { margin: 4px 0; }
  .report p { margin: 4px 0 0; }
</style>
