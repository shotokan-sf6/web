<script lang="ts">
  import { page } from '$app/state';
  import SearchBox from './SearchBox.svelte';
  import { onMount } from 'svelte';
  import { api } from '$lib/api';

  // Reports only show up when the snapshot carries some (publish config reports_dir; none on a public build without it)
  let hasReports = $state(false);
  onMount(async () => { try { hasReports = (await api('/reports')).data.length > 0; } catch { /* older API: no reports */ } });

  // Top-level items: plain links, or a group with sub-pages (2026-12-08: Stats and Library). URLs are unchanged.
  type Link = { href: string; label: string };
  type Item = Link | { label: string; children: Link[] };
  let items: Item[] = $derived([
    { href: '/players', label: 'Players' },
    { href: '/sets', label: 'Sets' },
    { label: 'Stats', children: [
      { href: '/analysis/mr-bands', label: 'MR bands' },
      { href: '/matchups', label: 'Character matchups' },
      { href: '/analysis/archetypes', label: 'Archetypes' },
      { href: '/analysis/traits', label: 'What winners do differently' }
    ] },
    { label: 'Library', children: [
      { href: '/analysis/observations', label: 'Observations' },
      ...(hasReports ? [{ href: '/reports', label: 'Reports' }] : []),
      { href: '/glossary', label: 'Glossary' },
      { href: '/characters', label: 'Characters' },   // T-131: picker, then Frame data / Combo routes tabs
      { href: '/rankings', label: 'Buckler rankings' },
      { href: '/manual', label: 'Manual' },   // 2026-12-15: features, pages, metrics, architecture, versioned by day
      { href: '/about', label: 'About' }
    ] }
  ]);

  const active = (href: string) => page.url.pathname === href || page.url.pathname.startsWith(href + '/');
  const groupActive = (it: Item) => 'children' in it && it.children.some((c) => active(c.href));
  // the group holding the current page shows its sub-pages as a second row
  let current = $derived(items.find((it) => groupActive(it)) as { label: string; children: Link[] } | undefined);

  // one open dropdown at a time; closes on navigation, outside click or Escape
  let open = $state('');
  $effect(() => { page.url.pathname; open = ''; });
  function outside(e: MouseEvent) { if (!(e.target as HTMLElement).closest('.group')) open = ''; }

  // publish the header's height as --nav-h, so sticky page bars (filters, tables of contents) sit right under it
  // On phones the header isn't sticky (it would cover a quarter of the screen), so sticky bars sit at the top instead.
  let navH = $state(0);
  let narrow = $state(false);
  onMount(() => {
    const mq = window.matchMedia('(max-width: 700px)');
    narrow = mq.matches;
    const on = (e: MediaQueryListEvent) => (narrow = e.matches);
    mq.addEventListener('change', on);
    return () => mq.removeEventListener('change', on);
  });
  $effect(() => { if (navH) document.documentElement.style.setProperty('--nav-h', narrow ? '0px' : `${navH}px`); });
</script>

<svelte:window onclick={outside} onkeydown={(e) => { if (e.key === 'Escape') open = ''; }} />

<header bind:clientHeight={navH}>
  <div class="top">
    <a class="brand" href="/">SHOTOKAN</a>
    <nav aria-label="Main">
      {#each items as it}
        {#if 'children' in it}
          <div class="group">
            <button type="button" class:active={groupActive(it)} aria-expanded={open === it.label} aria-controls={`menu-${it.label}`}
              onclick={() => (open = open === it.label ? '' : it.label)}>{it.label} <span class="caret" aria-hidden="true">▾</span></button>
            {#if open === it.label}
              <div class="menu" id={`menu-${it.label}`}>
                {#each it.children as c}
                  <a href={c.href} class:active={active(c.href)} aria-current={active(c.href) ? 'page' : undefined}>{c.label}</a>
                {/each}
              </div>
            {/if}
          </div>
        {:else}
          <a href={it.href} class:active={active(it.href)} aria-current={active(it.href) ? 'page' : undefined}>{it.label}</a>
        {/if}
      {/each}
    </nav>
    <SearchBox compact />
  </div>
  {#if current}
    <nav class="sub scrollrow" aria-label={current.label}>
      {#each current.children as c}
        <a href={c.href} class:active={active(c.href)} aria-current={active(c.href) ? 'page' : undefined}>{c.label}</a>
      {/each}
    </nav>
  {/if}
</header>

<style>
  header { padding: 10px 16px; border-bottom: 1px solid var(--line); background: var(--panel); position: sticky; top: 0; z-index: 10; }
  /* phones (2026-12-09): the site header scrolls away, so only the page's own filter bar sticks (it was ~130px together) */
  @media (max-width: 700px) { header { position: static; } }
  .sub.scrollrow { --wrap-bg: var(--panel); }   /* the scroll cue blends into the header panel */
  .top { display: flex; flex-wrap: wrap; gap: 14px; align-items: center; }
  .brand { font-family: var(--font-display); font-weight: 700; font-size: 1.35rem; letter-spacing: .08em; text-decoration: none; }
  nav { display: flex; flex-wrap: wrap; gap: 6px; font-size: var(--fs-small); flex: 1; align-items: center; }
  nav a, .group > button { text-decoration: none; color: var(--fg); font: inherit; font-weight: 500; padding: 6px 12px; border: 1px solid var(--line); border-radius: 999px; background: var(--chip); cursor: pointer; transition: background .12s, border-color .12s; }
  nav a:hover, .group > button:hover { border-color: var(--accent); color: var(--accent); background: var(--panel); }
  nav a.active, .group > button.active { background: var(--accent); border-color: var(--accent); color: var(--on-accent); }
  nav a:focus-visible, .group > button:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  .caret { font-size: .75em; margin-left: 2px; }
  .group { position: relative; }
  .menu { position: absolute; top: calc(100% + 6px); left: 0; min-width: 200px; display: flex; flex-direction: column; gap: 2px; padding: 6px; background: var(--panel); border: 1px solid var(--line); border-radius: 10px; box-shadow: 0 8px 24px rgba(0, 0, 0, .35); z-index: 20; }
  .menu a { border: none; border-radius: 6px; background: none; padding: 7px 10px; white-space: nowrap; }
  .menu a:hover { background: var(--chip); }
  .menu a.active { background: var(--accent); color: var(--on-accent); }
  .sub { margin-top: 8px; padding-top: 8px; border-top: 1px solid var(--line); flex: none; font-size: var(--fs-small); }
  .sub a { padding: 4px 10px; }
  .group:last-child .menu { left: auto; right: 0; }
  @media (max-width: 700px) {
    header { position: static; padding: 8px 12px; }
    .top { gap: 8px 10px; }
    .top :global(.search.compact) { width: 100%; order: 3; }
    nav { flex: 1 1 auto; }
    /* sub-pages: one row that scrolls sideways, not a wrapped block */
    .sub { flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; margin: 8px -12px 0; padding: 8px 12px 2px; }
    .sub::-webkit-scrollbar { display: none; }
    .sub a { white-space: nowrap; flex: none; }
  }
  @media (pointer: coarse) {
    nav a, .group > button { min-height: 40px; display: inline-flex; align-items: center; }
    .menu a { padding: 11px 12px; }
  }
</style>
