<script lang="ts">
  // Player page header shared by the player's subpages: name, flags, rank line, and the subpage tabs.
  import { rank } from '$lib/format';
  import FlagBadge from '$lib/components/FlagBadge.svelte';
  import { api } from '$lib/api';
  let { p, active }: { p: any; active: 'summary' | 'winrates' | 'profile' } = $props();
  // reports that cover this player (snapshot schema 1.4+; none otherwise)
  let reports: any[] = $state([]);
  $effect(() => { const id = p.player_id; api('/reports', { player: id }).then((r) => { if (p.player_id === id) reports = r.data; }).catch(() => (reports = [])); });
  const TABS: [typeof active, string, string][] = [['summary', 'Summary', ''], ['winrates', 'Win rate stats', '/winrates'], ['profile', 'Player Behavioral Profile', '/profile']];
</script>

<div class="muted small">{p.characters.map((c: any) => c[0]).join(' / ')} · {rank(p.latest_mr, p.latest_league)} · {p.latest_band_label}{p.cfn_id ? ` · CFN ${p.cfn_id}` : ''}</div>
<h1>{p.name}{#each p.flags ?? [] as f}<FlagBadge flag={f} />{/each}</h1>
{#if p.other_names?.length}<div class="muted small">Also played as {p.other_names.join(', ')}</div>{/if}
{#if reports.length}<div class="small reports">Reports: {#each reports as r, i}{i ? ' · ' : ''}<a href={`/reports/${r.report_id}`}>{r.title}</a>{/each}</div>{/if}
<nav class="tabs" aria-label="Player pages">
  {#each TABS as [k, label, path]}
    <a href={`/players/${p.player_id}${path}`} class:on={active === k} aria-current={active === k ? 'page' : undefined}>{label}</a>
  {/each}
</nav>

<style>
  .tabs { display: flex; flex-wrap: wrap; gap: 4px; margin: 14px 0 16px; border-bottom: 1px solid var(--line); }
  .tabs a { padding: 7px 14px; text-decoration: none; color: var(--muted); font-size: .92rem; font-weight: 600;
            border-bottom: 2px solid transparent; margin-bottom: -1px; }
  .tabs a:hover { color: var(--accent); }
  .tabs a.on { color: var(--fg); border-bottom-color: var(--accent); }
  .reports { margin-top: 6px; }
</style>
