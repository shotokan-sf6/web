<script lang="ts">
  // Short set link (2026-12-09): /r/<replay ID> opens the set that replay belongs to, so a set can be shared without its
  // long key (every replay ID joined with "_").
  import { page } from '$app/stores';
  import { goto } from '$app/navigation';
  import { api } from '$lib/api';
  import Loading from '$lib/components/Loading.svelte';
  let error: any = $state(null);
  $effect(() => {
    const id = ($page.params.id ?? '').toUpperCase();
    api(`/replays/${encodeURIComponent(id)}`).then((r: any) => goto(`/sets/${r.data.set_key}`, { replaceState: true })).catch((e) => (error = e));
  });
</script>

<h1>Opening the set</h1>
<Loading {error} what="the set" />
