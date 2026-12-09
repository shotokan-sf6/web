<script lang="ts">
  // Combination labels (2026-12-04) for one player's spectra: chips, strongest first (at most 3 plus tells, 2026-12-08),
  // with what each means on hover or keyboard focus; each links to the Glossary section that explains them (2026-12-09).
  import { styleLabels } from '$lib/styleLabels';
  let { spectra, max = 3 }: { spectra: { axis: string; score: number | null }[] | null | undefined; max?: number } = $props();
  let labels = $derived(styleLabels(spectra));
  const uid = `sl-${Math.random().toString(36).slice(2, 8)}`;
  let shown = $derived([...labels.filter((l) => !l.tell).slice(0, max), ...labels.filter((l) => l.tell)]);
</script>

{#if shown.length}
  <div class="labels" aria-label="Style labels">
    {#each shown as l, i}<a class="lbl" class:tell={l.tell} href="/glossary#labels" aria-describedby={`${uid}-${i}`}>{l.label}<span class="tip" role="tooltip" id={`${uid}-${i}`}>{l.note ?? ''}{l.pair ? ` (${l.pair})` : ''}</span></a>{/each}
  </div>
{/if}

<style>
  .labels { display: flex; flex-wrap: wrap; gap: 6px; margin: 6px 0 10px; }
  /* plain words with a dotted underline (a term to explain), not pills: pills on this site are buttons and filters (2026-12-09) */
  .labels { column-gap: 14px; }
  .lbl { position: relative; color: inherit; font-weight: 600; text-decoration: underline dotted; text-decoration-color: var(--muted); text-underline-offset: 3px; cursor: help; }
  .tip { position: absolute; left: 0; top: calc(100% + 6px); z-index: 20; width: max-content; max-width: min(320px, 80vw); padding: 8px 10px;
         background: var(--panel); color: var(--fg); border: 1px solid var(--line); border-radius: 8px; box-shadow: 0 6px 18px rgba(0,0,0,.22);
         font-size: var(--fs-caption); font-weight: 400; font-style: normal; line-height: 1.4; white-space: normal;
         opacity: 0; visibility: hidden; transition: opacity .12s ease-out; pointer-events: none; }
  .lbl:hover .tip, .lbl:focus-visible .tip { opacity: 1; visibility: visible; }
  .tip:empty { display: none; }
  .lbl.tell { font-weight: 400; font-style: italic; }
</style>
