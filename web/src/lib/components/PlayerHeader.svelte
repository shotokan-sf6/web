<script lang="ts">
  // Player page header shared by the player's subpages: name, flags, rank line, and the subpage tabs.
  import { rank } from '$lib/format';
  import FlagBadge from '$lib/components/FlagBadge.svelte';
  import { api } from '$lib/api';
  import { rememberPlayer } from '$lib/recent';
  let { p, active }: { p: any; active: 'summary' | 'winrates' | 'tendencies' | 'profile' } = $props();
  // reports that cover this player (snapshot schema 1.4+; none otherwise)
  let reports: any[] = $state([]);
  $effect(() => { const id = p.player_id; api('/reports', { player: id }).then((r) => { if (p.player_id === id) reports = r.data; }).catch(() => (reports = [])); });
  // Home offers a way back to the last player opened
  $effect(() => { rememberPlayer(p.player_id, p.name); });
  const TABS: [typeof active, string, string][] = [['summary', 'Summary', ''], ['winrates', 'Win rate stats', '/winrates'], ['tendencies', 'Tendencies', '/tendencies'], ['profile', 'Behaviour profile', '/profile']];
</script>

<div class="muted small">{#if (p.by_character ?? []).some((c: any) => c.latest_mr != null)}{p.by_character.filter((c: any) => c.latest_mr != null || c.latest_league).map((c: any) => `${c.character} ${rank(c.latest_mr, c.latest_league)}`).join(' · ')}{:else}{p.characters.map((c: any) => c[0]).join(' / ')} · {rank(p.latest_mr, p.latest_league)} · {p.latest_band_label}{/if}{p.cfn_id ? ` · CFN ${p.cfn_id}` : ''}</div>
<h1>{p.name}{#each p.flags ?? [] as f}<FlagBadge flag={f} />{/each}</h1>
{#if p.other_names?.length}<div class="muted small">Also played as {p.other_names.join(', ')}</div>{/if}
<!-- the newest two reports, the rest folded (2026-12-09: eleven titles in one paragraph pushed the record below the fold) -->
{#if reports.length}<div class="small reports"><span class="muted">Reports:</span>
  {#each reports.slice(0, 2) as r, i}{i ? ' · ' : ''}<a href={`/reports/${r.report_id}`}>{r.title}</a>{/each}
  {#if reports.length > 2}<details class="more"><summary>{reports.length - 2} more report{reports.length === 3 ? '' : 's'}</summary>
    <ul>{#each reports.slice(2) as r}<li><a href={`/reports/${r.report_id}`}>{r.title}</a></li>{/each}</ul></details>{/if}</div>{/if}
<nav class="tabs" aria-label="Player pages">
  {#each TABS as [k, label, path]}
    <a href={`/players/${p.player_id}${path}`} class:on={active === k} aria-current={active === k ? 'page' : undefined}>{label}</a>
  {/each}
</nav>

<style>
  .tabs { display: flex; flex-wrap: wrap; gap: 4px; margin: 14px 0 16px; border-bottom: 1px solid var(--line); }
  .tabs a { padding: 7px 14px; text-decoration: none; color: var(--muted); font-size: var(--fs-small); font-weight: 600;
            border-bottom: 2px solid transparent; margin-bottom: -1px; }
  .tabs a:hover { color: var(--accent); }
  .tabs a.on { color: var(--fg); border-bottom-color: var(--accent); }
  .reports { margin-top: 6px; }
  .more { display: inline; margin-left: 6px; }
  .more summary { display: inline; cursor: pointer; color: var(--muted); text-decoration: underline; text-underline-offset: 2px; }
  .more[open] summary { margin-bottom: 4px; }
  .more ul { margin: 4px 0 0; padding-left: 1.2em; }
</style>
