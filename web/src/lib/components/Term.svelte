<script lang="ts">
  // A site term with its one-line definition where it's used (2026-12-08): dotted underline, the definition on hover or
  // keyboard focus, and a link to its Glossary section. t = key in $lib/terms; the slot (or t) is the visible text.
  import type { Snippet } from 'svelte';
  import { TERMS } from '$lib/terms';
  let { t, children }: { t: string; children?: Snippet } = $props();
  const e = $derived(TERMS[t.toLowerCase()]);
  const id = `term-${Math.random().toString(36).slice(2, 9)}`;
  // touch screens (2026-12-09): the first tap shows the definition, a second tap opens the Glossary
  let open = $state(false);
  function tap(ev: MouseEvent) {
    if (!open && matchMedia('(hover: none)').matches) { ev.preventDefault(); open = true; }
  }
</script>

{#if e}<a class="term" class:open href={`/glossary#${e.topic}`} aria-describedby={id} onclick={tap} onblur={() => (open = false)}>{#if children}{@render children()}{:else}{t}{/if}<span class="tip" role="tooltip" {id}>{e.def}</span></a>
{:else}{#if children}{@render children()}{:else}{t}{/if}{/if}

<style>
  .term { position: relative; color: inherit; text-decoration: underline dotted; text-decoration-color: var(--muted); text-underline-offset: 3px; cursor: help; }
  .tip { position: absolute; left: 0; top: calc(100% + 6px); z-index: 20; width: max-content; max-width: min(320px, calc(100vw - 32px)); padding: 8px 10px;
         background: var(--panel); color: var(--fg); border: 1px solid var(--line); border-radius: 8px; box-shadow: 0 6px 18px rgba(0,0,0,.22);
         font-size: var(--fs-caption); font-weight: 400; line-height: 1.4; text-transform: none; letter-spacing: 0; white-space: normal;
         display: none; pointer-events: none; }   /* display:none, not visibility:hidden: a hidden tip must not widen the page (2026-12-09) */
  .term:hover .tip, .term:focus-visible .tip, .term.open .tip { display: block; }
</style>
