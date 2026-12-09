<script lang="ts">
  // One report. The report's own HTML is shown in a sandboxed frame: its styles can't touch the site and scripts can't run
  // (the API also sends a no-script Content-Security-Policy). allow-same-origin only lets this page size the frame to its content.
  import { page } from '$app/stores';
  import { api } from '$lib/api';
  import Loading from '$lib/components/Loading.svelte';
  let id = $derived($page.params.id);
  let data = $derived(api(`/reports/${id}`));
  let frame: HTMLIFrameElement | undefined = $state();
  let h = $state(900);
  function fit() {
    const d = frame?.contentDocument?.documentElement;
    if (d) h = Math.max(400, d.scrollHeight + 4);
  }
</script>

{#await data}<Loading />{:then r}
  {@const x = r.data}
  <div class="muted small"><a href="/reports">Reports</a> · {x.written_at}
    {#each x.players as p}
      · {#if p.player_id}<a href={`/players/${p.player_id}`}>{p.name}</a>{:else}{p.name}{/if}
    {/each}
  </div>
  <iframe bind:this={frame} title={x.title} src={`/api/v1/reports/${x.report_id}/html`} sandbox="allow-same-origin"
          style={`height:${h}px`} onload={fit}></iframe>
{:catch e}<Loading error={e} />{/await}

<svelte:window onresize={fit} />

<style>
  /* the report brings its own Dojo Board wall (api/app/report_theme.py) */
  iframe { display: block; width: 100%; border: 0; border-radius: 6px; margin-top: 10px; background: transparent; }
</style>
