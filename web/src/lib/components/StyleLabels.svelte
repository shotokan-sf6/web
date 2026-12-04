<script lang="ts">
  // Combination labels (2026-12-04) for one player's spectra: chips, strongest first, with what each means on hover.
  import { styleLabels } from '$lib/styleLabels';
  let { spectra, max = 4 }: { spectra: { axis: string; score: number | null }[] | null | undefined; max?: number } = $props();
  let labels = $derived(styleLabels(spectra));
  let shown = $derived([...labels.filter((l) => !l.tell).slice(0, max), ...labels.filter((l) => l.tell)]);
</script>

{#if shown.length}
  <div class="labels" aria-label="Style labels">
    {#each shown as l}<span class="chip" class:tell={l.tell} title={`${l.note ?? ''}${l.pair ? ` (${l.pair})` : ''}`}>{l.label}</span>{/each}
  </div>
{/if}

<style>
  .labels { display: flex; flex-wrap: wrap; gap: 6px; margin: 6px 0 10px; }
  .chip { font-size: 0.85em; padding: 2px 9px; border-radius: 999px; border: 1px solid var(--border, #8884); background: var(--surface-2, transparent); cursor: help; }
  .chip.tell { border-style: dashed; }
</style>
