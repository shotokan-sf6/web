<script lang="ts">
  // Stacked bars, one row per player, parts in a fixed order with fixed colours (categorical slots 1-6, validated as
  // adjacent pairs, light and dark; more parts fold into the last, neutral, colour). Rows share one scale (the largest
  // total) unless `pct`, where each row is its own 100%. A legend names the parts; segments wide enough to hold it show their value (share with `pct`), the rest on hover (2026-12-09: phones can't hover).
  // `colors` (optional) overrides the slot per part, e.g. the two player colours with a neutral grey between them.
  let { parts, rows, fmt = (v: number) => (Number.isInteger(v) ? String(v) : v.toFixed(1)), pct = false, unit = '', colors = null }:
    { parts: string[]; rows: { name: string; values: number[] }[]; fmt?: (v: number) => string; pct?: boolean; unit?: string; colors?: string[] | null } = $props();
  const C = ['var(--sb-1)', 'var(--sb-2)', 'var(--sb-3)', 'var(--sb-4)', 'var(--sb-5)', 'var(--sb-6)'];
  // a catch-all "Other" slot is always neutral grey, never a category colour (2026-12-09)
  const col = (i: number) => colors?.[i] ?? (/^other\b/i.test(parts[i] ?? '') ? 'var(--chip-strong)' : C[i]) ?? 'var(--muted)';
  const max = $derived(Math.max(1e-9, ...rows.map((r) => r.values.reduce((a, b) => a + Math.max(0, b), 0))));
</script>

<div class="sb">
  <div class="legend small">{#each parts as p, i}<span><span class="key" style:background={col(i)}></span>{p}</span>{/each}</div>
  {#each rows as r}
    {@const tot = r.values.reduce((a, b) => a + Math.max(0, b), 0)}
    <div class="row">
      <div class="small name">{r.name} <span class="muted">{pct ? '' : fmt(tot) + unit}</span></div>
      <div class="track" role="img" aria-label={`${r.name}: ${parts.map((p, i) => `${p} ${fmt(r.values[i] ?? 0)}${unit}`).join(', ')}`}>
        <div class="stack" style:width={`${pct ? 100 : (100 * tot) / max}%`}>
          {#each parts as p, i}{@const v = Math.max(0, r.values[i] ?? 0)}
            {#if v > 0}{@const share = tot ? Math.round((100 * v) / tot) : 0}
              <div class="seg" style:flex-grow={v} style:background={col(i)} title={`${r.name}: ${p} ${fmt(v)}${unit}${tot ? ` (${share}%)` : ''}`}>{#if share >= 12}<span class="sv num" aria-hidden="true">{pct ? `${share}%` : fmt(v)}</span>{/if}</div>{/if}
          {/each}
        </div>
      </div>
    </div>
  {/each}
</div>

<style>
  .sb { --sb-1: var(--c1); --sb-2: var(--c2); --sb-3: var(--c3); --sb-4: var(--c4); --sb-5: var(--c5); --sb-6: var(--chip-strong); }
  .legend { display: flex; flex-wrap: wrap; gap: 12px; margin-bottom: 8px; }
  .key { display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 6px; vertical-align: -1px; }
  .row { display: grid; grid-template-columns: minmax(170px, 240px) 1fr; gap: 10px; align-items: center; margin: 6px 0; }
  .name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .track { background: var(--chip); border-radius: 4px; height: 18px; }
  .stack { display: flex; gap: 2px; height: 100%; }
  @media (max-width: 700px) { .row { grid-template-columns: 1fr; gap: 2px; } }
  .seg { flex-basis: 0; min-width: 2px; height: 100%; border-radius: 3px; display: flex; align-items: center; justify-content: center; overflow: hidden; }
  .sv { font-size: 11px; line-height: 1; color: #fff; text-shadow: 0 0 3px rgba(0, 0, 0, .7), 0 1px 1px rgba(0, 0, 0, .6); font-weight: 600; white-space: nowrap; }
</style>
