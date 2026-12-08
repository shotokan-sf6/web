<script lang="ts">
  // Characters: one combo sheet per character (GET /characters), built from every reviewed combo (tools/character_combos.py).
  import { api } from '$lib/api';
  import Loading from '$lib/components/Loading.svelte';
  let data = $derived(api('/characters'));
</script>

<h1>Combos by Character</h1>
<p class="muted">Combo sheets built from every combo in the reviewed sets: the most efficient route from each common starter (clean hit, counter hit, punish counter or Drive Rush, midscreen and corner), side-switch routes, and the most damaging route for each Drive budget.</p>
{#await data}<Loading />{:then r}
  {#if !r.data.length}<div class="notice">No combo sheets in this snapshot.</div>{:else}
  <div class="tiles">
    {#each r.data as c (c.slug)}
      <a class="card char" class:thin={c.efficient_routes + c.lethal_routes < 5} href={`/characters/${c.slug}`}>
        <h3>{c.char}</h3>
        <div class="muted small">{c.combos.toLocaleString()} combos · {c.starters} starters</div>
        <div class="small">{c.efficient_routes} efficient · {c.lethal_routes} lethal routes</div>
      </a>
    {/each}
  </div>
  <p class="muted small">Dimmed: fewer than 5 routes so far. Characters with few reviewed sets have thin sheets; routes with fewer than 3 uses are tagged on the sheet.</p>
  {/if}
{:catch e}<Loading error={e} />{/await}

<style>
  .char { display: block; text-decoration: none; color: inherit; }
  .char h3 { margin: 0 0 4px; }
  .char:hover h3 { color: var(--accent); }
  .thin { opacity: .55; }
</style>
