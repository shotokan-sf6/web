<script lang="ts">
  // Trend sparkline: one value per category (e.g. MR bands, low to high), drawn left to right. Gaps (null) break the
  // line; thin categories (dim) get hollow markers. Each marker has a tooltip; the table next to it carries the values.
  let { values, labels, dim = [], fmt = (v: number) => String(v), name = '' }:
    { values: (number | null)[]; labels: string[]; dim?: boolean[]; fmt?: (v: number) => string; name?: string } = $props();
  const W = 132, H = 30, P = 5;
  const pts = $derived.by(() => {
    const vs = values.filter((v): v is number => v != null);
    const lo = Math.min(...vs), hi = Math.max(...vs), span = hi - lo || 1;
    const step = values.length > 1 ? (W - 2 * P) / (values.length - 1) : 0;
    return values.map((v, i) => (v == null ? null : { x: P + i * step, y: hi === lo ? H / 2 : H - P - ((v - lo) / span) * (H - 2 * P), v, i }));
  });
  // polyline segments between consecutive non-null points
  const segs = $derived.by(() => {
    const out: string[] = []; let cur: string[] = [];
    for (const p of pts) { if (p) cur.push(`${p.x},${p.y}`); else { if (cur.length > 1) out.push(cur.join(' ')); cur = []; } }
    if (cur.length > 1) out.push(cur.join(' '));
    return out;
  });
</script>

{#if pts.some((p) => p)}
  <svg viewBox={`0 0 ${W} ${H}`} width={W} height={H} role="img"
       aria-label={`${name ? name + ': ' : ''}${pts.map((p, i) => `${labels[i]} ${p ? fmt(p.v) : 'no data'}`).join(', ')}`}>
    {#each segs as s}<polyline points={s} fill="none" stroke="var(--spark, var(--accent))" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" />{/each}
    {#each pts as p}{#if p}
      <circle cx={p.x} cy={p.y} r="2.6" fill={dim[p.i] ? 'var(--panel)' : 'var(--spark, var(--accent))'} stroke="var(--spark, var(--accent))" stroke-width="1.5" />
      <circle cx={p.x} cy={p.y} r="7" fill="transparent"><title>{labels[p.i]}: {fmt(p.v)}{dim[p.i] ? ' (few player-sets)' : ''}</title></circle>
    {/if}{/each}
  </svg>
{:else}<span class="muted small">—</span>{/if}

<style>svg { display: block; overflow: visible; }</style>
