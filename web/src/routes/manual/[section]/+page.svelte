<script lang="ts">
  // /manual/<section> (2026-12-15): the section's first page (ManualSection).
  import { page } from '$app/state';
  import ManualSection from '$lib/components/ManualSection.svelte';
</script>

<ManualSection section={page.params.section ?? ''} />
