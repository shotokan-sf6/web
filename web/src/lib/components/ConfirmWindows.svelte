<script lang="ts">
  // Hit confirm windows of one character (T-313, 2026-12-31): how long each button gives to see that it hit before the follow-up
  // has to come out. w = the moves page's `hit_confirm` (api queries/confirms.py windows()): cancels per button, links per pair.
  // Our own numbers: measured in the captures, or calculated from the button's measured frames, and marked as which.
  import Term from '$lib/components/Term.svelte';
  type Cancel = { button: string; window: number | null; source: string | null; n: number; confirmable: boolean; state: string; note: string };
  type Link = { button: string; to: string; window: number; observation: number; press: number; confirmable: boolean; note: string };
  let { w }: { w: { min_window: number; cancels: Cancel[]; links: Link[] } } = $props();
  const LINK = ', ';   // between the two buttons of a link: ',' here, while the combo pages write ' > ' for links and cancels alike. This is the one place to change it
  const f = (v: number | null) => (v == null ? '—' : `${v}f`);
  const up = (s: string) => s[0].toUpperCase() + s.slice(1);
  const from = (c: Cancel) => c.source === 'measured' ? `the latest cancel seen, of ${c.n.toLocaleString()}` : 'worked out from this button’s own measured frames';
</script>

<h2 id="hit-confirm">Hit confirm</h2>
<p>A <Term t="hit confirm">hit confirm</Term> is seeing that your button hit before you commit to the next move. These numbers say how many
  frames you get for that (60 frames are one second). From {w.min_window} frames up it can be done on reaction; under that, one hit
  on its own can't be confirmed reliably. Single lights are too fast to confirm, but they chain: run two or more and confirm the last one.</p>
<p class="small muted">For a clean hit on the button's first active frame. A counter hit, a punish counter or a later active frame changes the time you get.</p>

{#if w.cancels.length}
  <h3>Cancels: button into a special or super</h3>
  <div class="card flush"><div class="wrap"><table class="fit">
    <thead><tr><th>Button</th><th class="n"><Term t="to confirm">To confirm</Term></th><th>Number is</th><th>Can you confirm it?</th></tr></thead>
    <tbody>{#each w.cancels as c (c.button)}
      <tr><td class="btn"><b>{c.button}</b></td><td class="n">{f(c.window)}</td>
        <td class="src">{#if c.source}<span title={from(c)}>{c.source}</span>{:else}<span class="muted">—</span>{/if}</td>
        <td class:muted={!c.confirmable}>{up(c.note)}</td></tr>
    {/each}</tbody></table></div></div>
{/if}

{#if w.links.length}
  <h3>Links: button, then another button</h3>
  <div class="card flush"><div class="wrap"><table class="fit">
    <thead><tr><th>Link</th><th class="n"><Term t="to confirm">To confirm</Term></th><th class="n"><Term t="to see it">To see it</Term></th>
      <th class="n"><Term t="to press">To press</Term></th><th>Can you confirm it?</th></tr></thead>
    <tbody>{#each w.links as l, i (l.button + l.to)}
      <tr class:same={i > 0 && w.links[i - 1].button === l.button}><td class="btn"><b>{l.button}{LINK}{l.to}</b></td><td class="n">{f(l.window)}</td><td class="n">{f(l.observation)}</td><td class="n">{f(l.press)}</td>
        <td class:muted={!l.confirmable}>{up(l.note)}</td></tr>
    {/each}</tbody></table></div></div>
{/if}

<ul class="small muted">
  <li><b>To confirm:</b> the number players quote. For a link it leaves out the first button's recovery; <b>to see it</b> is all the time from the hit until the next button has to start.</li>
  <li><b>To press:</b> how many frames there are to press the next button. Pressing up to 4 frames early still works; the last frame to press stays the same, so it gives no extra time to see the hit.</li>
  <li><b>Measured</b> is the latest cancel seen in the replay captures (100 or more seen). <b>Calculated</b> is worked out from the button's own measured frames. All links are calculated.</li>
  <li>A cancel's number counts the frame the button touches, a link's doesn't: counted the same way, a link would be 1 frame longer.</li>
</ul>

<style>
  h2 { margin-top: 28px; }
  h3 { margin-top: 16px; }
  .flush { padding: 0; margin-bottom: 8px; }
  .btn { white-space: nowrap; }
  .fit { width: 100%; }
  .fit td:last-child, .fit th:last-child { width: 55%; }
  .src span { text-decoration: underline dotted; text-decoration-color: var(--muted); text-underline-offset: 3px; cursor: help; }
  .src .muted { text-decoration: none; cursor: auto; }
  @media (max-width: 700px) { .fit th, .fit td { padding: 7px 6px; } .fit td:last-child, .fit th:last-child { width: auto; } .fit th { white-space: normal; } .wrap .fit td { min-width: 0; } }
</style>
