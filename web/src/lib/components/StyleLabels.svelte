<script lang="ts">
  // Combination labels (2026-12-04) for one player's spectra: chips, strongest first (at most 3 plus tells, 2026-12-08),
  // with what each means on hover or keyboard focus; each links to the Glossary section that explains them (2026-12-09).
  // 2026-12-17: `stored` = the set's labels as the tools stored them (API sets: style_labels); else computed from `spectra`
  // (older snapshots). `counts` adds "in 7 of 12 sets" for a profile's labels.
  import { styleLabels, storedLabels, type StyleLabel } from '$lib/styleLabels';
  let { spectra = null, stored = null, max = 3 }: { spectra?: { axis: string; score: number | null }[] | null; stored?: any[] | null; max?: number } = $props();
  let labels: StyleLabel[] = $derived(stored ? storedLabels(stored) : styleLabels(spectra));
  const uid = `sl-${Math.random().toString(36).slice(2, 8)}`;
  let shown = $derived([...labels.filter((l) => !l.tell).slice(0, max), ...labels.filter((l) => l.tell)]);
  let openI = $state(-1);   // touch: first tap shows the note, second opens the Glossary (2026-12-09)
</script>

{#if shown.length}
  <div class="labels" aria-label="Style labels">
    {#each shown as l, i}<a class="lbl" class:tell={l.tell} class:open={openI === i} href="/glossary#labels" aria-describedby={`${uid}-${i}`}
      onclick={(ev) => { if (openI !== i && matchMedia('(hover: none)').matches) { ev.preventDefault(); openI = i; } }} onblur={() => { if (openI === i) openI = -1; }}>{l.label}<span class="tip" role="tooltip" id={`${uid}-${i}`}>{l.note ?? ''}{l.pair ? ` (${l.pair})` : ''}</span></a>{/each}
  </div>
{/if}

<style>
  .labels { display: flex; flex-wrap: wrap; gap: 6px; margin: 6px 0 10px; }
  /* plain words with a dotted underline (a term to explain), not pills: pills on this site are buttons and filters (2026-12-09) */
  .labels { column-gap: 14px; }
  .lbl { position: relative; color: inherit; font-weight: 600; text-decoration: underline dotted; text-decoration-color: var(--muted); text-underline-offset: 3px; cursor: help; }
  .tip { position: absolute; left: 0; top: calc(100% + 6px); z-index: 20; width: max-content; max-width: min(320px, calc(100vw - 32px)); padding: 8px 10px;
         background: var(--panel); color: var(--fg); border: 1px solid var(--line); border-radius: 8px; box-shadow: 0 6px 18px rgba(0,0,0,.22);
         font-size: var(--fs-caption); font-weight: 400; font-style: normal; line-height: 1.4; white-space: normal;
         display: none; pointer-events: none; }   /* display:none, not visibility:hidden: a hidden tip must not widen the page (2026-12-09) */
  .lbl:hover .tip, .lbl:focus-visible .tip, .lbl.open .tip { display: block; }
  .tip:empty { display: none; }
  .lbl.tell { font-weight: 400; font-style: italic; }
</style>
