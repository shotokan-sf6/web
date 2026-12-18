<script lang="ts">
  // Characters (T-131, 2026-12-18): a picker. Each card opens the character's page, whose tabs (Frame data, Combo routes)
  // are in [slug]/+layout.svelte. GET /characters: one row per character with a combo sheet, with the sets it was played in.
  import { api } from '$lib/api';
  import Loading from '$lib/components/Loading.svelte';
  let data = $derived(api('/characters'));
</script>

<h1>Characters</h1>
<p class="muted">Every character in the reviewed sets. Pick one for its frame data, measured from the replay captures, and its combo routes, built from every combo the reviewed players landed.</p>
{#await data}<Loading what="the characters" />{:then r}
  {#if !r.data.length}<div class="notice">No characters in this snapshot yet.</div>{:else}
  <div class="tiles">
    {#each r.data as c (c.slug)}
      <a class="card char" class:thin={(c.sets ?? 1) < 5} href={`/characters/${c.slug}`}>
        <h3>{c.char}</h3>
        {#if c.sets != null}<div class="small"><span class="num">{c.sets.toLocaleString()}</span> set{c.sets === 1 ? '' : 's'}</div>{/if}
        <div class="muted small">{c.combos.toLocaleString()} combos</div>
      </a>
    {/each}
  </div>
  <p class="muted small">Dimmed: fewer than 5 reviewed sets. A tab with too little data says so; values with few samples are marked on each tab.</p>
  {/if}
{:catch e}<Loading error={e} />{/await}

<style>
  .char { display: block; text-decoration: none; color: inherit; }
  .char h3 { margin: 0 0 4px; }
  .char:hover h3 { color: var(--accent); }
  .thin { opacity: .55; }
</style>
