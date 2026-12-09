<script lang="ts">
  // MR band filter shared by Stats by Character and Archetypes: "All" plus the Stats by MR bands.
  let { bands, value = $bindable('all') }: { bands: { id: string; label: string }[]; value?: string } = $props();
</script>

<div class="filters" role="group" aria-label="MR band">
  <span class="small muted">MR</span>
  {#each bands as b}
    <button class="preset" class:on={value === b.id} onclick={() => (value = b.id)}>{b.label}</button>
  {/each}
</div>

<style>
</style>
