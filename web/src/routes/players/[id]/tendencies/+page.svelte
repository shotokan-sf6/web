<script lang="ts">
  // Player page, Tendencies tab (2026-12-09): round openers and special strengths.
  import { page } from '$app/stores';
  import { api } from '$lib/api';
  import { defaultChar } from '$lib/defaultChar';
  import Loading from '$lib/components/Loading.svelte';
  import PlayerHeader from '$lib/components/PlayerHeader.svelte';
  import Tendencies from '$lib/components/Tendencies.svelte';

  let id = $derived($page.params.id);
  let data = $derived(api(`/players/${id}`));
</script>

{#await data}<Loading />{:then pr}
  <PlayerHeader p={pr.data} active="tendencies" />
  <Tendencies pid={pr.data.player_id} start={defaultChar(pr.data)} characters={(pr.data.by_character ?? []).map((c: any) => c.character)} />
{:catch e}<Loading error={e} />{/await}
