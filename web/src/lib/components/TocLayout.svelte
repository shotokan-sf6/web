<script lang="ts">
  // Page layout with a table of contents on the left (sticky; a row of links above the content on narrow screens).
  // items: [anchor id, label]; the page gives its sections those ids (the global [id] scroll margin clears the sticky nav).
  import type { Snippet } from 'svelte';
  import { onMount, setContext } from 'svelte';
  let { items, children, sticky = false }: { items: [string, string][]; children: Snippet; sticky?: boolean } = $props();
  // scroll-spy (2026-12-09): the section being read is marked in the list; "Return to top" goes last, after the sections
  // the bar-chart explainer under PairColumns shows once per page: the first table with a rate row claims it (audit 2026-12-13)
  setContext('pcKey', { owner: 0 });
  let current = $state('');
  const sections = $derived(items.filter(([k]) => k !== 'top'));
  const hasTop = $derived(items.some(([k]) => k === 'top'));
  onMount(() => {
    let raf = 0;
    const spy = () => {
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(() => {
        // a section is current once its heading has passed just under the sticky bars (the nav and, on stat tabs, the game filter)
        const cs = getComputedStyle(document.documentElement), px = (v: string) => parseFloat(cs.getPropertyValue(v)) || 0;
        const line = (innerWidth > 700 ? px('--nav-h') || 56 : 0) + (sticky ? px('--filter-h') : 0) + 40;
        let cur = '';
        for (const [k] of sections) { const el = document.getElementById(k); if (el && el.getBoundingClientRect().top <= line) cur = k; }
        current = cur;
      });
    };
    // a link straight to a section (…/neutral#lenses): the browser jumped before the data loaded, so jump once the sections exist (2026-12-13)
    const target = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)));
    // after the game filter has reported its height (--filter-h), so the heading clears it
    if (target && sections.some(([k]) => k === target.id)) setTimeout(() => target.scrollIntoView(), 80);
    spy();
    addEventListener('scroll', spy, { passive: true });
    return () => { removeEventListener('scroll', spy); cancelAnimationFrame(raf); };
  });
</script>

<div class="layout" class:with-sticky={sticky}>
  <!-- phones: one "On this page" select instead of a sideways row of links (2026-12-09) -->
  <label class="tocsel small"><span class="muted">On this page</span>
    <select onchange={(e) => { const id = e.currentTarget.value; if (id) { document.getElementById(id)?.scrollIntoView(); history.replaceState(history.state, '', `#${id}`); } e.currentTarget.value = ''; }}>
      <option value="">Jump to a section…</option>
      {#each items as [k, l]}{#if k !== 'top'}<option value={k}>{l}</option>{/if}{/each}
    </select></label>
  <aside class="toc" aria-label="On this page">
    {#each sections as [k, l]}<a href={`#${k}`} class:cur={current === k} aria-current={current === k ? 'location' : undefined}>{l}</a>{/each}
    {#if hasTop}<a class="totop" href="#top">Return to top</a>{/if}
  </aside>
  <div class="content">{@render children()}</div>
</div>

<style>
  .layout { display: grid; grid-template-columns: 180px minmax(0, 1fr); gap: 24px; align-items: start; }
  .toc { position: sticky; top: calc(var(--nav-h, 56px) + 16px); display: flex; flex-direction: column; gap: 2px; border-left: 2px solid var(--line); padding-left: 10px; margin-top: 8px; }
  .toc a { text-decoration: none; color: var(--muted); font-size: var(--fs-small); padding: 4px 0; }
  .toc a:hover, .toc a:focus-visible { color: var(--accent); }
  .toc a.cur { color: var(--fg); font-weight: 600; box-shadow: -12px 0 0 -10px var(--fg); }   /* the 2px mark sits on the list's rule */
  .toc .totop { margin-top: 8px; }
  .tocsel { display: none; }
  @media (max-width: 820px) {
    .layout { grid-template-columns: minmax(0, 1fr); gap: 8px; }
    .toc { display: none; }
    .tocsel { display: flex; align-items: center; gap: 8px; margin: 4px 0 6px; }
    .tocsel select { flex: 1 1 auto; min-width: 0; }
  }
</style>
