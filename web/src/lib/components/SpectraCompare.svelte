<script lang="ts">
  // Spectra as rows of five slots, grouped by theme, one marker per player (replaces the 20-spoke radar, 2026-12-08).
  // series: [{ name, values: {axis: score} }]; one or two players. Rows where nobody has a score are left out.
  import { ENDS } from '$lib/styleLabels';
  let { series }: { series: { name: string; values: Record<string, number | null | undefined> }[] } = $props();
  const GROUPS: [string, string[]][] = [
    ['Temperament', ['Temperament (offense)', 'Temperament (defense)', 'Composure', 'Adaptability', 'Initiative', 'Risk tolerance']],
    ['Resources and pressing', ['Resource use', 'Cash-in', 'Button economy', 'Press value']],
    ['Offense and defense', ['Offense mix', 'Defense method', 'Variety']],
    ['Movement', ['Neutral', 'Space', 'Direction', 'Gap-closing', 'Footwork rhythm', 'Escape', 'Neutral posture']],
  ];
  const has = (a: string) => series.some((s) => s.values[a] != null);
  const at = (a: string, i: number) => series.map((s, k) => [k, s.values[a]] as [number, number | null | undefined]).filter(([, v]) => v === i).map(([k]) => k);
  const describe = (a: string) => series.map((s) => `${s.name} ${s.values[a] ?? 'no score'}`).join(', ');
</script>

<div class="sc">
  {#if series.length > 1}
    <p class="legend small">{#each series as s, k}<span><i class={`m m${k}`} aria-hidden="true"></i>{s.name}</span>{/each}<span class="muted">1 = left end, 5 = right end</span></p>
  {/if}
  {#each GROUPS as [g, axes]}
    {#if axes.some(has)}
      <h4>{g}</h4>
      {#each axes.filter(has) as a}
        <div class="row" role="img" aria-label={`${a}, from ${ENDS[a][0]} (1) to ${ENDS[a][1]} (5): ${describe(a)}`}>
          <span class="axis">{a}</span>
          <span class="end l">{ENDS[a][0]}</span>
          <span class="slots">{#each [1, 2, 3, 4, 5] as i}<span class="slot">{#each at(a, i) as k}<i class={`m m${k}`}></i>{/each}</span>{/each}</span>
          <span class="end r">{ENDS[a][1]}</span>
        </div>
      {/each}
    {/if}
  {/each}
</div>

<style>
  .sc { --m0: var(--s1); --m1: var(--s2); }
  h4 { margin: 14px 0 4px; font-size: var(--fs-caption); font-weight: 600; color: var(--muted); }
  h4:first-of-type { margin-top: 4px; }
  .legend { display: flex; flex-wrap: wrap; gap: 6px 16px; align-items: center; margin: 0 0 4px; max-width: none; }
  .legend span { display: inline-flex; align-items: center; gap: 6px; }
  .row { display: grid; grid-template-columns: minmax(9rem, 12rem) minmax(5rem, 1fr) auto minmax(5rem, 1fr); align-items: center; gap: 4px 10px;
         padding: 3px 0; border-bottom: 1px solid var(--line); font-size: var(--fs-small); }
  .axis { font-weight: 600; }
  .end { color: var(--muted); font-size: var(--fs-caption); }
  .end.l { text-align: right; }
  .slots { display: inline-flex; gap: 3px; }
  .slot { width: 30px; height: 22px; border-radius: 6px; background: var(--chip); display: inline-flex; align-items: center; justify-content: center; gap: 2px; }
  .m { display: inline-block; width: 11px; height: 11px; border-radius: 50%; background: var(--m0); }
  .m1 { background: transparent; border: 2.5px solid var(--m1); }
  @media (max-width: 560px) {
    .row { grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr); }
    .axis { grid-column: 1 / -1; }
  }
</style>
