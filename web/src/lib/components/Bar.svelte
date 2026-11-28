<script lang="ts">
  // Inline bar on a 0-100 scale: filled from `from` (default 0) to `value`, so a bar from 50 shows how far a share
  // leans either way. `mid` draws a reference line (default at 50 when from is 50).
  let { value, from = 0, mid = from === 50 ? 50 : null, title = '', tone = '' }:
    { value: number | null; from?: number; mid?: number | null; title?: string; tone?: '' | 'ok' | 'bad' } = $props();
  const v = $derived(value == null ? null : Math.max(0, Math.min(100, value)));
  const left = $derived(v == null ? 0 : Math.min(from, v)), width = $derived(v == null ? 0 : Math.abs(v - from));
</script>

<div class="bar" {title} role="img" aria-label={title || (v == null ? 'no data' : `${Math.round(v)}`)}>
  {#if v != null}<div class="fill {tone}" style:left={`${left}%`} style:width={`${Math.max(width, 0.8)}%`}></div>{/if}
  {#if mid != null}<div class="mid" style:left={`${mid}%`}></div>{/if}
</div>

<style>
  .bar { position: relative; height: 10px; min-width: 70px; background: var(--chip); border-radius: 5px; overflow: hidden; }
  .fill { position: absolute; top: 0; bottom: 0; background: var(--accent); opacity: .75; border-radius: 4px; }
  .fill.ok { background: var(--ok); } .fill.bad { background: var(--bad); }
  .mid { position: absolute; top: 0; bottom: 0; width: 1px; background: var(--muted); }
</style>
