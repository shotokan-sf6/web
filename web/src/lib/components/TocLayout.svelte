<script lang="ts">
  // Page layout with a table of contents on the left (sticky; a row of links above the content on narrow screens).
  // items: [anchor id, label]; the page gives its sections those ids (the global [id] scroll margin clears the sticky nav).
  import type { Snippet } from 'svelte';
  let { items, children, sticky = false }: { items: [string, string][]; children: Snippet; sticky?: boolean } = $props();
</script>

<div class="layout" class:with-sticky={sticky}>
  <!-- phones: one "On this page" select instead of a sideways row of links (2026-12-09) -->
  <label class="tocsel small"><span class="muted">On this page</span>
    <select onchange={(e) => { const id = e.currentTarget.value; if (id) { document.getElementById(id)?.scrollIntoView(); history.replaceState(history.state, '', `#${id}`); } e.currentTarget.value = ''; }}>
      <option value="">Jump to a section…</option>
      {#each items as [k, l]}{#if k !== 'top'}<option value={k}>{l}</option>{/if}{/each}
    </select></label>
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
  .tocsel { display: none; }
  @media (max-width: 820px) {
    .layout { grid-template-columns: minmax(0, 1fr); gap: 8px; }
    .toc { display: none; }
    .tocsel { display: flex; align-items: center; gap: 8px; margin: 4px 0 6px; }
    .tocsel select { flex: 1 1 auto; min-width: 0; }
  }
</style>
