<script lang="ts">
  // fonts bundled with the site (no Google requests): Barlow for prose, Barlow Condensed for headings, JetBrains Mono for measured figures
  import '@fontsource/barlow/400.css';
  import '@fontsource/barlow/600.css';
  import '@fontsource/barlow-condensed/500.css';
  import '@fontsource/barlow-condensed/700.css';
  import '@fontsource/jetbrains-mono/400.css';
  import '@fontsource/jetbrains-mono/700.css';
  import '../app.css';
  import Nav from '$lib/components/Nav.svelte';
  import { onMount } from 'svelte';
  import { page, navigating } from '$app/stores';
  import { api } from '$lib/api';
  let { children } = $props();
  let snap: any = $state(null);
  onMount(async () => { try { snap = (await api('/meta')).snapshot; } catch { /* shown by pages */ } });
  // ISO date and 24-hour time in the reader's timezone, like every other date on the site (2026-12-09)
  const isoLocal = (t: string) => { const d = new Date(t); const p = (n: number) => String(n).padStart(2, '0');
    return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`; };
  // a title per page (2026-12-09), so tabs and history entries say where they are; set pages add the tab name
  const TITLES: Record<string, string> = {
    '/': 'Home', '/about': 'About', '/glossary': 'Glossary', '/matchups': 'Matchups', '/players': 'Players', '/sets': 'Sets',
    '/reports': 'Reports', '/reports/[id]': 'Report', '/characters': 'Characters', '/characters/[slug]': 'Character frame data',
    '/characters/[slug]/combos': 'Character combo routes', '/characters/[slug]/moves': 'Character frame data',
    '/h2h/[a]/[b]': 'Head to head', '/analysis/archetypes': 'Archetypes', '/analysis/archetype-predictions': 'Archetype predictions',
    '/analysis/mr-bands': 'MR bands', '/analysis/observations': 'Observations', '/analysis/traits': 'Winning traits',
    '/r/[id]': 'Opening set', '/players/[id]': 'Player', '/players/[id]/profile': 'Player profile', '/players/[id]/sets': 'Player sets', '/players/[id]/winrates': 'Player win rates',
    '/sets/[setKey]': 'Set summary', '/sets/[setKey]/buttons': 'Set buttons', '/sets/[setKey]/drive': 'Set Drive', '/sets/[setKey]/fixes': 'Set fixes',
    '/sets/[setKey]/gameplans': 'Set gameplans', '/sets/[setKey]/neutral': 'Set neutral', '/sets/[setKey]/offense': 'Set offense',
    '/manual': 'Manual', '/manual/[section]': 'Manual', '/manual/[section]/[doc]': 'Manual', '/manual/history': 'Manual history',
    '/manual/history/[date]': 'Manual version',
  };
  const pageTitle = $derived.by(() => { const t = TITLES[$page.route.id ?? '']; return t ? `${t} | SHOTOKAN` : 'SHOTOKAN'; });
</script>

<svelte:head><title>{pageTitle}</title></svelte:head>

<!-- a thin bar while the next page's code loads (slow phones), shown only after 150 ms so fast moves don't flash (2026-12-09) -->
{#if $navigating}<div class="navbar" role="progressbar" aria-label="Loading page"></div>{/if}
<Nav />
<main>{@render children()}</main>
<footer class="muted small">
  {#if snap}Data as of {isoLocal(snap.built_at)} · snapshot {snap.id}{snap.anonymized ? ' · anonymized' : ''}{/if}
</footer>

<style>
  .navbar { position: fixed; top: 0; left: 0; right: 0; height: 3px; z-index: 100; background: var(--fg); transform-origin: left;
            animation: grow 2s ease-out 150ms both; }
  @keyframes grow { from { transform: scaleX(0); } to { transform: scaleX(.85); } }
  @media (prefers-reduced-motion: reduce) { .navbar { animation: none; opacity: .6; } }
  footer { max-width: 1100px; margin: 0 auto; padding: 0 16px 30px; }
</style>
