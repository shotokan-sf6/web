<script lang="ts">
  import { api } from '$lib/api';
  import Loading from '$lib/components/Loading.svelte';
  import TocLayout from '$lib/components/TocLayout.svelte';
  import Bar from '$lib/components/Bar.svelte';

  // view: every decided set, the sets without the configured player, or the configured player's own wins vs losses
  let view = $state('all');
  let data = $derived(api('/analysis/traits?view=' + view));
  const VIEWS: [string, string][] = [['all', 'All sets'], ['others', 'Everyone else'], ['me', 'You: wins vs losses']];
  const GROUPS = ['Offense', 'Defense', 'Drive', 'Neutral', 'Damage taken', 'Spectra'];
  const fmt = (r: any, v: number) => (r.unit === 'share' ? `${Math.round(v * 100)}%` : r.unit === 'score 1-5' ? v.toFixed(1) : v.toFixed(2));
  const hi = (v: number | null) => (v == null ? '—' : `${Math.round(v * 100)}%`);
  // a row "stands out" when the winner was higher (or lower) in at least 62% of the sets that weren't ties, with 20+ such sets
  const stands = (r: any) => r.winner_higher != null && r.n - r.ties >= 20 && Math.abs(r.winner_higher - 0.5) >= 0.12;
  const lean = (r: any) => (r.winner_higher > 0.5 ? 'more' : 'less');
  const slug = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
  // table of contents: the paired views have "What stands out" and Archetypes; the wins-vs-losses view only the groups
  const toc = (v: string): [string, string][] => [['top', 'Return to top'], ...(v === 'me' ? [] : [['stands-out', 'What stands out'] as [string, string]]),
    ...GROUPS.map((g): [string, string] => [slug(g), g]), ...(v === 'me' ? [] : [['archetypes', 'Set styles'] as [string, string]])];
  // wins vs losses: the difference relative to the larger side, as a bar from the middle (-100%..+100%)
  const rel = (x: any) => { const m = Math.max(Math.abs(x.winner), Math.abs(x.loser)); return m ? 50 + (50 * x.diff) / m : 50; };
</script>

<h1 id="top">What winning players do</h1>
<TocLayout items={toc(view)}>
<div style="margin:6px 0 10px">
  {#each VIEWS as [v, label]}
    <button class="chip" style={view === v ? 'font-weight:700;outline:2px solid currentColor' : ''} onclick={() => (view = v)}>{label}</button>
  {/each}
</div>
{#if view === 'me'}
  <p class="muted">Your stats in the sets you won against the sets you lost. These aren't paired (different opponents and days), so read them as tendencies; each side is the MR-weighted mean over its sets.</p>
{:else}
  <p class="muted">The winner and the loser of the same set, compared stat by stat. Pairing inside a set keeps the opponent, matchup and day the same. Each set is weighted by its players' MR (higher-MR sets count more; weights in the analysis methods doc).{view === 'others' ? ' Sets with the configured player are left out, so this is everyone else.' : ''}</p>
{/if}

{#await data}<Loading />{:then r}
  {@const d = r.data}
  {#if d.view === 'me'}
    <div class="tiles">
      <div class="card tile"><div class="muted small">Your sets</div><div class="v">{d.won}-{d.lost}</div><div class="muted small">won-lost</div></div>
    </div>
    {#if !d.rows.length}<div class="notice">No configured player in this snapshot, or no decided sets yet.</div>{/if}
    {#each GROUPS as g}
      {@const rows = d.rows.filter((x: any) => x.group === g)}
      {#if rows.length}
        <h2 id={slug(g)}>{g}</h2>
        <div class="wrap card" style="padding:0"><table>
          <thead><tr><th>Stat</th><th>In wins</th><th>In losses</th><th>Difference</th><th style="width:20%">Wins vs losses</th><th>Sets (won / lost)</th></tr></thead>
          <tbody>{#each rows as x}
            <tr><td>{x.label} <span class="muted small">({x.unit})</span></td><td>{fmt(x, x.winner)}</td><td>{fmt(x, x.loser)}</td>
              <td>{x.diff > 0 ? '+' : ''}{fmt(x, x.diff)}</td>
              <td><Bar value={rel(x)} from={50} title={`In wins ${fmt(x, x.winner)} vs in losses ${fmt(x, x.loser)}: right means higher in wins`} /></td><td>{x.n_won} / {x.n_lost}</td></tr>
          {/each}</tbody></table></div>
      {/if}
    {/each}
  {:else}
  {@const top = d.rows.filter(stands).sort((a: any, b: any) => Math.abs(b.winner_higher - 0.5) - Math.abs(a.winner_higher - 0.5))}
  <div class="tiles">
    <div class="card tile"><div class="muted small">Sets compared</div><div class="v">{d.pairs}</div></div>
    <div class="card tile"><div class="muted small">Clear differences</div><div class="v">{top.length}</div><div class="muted small">of {d.rows.length} stats</div></div>
  </div>

  <h2 id="stands-out">What stands out</h2>
  <p class="muted small">Newest measures (28 Nov 2026): the anti-air rate on jump-ins a player was free to answer, whiff-punish chances converted, and own whiffs punished. What they show so far: <a href="/analysis/observations#obs-0040">obs-0040</a>. Added 30 Nov 2026: lethal chances converted (<a href="/analysis/observations#obs-0048">obs-0048</a>), and burnouts recounted (<a href="/analysis/observations#obs-0047">obs-0047</a>). Added 6 Dec 2026: reversals (the wake-up Drive Reversal leans to the loser, the blockstun one is even, and invincible reversals don't separate winners: <a href="/analysis/observations#obs-0062">obs-0062</a>) and oki after Cammy and Mai knockdowns (<a href="/analysis/observations#obs-0063">obs-0063</a>).</p>
  {#if !top.length}<div class="notice">No stat separates winners from losers clearly yet. More sets will sharpen this.</div>{/if}
  <div class="grid">
    {#each top as t}
      <div class="card">
        <div class="muted small">{t.group}</div>
        <h3>Winners: {lean(t)} {t.label.charAt(0).toLowerCase() + t.label.slice(1)}</h3>
        <p class="small">Winner {fmt(t, t.winner)} vs loser {fmt(t, t.loser)} ({t.unit}). The winner was higher in {hi(t.winner_higher)} of {t.n - t.ties} sets{t.ties ? ` (${t.ties} ties left out)` : ''}.</p>
      </div>
    {/each}
  </div>

  {#each GROUPS as g}
    {@const rows = d.rows.filter((x: any) => x.group === g)}
    {#if rows.length}
      <h2 id={slug(g)}>{g}</h2>
      <div class="wrap card" style="padding:0"><table>
        <thead><tr><th>Stat</th><th>Winner</th><th>Loser</th><th>Difference</th><th>Winner higher in</th><th style="width:20%"><span class="sr">Chart</span></th><th>Sets</th></tr></thead>
        <tbody>{#each rows as x}
          <tr class:standout={stands(x)}><td>{x.label} <span class="muted small">({x.unit})</span></td><td>{fmt(x, x.winner)}</td><td>{fmt(x, x.loser)}</td>
            <td>{x.diff > 0 ? '+' : ''}{fmt(x, x.diff)}</td><td>{hi(x.winner_higher)}</td>
            <td><Bar value={x.winner_higher == null ? null : x.winner_higher * 100} from={50} title={`The winner was higher in ${hi(x.winner_higher)} of the sets (line: 50%)`} /></td>
            <td>{x.n}{x.ties ? ` (${x.ties} ties)` : ''}</td></tr>
        {/each}</tbody></table></div>
    {/if}
  {/each}

  <h2 id="archetypes">Set styles</h2>
  <p class="muted small">How each player played in a set (Fundamentalist is a set style; Footsies Enjoyer is the player archetype). A set style moves from set to set; the label for a player is the <a href="/analysis/archetypes#players">player archetype</a>, pooled over 5+ sets on one character.</p>
  <div class="wrap card" style="padding:0"><table>
    <thead><tr><th>Set style</th><th>Player-sets</th><th>Win rate</th><th>MR-weighted win rate</th><th style="width:24%"><span class="sr">Chart</span></th></tr></thead>
    <tbody>{#each d.archetypes as a}
      <tr><td>{a.archetype}</td><td>{a.n}</td><td>{hi(a.win_rate)}</td><td>{hi(a.weighted_win_rate)}</td>
        <td><Bar value={a.weighted_win_rate == null ? null : a.weighted_win_rate * 100} mid={50} title={`MR-weighted set win rate ${hi(a.weighted_win_rate)} (line: 50%)`} /></td></tr>
    {/each}</tbody></table></div>

  {/if}
  <p class="muted small" style="margin-top:16px">{view === 'all' ? 'Many reviewed sets include the configured player, so these numbers lean on their matches (the Everyone else view leaves them out); treat small differences as hints.' : 'Treat small differences as hints.'} Spectra are 1-5 (for Composure, higher means tilts more). Composure and Adaptability describe the set more than the player: almost none of their spread is between players (5-6%, against 20-35% for the other spectra), so read them per set, not as a trait. Damage-taken rows are shares of each player's own damage taken, so lower is better.{view === 'me' ? ' The bar shows the difference relative to the larger side: right means higher in wins.' : ' The bar shows how often the winner was higher, from the 50% line; bold stat names are the clear differences listed under What stands out.'}</p>
{:catch e}<Loading error={e} />{/await}
</TocLayout>

<style>
  .sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }
  tr.standout td:first-child { font-weight: 600; }
</style>
