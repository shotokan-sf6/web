<script lang="ts">
  // Every metric definition (2026-12-15), grouped and searchable: label, key, how it is scaled (counts per round, rates
  // pooled), what it is computed from, which way is better and what it means. Used by /manual/metrics (live metric_defs)
  // and by an older manual version's metrics.json.
  import { slug } from '$lib/manual';
  type M = { key: string; label: string; group: string; kind: string; num?: string | null; den?: string | null; per?: string | null; num2?: string | null; den2?: string | null; min_n?: number | null;
    better?: string | null; meaning?: string | null; since?: string | null; aliases?: string[]; scaling?: string };
  let { groups, q = $bindable('') }: { groups: { group: string; metrics: M[] }[]; q?: string } = $props();
  const KIND: Record<string, string> = { count: 'per round', rate: 'rate (%), pooled', ratio: 'ratio, pooled', gap: 'percentage points, pooled', share: 'share of damage taken (%)', base: 'base count (n)', value: 'value' };
  const scaling = (m: M) => m.scaling ?? (m.kind === 'count' && m.per ? `per ${m.per}` : KIND[m.kind] ?? m.kind);
  const from = (m: M) => m.kind === 'gap' ? `${m.num} / ${m.den} - ${m.num2} / ${m.den2}` : (m.kind === 'rate' || m.kind === 'ratio') && m.num && m.den ? `${m.num} / ${m.den}` : m.num ?? '';
  const match = (m: M, t: string) => !t || [m.key, m.label, m.meaning, m.group, ...(m.aliases ?? [])].some((x) => (x ?? '').toLowerCase().includes(t));
  let shown = $derived.by(() => {
    const t = q.trim().toLowerCase();
    return groups.map((g) => ({ ...g, metrics: g.metrics.filter((m) => match(m, t)) })).filter((g) => g.metrics.length);
  });
  let total = $derived(shown.reduce((n, g) => n + g.metrics.length, 0));
</script>

<div class="filters">
  <label class="field grow"><span class="muted small">Find a metric</span>
    <input type="search" bind:value={q} placeholder="e.g. anti-air, oki, burnout" /></label>
  <span class="muted small" role="status">{total} metric{total === 1 ? '' : 's'}</span>
</div>
{#each shown as g}
  <section id={`g-${slug(g.group)}`}>
    <h2>{g.group} <span class="muted small num">{g.metrics.length}</span></h2>
    <dl class="metrics">
      {#each g.metrics as m (m.key)}
        <div class="m" id={`m-${m.key}`}>
          <dt><span class="label">{m.label}</span> <code>{m.key}</code>
            {#if m.aliases?.length}<span class="muted small">was {m.aliases.join(', ')}</span>{/if}</dt>
          <dd>
            <span class="chip">{scaling(m)}</span>
            {#if m.better}<span class="chip">{m.better} is better</span>{/if}
            {#if from(m)}<span class="small muted">from <code>{from(m)}</code></span>{/if}
            {#if m.since}<span class="small muted">· since <span class="num">{m.since}</span></span>{/if}
            {#if m.meaning}<p class="small">{m.meaning}</p>{/if}
          </dd>
        </div>
      {/each}
    </dl>
  </section>
{:else}
  <p class="muted">No metric matches "{q}".</p>
{/each}

<style>
  .grow { flex: 1 1 260px; }
  .grow input { width: 100%; }
  .grow span { white-space: nowrap; }
  section { scroll-margin-top: calc(var(--nav-h, 56px) + 16px); }
  h2 { display: flex; align-items: baseline; gap: 8px; }
  .metrics { margin: 0; display: grid; gap: 0; }
  .m { display: grid; grid-template-columns: minmax(12rem, 18rem) minmax(0, 1fr); gap: 4px 18px; padding: 9px 0; border-bottom: 1px solid var(--line); scroll-margin-top: calc(var(--nav-h, 56px) + 16px); }
  dt { margin: 0; line-height: 1.35; }
  dt .label { font-weight: 600; }
  dt code, dd code { font-family: var(--font-num); font-size: .82em; background: var(--chip); border-radius: 4px; padding: 0 4px; overflow-wrap: anywhere; }
  dd { margin: 0; }
  dd p { margin: 4px 0 0; }
  .chip { margin-bottom: 2px; }
  @media (max-width: 700px) { .m { grid-template-columns: minmax(0, 1fr); } }
</style>
