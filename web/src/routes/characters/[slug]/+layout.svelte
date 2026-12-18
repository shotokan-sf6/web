<script lang="ts">
  // One character's page (T-131, 2026-12-18): the name, the sets it was played in, and a tab bar; each tab is its own route
  // under /characters/<slug>. To add a tab (matchups, pro notes), add a route folder and a row to TABS.
  import { page } from '$app/state';
  import { api } from '$lib/api';
  let { children } = $props();

  // [path after /characters/<slug>, label]; the first is the default tab
  const TABS: [string, string][] = [['', 'Frame data'], ['/combos', 'Combo routes']];

  let slug = $derived(page.params.slug ?? '');
  let base = $derived(`/characters/${slug}`);
  // the picker's row for this character (name, sets); until it loads, or without one, a name from the slug
  let info: any = $state(null);
  $effect(() => {
    const s = slug;
    info = null;
    api('/characters').then((r) => { if (slug === s) info = r.data.find((c: any) => c.slug === s) ?? null; }).catch(() => { /* the tabs say what's missing */ });
  });
  const fromSlug = (s: string) => s.split('-').map((w) => w.charAt(0).toUpperCase() + w.slice(1)).join(' ');
  let name = $derived(info?.char ?? fromSlug(slug));
  const on = (path: string) => page.url.pathname.replace(/\/$/, '') === base + path;
</script>

<p class="small"><a href="/characters">Characters</a> /</p>
<h1>{name}</h1>
{#if info?.sets != null}<div class="muted small"><span class="num">{info.sets.toLocaleString()}</span> reviewed set{info.sets === 1 ? '' : 's'}</div>{/if}
<nav class="tabs" aria-label="{name} pages">
  {#each TABS as [path, label]}
    <a href={base + path} class:on={on(path)} aria-current={on(path) ? 'page' : undefined}>{label}</a>
  {/each}
</nav>

{@render children()}

<style>
  /* the player pages' tab bar (PlayerHeader.svelte) */
  .tabs { display: flex; flex-wrap: wrap; gap: 4px; margin: 14px 0 16px; border-bottom: 1px solid var(--line); }
  .tabs a { padding: 7px 14px; text-decoration: none; color: var(--muted); font-size: var(--fs-small); font-weight: 600;
            border-bottom: 2px solid transparent; margin-bottom: -1px; }
  .tabs a:hover { color: var(--accent); }
  .tabs a.on { color: var(--fg); border-bottom-color: var(--accent); }
  @media (pointer: coarse) { .tabs a { min-height: 40px; display: inline-flex; align-items: center; } }
</style>
