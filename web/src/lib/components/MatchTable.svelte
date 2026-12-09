<script lang="ts">
  // Sets between two named players (Home's latest sets, the all-sets list), 2026-12-09: a stacked row per set on phones
  // (players, who won in words, score, date and review), the table from 701px up. The winner is said in words, never by
  // colour alone; scores are written from P1's side, the side named first.
  import { rank, contextLabel } from '$lib/format';
  let { sets, added = false, details = true }: { sets: any[]; added?: boolean; details?: boolean } = $props();
  const ctxOf = (s: any) => [contextLabel[s.context] ?? s.context].find((x) => x && x !== '—') ?? '';
  const winner = (s: any) => (s.winner_id == null ? null : s.winner_id === s.p1_id ? s.p1_name : s.p2_name);
  const pred = (s: any) => (s.has_prediction ? (s.prediction_correct === 1 ? '✓' : s.prediction_correct === 0 ? '✗' : '~') : '');
  const anyPred = $derived(details && sets.some((s) => s.has_prediction));
</script>

<ul class="stack card">
  {#each sets as s}
    <li><a class="row" href={`/sets/${s.set_key}`}>
      <span class="top"><b>{s.p1_name}</b> <span class="muted">{s.p1_char}</span> vs <b>{s.p2_name}</b> <span class="muted">{s.p2_char}</span></span>
      <span class="res num">{s.p1_games}–{s.p2_games}</span>
      <span class="sub small"><span class="who">{winner(s) ? `Won by ${winner(s)}` : 'Unfinished'}</span>
        <span class="muted"> · {s.played_date}{ctxOf(s) ? ` · ${ctxOf(s)}` : ''} · {s.review} review</span></span>
    </a></li>
  {/each}
</ul>
<div class="wrap card full" style="padding:0">
  <table>
    <thead><tr><th>Played</th><th>Players</th><th class="n">Score</th><th>Winner</th>{#if details}<th>Games</th><th>MR / league</th><th>Context</th>{/if}<th>Review</th>{#if anyPred}<th>Prediction</th>{/if}{#if added}<th>Added</th>{/if}</tr></thead>
    <tbody>{#each sets as s}
      <tr><td class="nowrap"><a href={`/sets/${s.set_key}`}>{s.played_date}</a></td>
        <td><a href={`/players/${s.p1_id}`}>{s.p1_name}</a> <span class="muted">{s.p1_char}</span> vs <a href={`/players/${s.p2_id}`}>{s.p2_name}</a> <span class="muted">{s.p2_char}</span></td>
        <td class="n nowrap"><a href={`/sets/${s.set_key}`}>{s.p1_games}–{s.p2_games}</a></td>
        <td class="nowrap">{winner(s) ?? 'Unfinished'}</td>
        {#if details}<td class="muted nowrap num">{s.game_scores}</td>
          <td class="small nowrap">{rank(s.p1_mr, s.p1_league)} / {rank(s.p2_mr, s.p2_league)}</td>
          <td>{contextLabel[s.context] ?? s.context}</td>{/if}
        <td>{s.review}</td>
        {#if anyPred}<td class="pred" aria-label={pred(s) === '✓' ? 'prediction right' : pred(s) === '✗' ? 'prediction wrong' : pred(s) ? 'prediction partly right' : 'no prediction'}>{pred(s)}</td>{/if}
        {#if added}<td class="nowrap muted">{s.reviewed_at ? s.reviewed_at.slice(0, 10) : '—'}</td>{/if}</tr>
    {/each}</tbody>
  </table>
</div>
{#if anyPred}<p class="muted small legend">Prediction: the blind pre-set prediction, ✓ right, ✗ wrong, ~ partly right.</p>{/if}

<style>
  .stack { display: none; list-style: none; margin: 0; padding: 0 !important; }
  .stack li + li { border-top: 1px solid var(--line); }
  .stack .row { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 2px 10px; padding: 10px 12px; text-decoration: none; color: inherit; }
  .stack .res { font-weight: 600; white-space: nowrap; }
  .stack .sub { grid-column: 1 / -1; }
  .stack .who { font-weight: 600; }
  .pred { text-align: center; }
  .legend { margin-top: 6px; }
  @media (max-width: 700px) { .stack { display: block; } .full, .legend { display: none; } }
</style>
