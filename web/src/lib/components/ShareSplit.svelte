<script lang="ts">
  // A two-way share (2026-12-08): one 100% bar split between the players, both shares printed, a tick at 50% so an even
  // split is easy to read. Player colours are categorical slots 1-2. Only for parts of one whole (e.g. a set's decision presses).
  let { names, a, b, label, fmt = (v: number) => `${Math.round(v)}%` }: { names: [string, string]; a: number | null; b: number | null; label: string; fmt?: (v: number) => string } = $props();
  const pa = $derived(a != null && b != null && a + b > 0 ? (100 * a) / (a + b) : null);
</script>

{#if pa != null}
  <div class="ss" role="img" aria-label={`${label}: ${names[0]} ${fmt(pa)}, ${names[1]} ${fmt(100 - pa)}`}>
    <div class="cap small">{label}</div>
    <div class="ends small"><span><span class="key" style="background:var(--ss-1)"></span>{names[0]} <b>{fmt(pa)}</b></span>
      <span><b>{fmt(100 - pa)}</b> {names[1]}<span class="key r" style="background:var(--ss-2)"></span></span></div>
    <div class="track">
      {#if pa > 0}<div style:width={`${pa}%`} style:background="var(--ss-1)" title={`${names[0]}: ${fmt(pa)}`}></div>{/if}
      {#if pa < 100}<div style:width={`${100 - pa}%`} style:background="var(--ss-2)" title={`${names[1]}: ${fmt(100 - pa)}`}></div>{/if}
      <span class="mid" aria-hidden="true"></span>
    </div>
    <div class="scale small muted"><span>0%</span><span>50%</span><span>100%</span></div>
  </div>
{/if}

<style>
  .ss { --ss-1: #257de0; --ss-2: #f47230; margin: 4px 0 14px; }
  @media (prefers-color-scheme: dark) { .ss { --ss-1: #338ced; --ss-2: #e76624; } }
  .cap { color: var(--muted); margin-bottom: 4px; }
  .ends { display: flex; justify-content: space-between; gap: 12px; margin-bottom: 4px; }
  .key { display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 6px; vertical-align: -1px; }
  .key.r { margin: 0 0 0 6px; }
  .track { position: relative; display: flex; gap: 2px; height: 16px; }
  .track > div { height: 100%; min-width: 2px; }
  .track > div:first-child { border-radius: 4px 0 0 4px; }
  .track > div:nth-child(2) { border-radius: 0 4px 4px 0; }
  .mid { position: absolute; left: 50%; top: -4px; bottom: -4px; width: 2px; margin-left: -1px; background: var(--fg); }
  .scale { display: flex; justify-content: space-between; margin-top: 2px; }
</style>
