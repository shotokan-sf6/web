<script lang="ts">
  import { goto } from '$app/navigation';
  import { api } from '$lib/api';
  import { parseJSON } from '$lib/format';
  let { compact = false } = $props();
  let q = $state('');
  let results: any[] = $state([]);
  let none = $state(false);   // a finished search with no match (2026-12-09: it used to say nothing)
  let timer: ReturnType<typeof setTimeout>;
  let input: HTMLInputElement;
  // "/" jumps to the search box from anywhere on the page (not while typing in another field)
  function slash(e: KeyboardEvent) {
    const t = e.target as HTMLElement;
    if (e.key !== '/' || e.ctrlKey || e.metaKey || e.altKey || t.closest('input, textarea, select, [contenteditable]')) return;
    e.preventDefault(); input?.focus();
  }

  function onInput() {
    clearTimeout(timer);
    const v = q.trim();
    none = false;
    if (!v) { results = []; return; }
    timer = setTimeout(async () => {
      // "a vs b" opens head to head
      const m = v.match(/^(.+?)\s+vs\.?\s+(.+)$/i);
      if (m) {
        const [a, b] = await Promise.all([api('/search', { q: m[1], limit: 1 }), api('/search', { q: m[2], limit: 1 })]);
        results = a.data[0] && b.data[0] ? [{ h2h: true, a: a.data[0], b: b.data[0] }] : [];
        none = !results.length;
        return;
      }
      results = (await api('/search', { q: v, limit: 8 })).data;
      none = !results.length && q.trim() === v;
    }, 150);
  }
  // Enter: the first match, or, with none, the Players list filtered by the text
  function enter(e: KeyboardEvent) {
    if (e.key !== 'Enter' || !q.trim()) return;
    if (results[0]) go(results[0]);
    else { const t = q.trim(); q = ''; none = false; goto(`/players?q=${encodeURIComponent(t)}`); }
  }
  function go(r: any) {
    q = ''; results = []; none = false;
    goto(r.h2h ? `/h2h/${r.a.player_id}/${r.b.player_id}` : `/players/${r.player_id}`);
  }
</script>

<svelte:window onkeydown={slash} />
<div class="search" class:compact>
  <input type="search" placeholder="Search player, CFN ID, or “a vs b”" bind:this={input} bind:value={q} oninput={onInput}
         onkeydown={enter} aria-label="Search players" />
  {#if none}<p class="none small" role="status">No player matches “{q.trim()}”. Press Enter to filter the Players list instead.</p>{/if}
  {#if results.length}
    <ul>
      {#each results as r}
        <li><button onclick={() => go(r)}>
          {#if r.h2h}<b>{r.a.name}</b> vs <b>{r.b.name}</b> <span class="muted">head to head</span>
          {:else}<b>{r.name}</b> <span class="muted">{parseJSON(r.characters, [])[0]?.[0] ?? ''} · {r.latest_band_label} · {r.sets} sets{r.other_names ? ` · also ${r.other_names}` : ''}</span>{/if}
        </button></li>
      {/each}
    </ul>
  {/if}
</div>

<style>
  .search { position: relative; width: min(100%, 520px); }
  .search.compact { width: min(100%, 300px); }
  input { width: 100%; }
  .none { position: absolute; z-index: 10; left: 0; right: 0; margin: 4px 0 0; padding: 8px 10px; background: var(--panel); border: 1px solid var(--line); border-radius: 8px; color: var(--muted); }
  ul { position: absolute; z-index: 10; left: 0; right: 0; list-style: none; margin: 4px 0 0; padding: 4px; background: var(--panel); border: 1px solid var(--line); border-radius: 8px; }
  button { all: unset; display: block; width: 100%; padding: 6px 8px; border-radius: 6px; cursor: pointer; font-size: var(--fs-small); }
  button:hover, button:focus-visible { background: var(--chip); }
</style>
