<script lang="ts">
  // Player page, Player Behavioral Profile tab: archetype by result beside the spectra, archetype by character,
  // and spectra in won vs lost sets (all characters or one).
  import { page } from '$app/stores';
  import { api } from '$lib/api';
  import { num } from '$lib/format';
  import { archetypeCounts } from '$lib/archetype';
  import Loading from '$lib/components/Loading.svelte';
  import PlayerHeader from '$lib/components/PlayerHeader.svelte';
  import SpectrumBar from '$lib/components/SpectrumBar.svelte';

  let id = $derived($page.params.id);
  let data = $derived(Promise.all([api(`/players/${id}`), api(`/players/${id}/archetypes`)]));
  const diff = (a?: number | null, b?: number | null) => (a == null || b == null ? null : Math.round((a - b) * 10) / 10);
  let char = $state('');   // spectra won vs lost: '' = all characters
  $effect(() => { id; char = ''; });
  // won vs lost rows: the profile's (all characters) or one character's, from player_character spectra
  const wl = (p: any, a: any) => {
    if (!char) return a.spectra_by_result;
    const pc = (p.by_character ?? []).find((c: any) => c.character === char);
    return (pc?.spectra ?? []).filter((s: any) => s.n).map((s: any) => ({ axis: s.axis, mean_win: s.mean_win, n_win: s.n_win ?? 0,
      mean_loss: s.mean_loss, n_loss: s.n_loss ?? 0, sd_all: s.sd_all }));
  };
</script>

{#await data}<Loading />{:then [pr, ar]}
  {@const p = pr.data}
  {@const a = ar.data}
  {@const chars = (p.by_character ?? []).map((c: any) => c.character).filter((c: string) => archetypeCounts(a.timeline, c).length)}
  <PlayerHeader {p} active="profile" />

  <div class="grid two">
    <div class="card">
      <h3>Archetype by result</h3>
      <table><thead><tr><th>Archetype</th><th class="n">Sets</th><th class="n">Won</th><th class="n">Lost</th></tr></thead>
        <tbody>{#each a.summary as r}<tr><td>{r.archetype}{r.archetype === p.archetype ? ' (usual)' : ''}</td><td class="n">{r.sets}</td><td class="n ok">{r.wins}</td><td class="n bad">{r.losses}</td></tr>{/each}</tbody></table>
      <p class="muted small">All characters. Usual archetype: {p.archetype ?? 'unread'} ({p.archetype_n} of {p.sets} sets, {p.confidence}); deviates from it in {p.deviation_rate == null ? '—' : Math.round(p.deviation_rate * 100) + '%'} of sets.</p>
    </div>
    <div class="card">
      <h3>Spectra</h3>
      {#each p.spectra as s}<SpectrumBar {s} />{/each}
    </div>
  </div>

  <h2>Archetype by character</h2>
  {#if chars.length}
    <div class="card bychar">
      {#each chars as c}
        {@const ac = archetypeCounts(a.timeline, c)}
        <div class="row"><b>{c}:</b>
          {#each ac as r, i}<span title={`${r.archetype} in ${r.sets} set${r.sets === 1 ? '' : 's'} on ${c}: won ${r.wins}, lost ${r.losses}`}>{r.archetype} {r.sets}{i < ac.length - 1 ? ', ' : ''}</span>{/each}
        </div>
      {/each}
    </div>
    <p class="muted small">Sets read as each archetype, by the character played in the set (hover for won / lost).</p>
  {:else}<p class="muted">No archetype reads yet.</p>{/if}

  <h2>Spectra in won vs lost sets{char ? ` on ${char}` : ''}</h2>
  {#if (p.by_character ?? []).length > 1}
    <div class="filters"><label class="small" for="wl-char">Character</label>
      <select id="wl-char" bind:value={char}><option value="">All characters</option>{#each p.by_character as c}<option value={c.character}>{c.character} ({c.sets} sets)</option>{/each}</select></div>
  {/if}
  {@const rows = wl(p, a)}
  {#if rows.length}
    <div class="wrap card" style="padding:0"><table>
      <thead><tr><th>Axis</th><th class="n">Won (n)</th><th class="n">Lost (n)</th><th class="n">Difference</th><th class="n">Spread</th></tr></thead>
      <tbody>{#each rows as s}
        {@const d = diff(s.mean_win, s.mean_loss)}
        <tr><td>{s.axis}</td><td class="n">{num(s.mean_win)} ({s.n_win})</td><td class="n">{num(s.mean_loss)} ({s.n_loss})</td>
          <td class="n" style:font-weight={d != null && s.sd_all != null && Math.abs(d) > s.sd_all ? 700 : 400}>{d == null ? '—' : (d > 0 ? '+' : '') + d}</td><td class="n muted">{s.sd_all == null ? '—' : '±' + num(s.sd_all)}</td></tr>
      {/each}</tbody></table></div>
    <p class="muted small">Bold: the won-vs-lost difference is bigger than their normal set-to-set spread. Unfinished sets count in neither column.</p>
  {:else}<p class="muted">No spectra{char ? ` on ${char}` : ''} yet.</p>{/if}
{:catch e}<Loading error={e} />{/await}

<style>
  .two { grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); align-items: start; }
  .bychar .row { padding: 6px 0; border-bottom: 1px solid var(--line); }
  .bychar .row:last-child { border-bottom: 0; }
  .bychar b { margin-right: 6px; }
</style>
