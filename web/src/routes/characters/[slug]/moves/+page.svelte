<script lang="ts">
  // The measured moves became the character page's Frame data tab, /characters/<slug> (T-131, 2026-12-18); this path stays
  // for old links and sends them there.
  import { goto } from '$app/navigation';
  import { page } from '$app/state';
  import { onMount } from 'svelte';
  onMount(() => { goto(`/characters/${page.params.slug}${location.hash}`, { replaceState: true }); });
</script>
<p class="muted">The moves moved to the <a href="/characters/{page.params.slug}">Frame data</a> tab.</p>
