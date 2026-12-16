<script lang="ts">
  // One rendered manual page (2026-12-15): html from $lib/manual's render(), Mermaid diagrams drawn after it lands.
  import { tick } from 'svelte';
  import { renderMermaid } from '$lib/mermaid';
  let { html }: { html: string } = $props();
  let el: HTMLElement | undefined = $state();
  $effect(() => { html; tick().then(() => renderMermaid(el)); });
</script>

<article class="mdoc" bind:this={el}>{@html html}</article>

<style>
  .mdoc { min-width: 0; }
  .mdoc :global(h2) { margin-top: 30px; padding-top: 10px; border-top: 1px solid var(--line); }
  .mdoc :global(h2:first-child) { margin-top: 6px; border-top: 0; padding-top: 0; }
  .mdoc :global(h3) { margin: 22px 0 6px; }
  .mdoc :global(h4) { margin: 16px 0 4px; font-size: var(--fs-body); }
  .mdoc :global(:is(h2, h3, h4)[id]) { scroll-margin-top: calc(var(--nav-h, 56px) + 16px); }
  .mdoc :global(p), .mdoc :global(li) { max-width: 72ch; }
  .mdoc :global(li) { margin: 3px 0; }
  .mdoc :global(ul), .mdoc :global(ol) { padding-left: 1.3em; }
  .mdoc :global(code) { font-family: var(--font-num); font-size: .86em; background: var(--chip); border-radius: 4px; padding: 0 4px; overflow-wrap: anywhere; }
  .mdoc :global(pre.code) { background: var(--panel); border: 1px solid var(--line); border-radius: 6px; padding: 10px 12px; overflow-x: auto;
    font-size: var(--fs-caption); line-height: 1.45; margin: 10px 0 14px; }
  .mdoc :global(pre.code code) { background: none; padding: 0; font-size: inherit; overflow-wrap: normal; }
  .mdoc :global(table) { margin: 8px 0 14px; }
  .mdoc :global(td) { max-width: 52ch; }
  .mdoc :global(td code) { overflow-wrap: anywhere; }
  .mdoc :global(blockquote) { margin: 10px 0; padding: 4px 14px; border-left: 3px solid var(--line); color: var(--muted); }
  .mdoc :global(hr) { border: 0; border-top: 1px solid var(--line); margin: 20px 0; }
  .mdoc :global(figure.mermaid) { margin: 12px 0 18px; padding: 12px; background: var(--panel); border: 1px solid var(--line); border-radius: 6px; overflow-x: auto; }
  .mdoc :global(figure.mermaid[data-done='ok']) { text-align: left; }
  /* sized by mermaid.ts fit(): the column, or half natural size and the figure scrolls sideways */
  .mdoc :global(figure.mermaid svg) { max-width: none !important; height: auto; }
  .mdoc :global(figure.mermaid:not([data-done='ok']) pre.code) { border: 0; margin: 0; padding: 0; }
  .mdoc :global(a[target='_blank']::after) { content: ' ↗'; font-size: .8em; color: var(--muted); }
</style>
