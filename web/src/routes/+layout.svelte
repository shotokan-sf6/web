<script lang="ts">
  // fonts bundled with the site (no Google requests): Barlow for prose, Barlow Condensed for headings, JetBrains Mono for measured figures
  import '@fontsource/barlow/400.css';
  import '@fontsource/barlow/600.css';
  import '@fontsource/barlow-condensed/500.css';
  import '@fontsource/barlow-condensed/700.css';
  import '@fontsource/jetbrains-mono/400.css';
  import '@fontsource/jetbrains-mono/700.css';
  import '../app.css';
  import Nav from '$lib/components/Nav.svelte';
  import { onMount } from 'svelte';
  import { api } from '$lib/api';
  let { children } = $props();
  let snap: any = $state(null);
  onMount(async () => { try { snap = (await api('/meta')).snapshot; } catch { /* shown by pages */ } });
</script>

<Nav />
<main>{@render children()}</main>
<footer class="muted small">
  {#if snap}Data as of {new Date(snap.built_at).toLocaleString()} · snapshot {snap.id}{snap.anonymized ? ' · anonymized' : ''}{/if}
</footer>

<style>
  footer { max-width: 1100px; margin: 0 auto; padding: 0 16px 30px; }
</style>
