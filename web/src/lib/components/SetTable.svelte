<script lang="ts">
  import { rank, contextLabel } from '$lib/format';
  const ctxOf = (s: any) => [contextLabel[s.context] ?? s.context].find((x) => x && x !== '—') ?? '';
  let { sets, showArchetype = true }: { sets: any[]; showArchetype?: boolean } = $props();
  // last column (Set notes): a clickable icon (static/catnote.png) that opens the set's review, so it's clear each row has one
</script>

<!-- phones: one stacked row per set (date, opponent, result, review); the full table from 701px up -->
<ul class="stack card">
  {#each sets as s}
    <li><a class="row" href={`/sets/${s.set_key}`}>
      <span class="top"><b>{s.opponent}</b> <span class="muted">{s.character} vs {s.opp_character}</span></span>
      <span class="res" class:ok={s.won === true || s.won === 1} class:bad={s.won === false || s.won === 0}>{s.won == null ? "Unfinished" : s.won ? "Won" : "Lost"} <span class="num">{s.games_won}–{s.games_lost}</span></span>
      <span class="sub muted small">{s.played_date}{ctxOf(s) ? ` · ${ctxOf(s)}` : ''} · {s.review} review · {rank(s.opp_mr, s.opp_league)}</span>
    </a></li>
  {/each}
</ul>
<div class="wrap card full" style="padding:0">
  <table>
    <thead><tr><th>Date</th><th>Opponent</th><th>Characters</th><th>Result</th><th>Games</th><th>MR / league</th>{#if showArchetype}<th>Archetype</th>{/if}<th>Context</th><th>Review</th><th>Prediction</th><th class="icon">Set notes</th></tr></thead>
    <tbody>
      {#each sets as s}
        <tr>
          <td class="nowrap"><a href={`/sets/${s.set_key}`}>{s.played_date}</a></td>
          <td><a href={`/players/${s.opp_id}`}>{s.opponent}</a></td>
          <td>{s.character} / {s.opp_character}</td>
          <td class={s.won == null ? '' : s.won ? 'ok' : 'bad'}><a href={`/sets/${s.set_key}`} title={s.won == null ? 'Unfinished set' : ''}>{s.won == null ? '–' : s.won ? 'W' : 'L'} {s.games_won}-{s.games_lost}</a></td>
          <td class="muted nowrap">{s.game_scores}</td>
          <td class="small nowrap">{rank(s.mr, s.league)} / {rank(s.opp_mr, s.opp_league)}</td>
          {#if showArchetype}<td>{s.archetype ?? '—'}{#if s.read_confidence === 'Low'} <span class="muted small">(low)</span>{/if}</td>{/if}
          <td>{contextLabel[s.context] ?? s.context}</td>
          <td>{s.review}</td>
          <td>{s.has_prediction ? (s.prediction_correct === 1 ? '✓' : s.prediction_correct === 0 ? '✗' : '~') : ''}</td>
          <td class="icon"><a class="open" href={`/sets/${s.set_key}`} title={`Open the set review: ${s.played_date} vs ${s.opponent}`}><img src="/catnote.png" width="28" height="27" alt={`Open the set vs ${s.opponent}`} /></a></td>
        </tr>
      {/each}
    </tbody>
  </table>
</div>

<style>
  .stack { display: none; list-style: none; margin: 0; padding: 0 !important; }
  .stack li + li { border-top: 1px solid var(--line); }
  .stack .row { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 2px 10px; padding: 10px 12px; text-decoration: none; color: inherit; }
  .stack .res { font-weight: 600; white-space: nowrap; }
  .stack .sub { grid-column: 1 / -1; }
  @media (max-width: 700px) { .stack { display: block; } .full { display: none; } }
  th.icon, td.icon { width: 1%; white-space: nowrap; text-align: center; padding: 3px 10px; }
  .open { display: inline-block; border-radius: 6px; line-height: 0; border: 1px solid transparent; transition: border-color .12s, transform .12s; }
  .open img { display: block; border-radius: 5px; }
  .open:hover, .open:focus-visible { border-color: var(--accent); transform: scale(1.08); }
</style>
