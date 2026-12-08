<script lang="ts">
  import { rank, contextLabel } from '$lib/format';
  let { sets, showArchetype = true }: { sets: any[]; showArchetype?: boolean } = $props();
  // last column (Set notes): a clickable icon (static/catnote.png) that opens the set's review, so it's clear each row has one
</script>

<div class="wrap card" style="padding:0">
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
  th.icon, td.icon { width: 1%; white-space: nowrap; text-align: center; padding: 3px 10px; }
  .open { display: inline-block; border-radius: 6px; line-height: 0; border: 1px solid transparent; transition: border-color .12s, transform .12s; }
  .open img { display: block; border-radius: 5px; }
  .open:hover, .open:focus-visible { border-color: var(--accent); transform: scale(1.08); }
</style>
