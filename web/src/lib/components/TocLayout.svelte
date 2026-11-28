<script lang="ts">
  // Page layout with a table of contents on the left (sticky; a row of links above the content on narrow screens).
  // items: [anchor id, label]; the page gives its sections those ids (the global [id] scroll margin clears the sticky nav).
  import type { Snippet } from 'svelte';
  let { items, children, sticky = false }: { items: [string, string][]; children: Snippet; sticky?: boolean } = $props();
</script>

<div class="layout" class:with-sticky={sticky}>
  <aside class="toc" aria-label="On this page">
    {#each items as [k, l]}<a href={`#${k}`}>{l}</a>{/each}
  </aside>
  <div class="content">{@render children()}</div>
</div>

<style>
  .layout { display: grid; grid-template-columns: 180px minmax(0, 1fr); gap: 24px; align-items: start; }
  .toc { position: sticky; top: calc(var(--nav-h, 56px) + 16px); display: flex; flex-direction: column; gap: 2px; border-left: 2px solid var(--line); padding-left: 10px; margin-top: 8px; }
  .toc a { text-decoration: none; color: var(--muted); font-size: .88rem; padding: 4px 0; }
  .toc a:hover, .toc a:focus-visible { color: var(--accent); }
  @media (max-width: 820px) {
    .layout { grid-template-columns: 1fr; gap: 8px; }
    .toc { position: static; flex-direction: row; flex-wrap: wrap; gap: 4px 14px; border-left: 0; padding-left: 0; }
  }
</style>
