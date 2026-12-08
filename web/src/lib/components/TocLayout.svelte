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
  .toc a { text-decoration: none; color: var(--muted); font-size: var(--fs-small); padding: 4px 0; }
  .toc a:hover, .toc a:focus-visible { color: var(--accent); }
  @media (max-width: 820px) {
    .layout { grid-template-columns: minmax(0, 1fr); gap: 8px; }
    /* one sideways-scrolling row of section links, so the page content starts near the top */
    .toc { position: static; flex-direction: row; flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; gap: 6px; border-left: 0; padding: 0 0 4px; margin: 4px 0 6px; }
    .toc::-webkit-scrollbar { display: none; }
    .toc a { flex: none; white-space: nowrap; padding: 6px 12px; border: 1px solid var(--line); border-radius: 999px; background: var(--chip); color: var(--fg); }
  }
</style>
