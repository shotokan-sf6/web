<script lang="ts">
  // The manual's frame (2026-12-15): the section row (Overview · Pages · Metrics · Data model · Architecture · What changed)
  // and a two-column layout, the left column for the section's pages and the current page's headings. On phones the left
  // column comes first, as a short block above the page.
  import type { Snippet } from 'svelte';
  import { longDate } from '$lib/manual';
  let { sections = [], active = '', current = null, aside, children }: {
    sections?: { id: string; title: string }[]; active?: string; current?: { date: string } | null;
    aside?: Snippet; children: Snippet;
  } = $props();
  const href = (id: string) => (id === 'changes' ? '/manual/history' : `/manual/${id}`);
</script>

<div class="crumbs muted small">
  <a href="/manual">Manual</a>
  {#if current}· version of <a href="/manual/history">{longDate(current.date)}</a>{/if}
</div>
{#if sections.length}
  <nav class="sections scrollrow" aria-label="Manual sections">
    {#each sections as s}
      <a href={href(s.id)} class="preset" class:on={active === s.id} aria-current={active === s.id ? 'page' : undefined}>{s.title}</a>
    {/each}
  </nav>
{/if}
<div class="frame" class:has-aside={!!aside}>
  {#if aside}<aside class="side">{@render aside()}</aside>{/if}
  <div class="body">{@render children()}</div>
</div>

<style>
  .crumbs { margin: 2px 0 6px; }
  .sections { display: flex; gap: 6px; margin: 4px 0 18px; flex-wrap: wrap; }
  .sections a { text-decoration: none; white-space: nowrap; }
  .frame.has-aside { display: grid; grid-template-columns: 210px minmax(0, 1fr); gap: 28px; align-items: start; }
  .side { position: sticky; top: calc(var(--nav-h, 56px) + 16px); max-height: calc(100vh - var(--nav-h, 56px) - 32px); overflow-y: auto;
    border-left: 2px solid var(--line); padding-left: 12px; font-size: var(--fs-small); }
  .side :global(h2) { font-size: var(--fs-caption); text-transform: uppercase; letter-spacing: .06em; color: var(--muted); margin: 0 0 6px; font-family: var(--font-display); font-weight: 500; }
  .side :global(h2:not(:first-child)), .side :global(.toc-headings:not(:first-child)) { margin-top: 18px; }
  .side :global(a) { display: block; text-decoration: none; color: var(--muted); padding: 3px 0; line-height: 1.3; }
  .side :global(a:hover), .side :global(a:focus-visible) { color: var(--accent); }
  .side :global(a.cur) { color: var(--fg); font-weight: 600; box-shadow: -14px 0 0 -12px var(--fg); }
  .side :global(a.l3) { padding-left: 10px; font-size: var(--fs-caption); }
  @media (max-width: 820px) {
    .sections { flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; margin-bottom: 12px; }
    .frame.has-aside { grid-template-columns: minmax(0, 1fr); gap: 10px; }
    .side { position: static; max-height: none; border-left: 0; padding: 10px 12px; background: var(--panel); border: 1px solid var(--line); border-radius: var(--radius); }
    .side :global(.toc-headings) { display: none; }
  }
</style>
