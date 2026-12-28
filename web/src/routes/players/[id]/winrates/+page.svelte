<script lang="ts">
  // Player page, Win rate stats tab: game win rate by opponent MR band and by opponent character, per character played.
  import { page } from '$app/stores';
  import { api } from '$lib/api';
  import { defaultChar } from '$lib/defaultChar';
  import Loading from '$lib/components/Loading.svelte';
  import PlayerHeader from '$lib/components/PlayerHeader.svelte';
  import WinRates from '$lib/components/WinRates.svelte';

  let id = $derived($page.params.id);
  let data = $derived(api(`/players/${id}`));
</script>

{#await data}<Loading />{:then pr}
  <PlayerHeader p={pr.data} active="winrates" />
  <WinRates pid={pr.data.player_id} start={defaultChar(pr.data)} />
{:catch e}<Loading error={e} />{/await}
