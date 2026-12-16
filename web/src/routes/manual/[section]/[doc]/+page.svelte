<script lang="ts">
  // /manual/<section>/<doc> (2026-12-15): one manual page (ManualSection).
  import { page } from '$app/state';
  import ManualSection from '$lib/components/ManualSection.svelte';
</script>

<ManualSection section={page.params.section ?? ''} doc={page.params.doc ?? null} />
