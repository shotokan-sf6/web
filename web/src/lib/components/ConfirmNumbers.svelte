<script lang="ts">
  // A player's hit confirm numbers per character (T-313, 2026-12-31): how often the follow-up came out when the button hit and when it
  // was blocked. chars = GET /players/{id}/hit-confirms (api queries/confirms.py player()); only = the page's character filter.
  // Cancels and Drive Rush cancels are two shares side by side, light strings and links also the difference in points; no number
  // before 25 hits and 25 blocks, and never one score over all. The wording describes the numbers, it doesn't grade the player.
  import Term from '$lib/components/Term.svelte';
  type Side = { n: number; made: number; pct: number | null };   // made = how many times the follow-up came out, of n
  type Num = { key: string; shape: 'shares' | 'gap'; need: number; enough: boolean; hit: Side; block: Side; gap: number | null };
  type Char = { character: string; games: number; numbers: Num[] };
  let { chars, only = null, filtered = false }: { chars: Char[]; only?: string | null; filtered?: boolean } = $props();
  const TEXT: Record<string, [string, string]> = {
    cancel: ['Cancels', 'from buttons with 15 frames or more to confirm (not 2MK), into a super, or a special or target combo ender that is -6 or worse on block'],
    drc: ['Drive Rush cancels', 'from buttons with 15 frames or more to confirm'],
    drc2mk: ['Drive Rush cancels from 2MK', 'on its own: a 2MK can’t be confirmed on one hit'],
    light: ['Light strings', 'two or more lights, then the same kind of cancel'],
    link: ['Links', 'from buttons with a link of 15 frames or more to confirm: linked on hit, another button pressed at the same time on block; not from buttons that are plus on block'],
  };
  const pts = (v: number) => `${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(v)}`;
  // a share under 1% that isn't zero reads '<1%', never '0%'; the bar is drawn from the counts, so it shows a sliver only when there was one
  const pct = (s: Side) => (s.made > 0 && s.made * 100 < s.n ? '<1%' : `${s.pct}%`);
  const any = (c: Char) => c.numbers.some((x) => x.enough);
  const shown = $derived(only ? chars.filter((c) => c.character === only) : chars.filter(any));
  const thin = $derived(only ? [] : chars.filter((c) => !any(c)));
  const rows = (c: Char): Num[][] => [c.numbers.filter((x) => x.shape === 'shares'), c.numbers.filter((x) => x.shape === 'gap')].filter((x) => x.length);
</script>

{#snippet side(label: string, s: Side, cls: string)}
  <div class="row"><span class="lab">{label}</span>
    <span class="track" aria-hidden="true">{#if s.made > 0}<span class="fill {cls}" style:width={`${(100 * s.made) / s.n}%`}></span>{/if}</span>
    <span class="num pc">{pct(s)}</span><span class="muted small of">of <span class="num">{s.n.toLocaleString()}</span></span></div>
{/snippet}

<p>How often the follow-up came out when the button hit, and when it was blocked. A big difference means it was mostly chosen after seeing the
  hit, a <Term t="hit confirm">hit confirm</Term>; two similar numbers mean it came out about as often either way.</p>
<p class="muted small">Every reviewed game captured since 4 December 2026, when captures began to mark every punish counter{filtered ? '; the filters for opponent and dates don’t change it' : ''}.
  Hits that start with a punish counter are left out.</p>

{#each shown as c (c.character)}
  {#if !only}<h3 class="who">{c.character} <span class="muted small">{c.games} game{c.games === 1 ? '' : 's'}</span></h3>{/if}
  {#each rows(c) as r}
    <div class="nums">
      {#each r as x (x.key)}
        <div class="card">
          <h4>{TEXT[x.key][0]}</h4>
          <p class="muted small what">{TEXT[x.key][1]}</p>
          {#if x.enough}
            {#if x.shape === 'gap' && x.gap != null}<div class="gap"><span class="num">{pts(x.gap)}</span> <span class="muted small">points, hit minus block</span></div>{/if}
            {@render side('On hit', x.hit, 'h')}
            {@render side('On block', x.block, 'b')}
          {:else}
            <p class="none"><b>Not enough yet.</b> <span class="muted small">Needs {x.need} hits and {x.need} blocks; so far {x.hit.n.toLocaleString()} and {x.block.n.toLocaleString()}.</span></p>
          {/if}
        </div>
      {/each}
    </div>
  {/each}
{:else}
  {#if only}<p class="muted">No games on {only} captured since then.</p>{/if}
{/each}
{#if thin.length}<p class="muted small">Not enough yet on {thin.map((c) => c.character).join(', ')} (needs 25 hits and 25 blocks).</p>{/if}

<style>
  .who { margin: 14px 0 8px; }
  .nums { display: grid; gap: var(--gap); grid-template-columns: repeat(auto-fill, minmax(min(250px, 100%), 1fr)); margin-bottom: var(--gap); }
  .nums h4 { margin: 0; font-weight: 700; font-size: var(--fs-title); }
  .what { margin: 2px 0 10px; }
  .gap { margin-bottom: 6px; white-space: nowrap; }
  .gap .num { font-size: var(--fs-figure); font-weight: 700; letter-spacing: -0.02em; line-height: 1.15; }
  .row { display: grid; grid-template-columns: 4.4em minmax(40px, 1fr) 2.8em 4.6em; align-items: center; gap: 8px; margin: 4px 0; font-size: var(--fs-small); }
  .track { display: block; height: 8px; background: var(--chip); border-radius: 2px; overflow: hidden; }
  .fill { display: block; height: 100%; min-width: 2px; }
  .fill.h { background: var(--c1); } .fill.b { background: var(--c2); }   /* categories, not player colours */
  .pc { text-align: right; font-weight: 700; }
  .of { white-space: nowrap; }
  .none { margin: 0; }
</style>
