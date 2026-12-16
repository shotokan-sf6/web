<script lang="ts">
  // A line diff of one manual file, an older version against today's (2026-12-15). Lines are marked with words and signs,
  // not colour alone: "+" added since, "−" removed since; long runs of unchanged lines fold into one row.
  type Op = { op: 'same' | 'add' | 'del' | 'skip'; text?: string; n?: number };
  let { d }: { d: { path: string; from: string; to: string; added: number; removed: number; identical: boolean; ops: Op[] } } = $props();
</script>

{#if d.identical}
  <p class="notice small">No change: this file reads the same on {d.from} and {d.to}.</p>
{:else}
  <p class="small"><span class="add-k">+ {d.added} line{d.added === 1 ? '' : 's'} added</span> ·
    <span class="del-k">− {d.removed} removed</span> <span class="muted">from {d.from} to {d.to}</span></p>
  <div class="diff wrap" role="table" aria-label={`Changes to ${d.path}`}>
    {#each d.ops as o}
      {#if o.op === 'skip'}
        <div class="row skip" role="row"><span class="mk" aria-hidden="true">⋯</span><span class="tx muted">{o.n} unchanged line{o.n === 1 ? '' : 's'}</span></div>
      {:else}
        <div class={`row ${o.op}`} role="row">
          <span class="mk" aria-label={o.op === 'add' ? 'added' : o.op === 'del' ? 'removed' : 'unchanged'}>{o.op === 'add' ? '+' : o.op === 'del' ? '−' : ''}</span>
          <span class="tx">{o.text || ' '}</span>
        </div>
      {/if}
    {/each}
  </div>
{/if}

<style>
  .diff { font-family: var(--font-num); font-size: var(--fs-caption); line-height: 1.5; border: 1px solid var(--line); border-radius: 6px; background: var(--panel); }
  .row { display: grid; grid-template-columns: 2ch minmax(0, 1fr); gap: 8px; padding: 0 10px; }
  .tx { white-space: pre-wrap; overflow-wrap: anywhere; }
  .add { background: color-mix(in srgb, var(--ok) 13%, transparent); }
  .del { background: color-mix(in srgb, var(--c2) 15%, transparent); }
  .add .mk { color: var(--ok); font-weight: 700; }
  .del .mk { color: var(--c2); font-weight: 700; }
  .del .tx { text-decoration: line-through; text-decoration-color: color-mix(in srgb, var(--c2) 60%, transparent); }
  .skip { background: var(--chip); font-family: var(--font-body); padding-top: 2px; padding-bottom: 2px; }
  .add-k { color: var(--ok); font-weight: 600; }
  .del-k { color: var(--c2); font-weight: 600; }
</style>
