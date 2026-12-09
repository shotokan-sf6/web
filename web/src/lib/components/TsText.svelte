<script lang="ts">
  // Text with its timestamps marked (2026-12-09): "G1 R2 @77", "R3 @54" and "@99" get the timestamp style (.ts: numeric face,
  // round-timer yellow, no line break inside), the rest stays plain text. No HTML is injected.
  let { text }: { text: string | null | undefined } = $props();
  const RE = /((?:G\d+ )?R\d+ @\d+|@\d{1,2}\b)/g;
  const parts = $derived((text ?? '').split(RE));
</script>
{#each parts as p, i}{#if i % 2}<span class="ts">{p}</span>{:else}{p}{/if}{/each}
