<script lang="ts">
  // Loading and error states shared by every page (2026-12-08). Loading: says what is loading, over placeholder blocks
  // the size of a typical table so the layout doesn't jump. Error: a plain sentence and a way on, not a status code.
  let { error, what }: { error?: any; what?: string } = $props();
  const message = (e: any) => {
    if (e?.status === 404) return "That page doesn't exist, or the set or player isn't in this snapshot of the database.";
    if (e?.status === 503) return `The site has no data loaded yet${e.detail ? ` (${e.detail})` : ''}. Try again in a minute.`;
    return "The data didn't load. Check your connection and reload the page.";
  };
</script>
{#if error}
  <div class="notice err" role="alert">
    <p><b>{message(error)}</b></p>
    <p class="small">Try <a href="/players">Players</a>, <a href="/sets">Sets</a> or the search box at the top.
      {#if error?.status !== 404 && error?.status !== 503 && error?.message}<span class="muted">({error.message})</span>{/if}</p>
  </div>
{:else}
  <div class="loading" aria-busy="true">
    <p class="muted small" role="status">Loading {what ?? 'this page'}…</p>
    <div class="sk" aria-hidden="true"><i style="width:40%"></i><i></i><i></i><i style="width:85%"></i><i style="width:70%"></i></div>
  </div>
{/if}

<style>
  .err p { margin: 4px 0; }
  .sk { display: grid; gap: 10px; margin-top: 8px; }
  .sk i { display: block; height: 14px; border-radius: 6px; background: var(--chip); animation: pulse 1.4s ease-in-out infinite; }
  .sk i:first-child { height: 22px; }
  @keyframes pulse { 50% { opacity: .55; } }
</style>
