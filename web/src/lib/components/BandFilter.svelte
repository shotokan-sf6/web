<script lang="ts">
  // MR band filter shared by Stats by Character and Archetypes: "All" plus the Stats by MR bands. A select, not a row of
  // 8+ buttons (2026-12-09: the row pushed the data a screen down on phones, and "Under Master" overlaps the low bands).
  let { bands, value = $bindable('all') }: { bands: { id: string; label: string }[]; value?: string } = $props();
  const id = `band-${Math.random().toString(36).slice(2, 8)}`;
</script>

<div class="filters">
  <span class="field"><label class="small muted" for={id}>MR</label>
  <select {id} bind:value>{#each bands as b}<option value={b.id}>{b.label}</option>{/each}</select></span>
</div>
