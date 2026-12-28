<script lang="ts">
  // Player page, Player Behavioral Profile tab. One character filter (All characters or one played) drives everything:
  // archetype by result and spectra in won vs lost sets on the left; on the right the trait line (2026-12-17, T-75: archetype,
  // the 2-3 spectra furthest from 3, style labels that held in most sets) and every spectrum in a fold.
  import { page } from '$app/stores';
  import { api } from '$lib/api';
  import { num } from '$lib/format';
  import { archetypeCounts, archetypeOf } from '$lib/archetype';
  import { defaultChar } from '$lib/defaultChar';
  import Loading from '$lib/components/Loading.svelte';
  import PlayerHeader from '$lib/components/PlayerHeader.svelte';
  import SpectrumBar from '$lib/components/SpectrumBar.svelte';
  import SpectraCompare from '$lib/components/SpectraCompare.svelte';

  let id = $derived($page.params.id);
  let data = $derived(Promise.all([api(`/players/${id}`), api(`/players/${id}/archetypes`)]));
  const diff = (a?: number | null, b?: number | null) => (a == null || b == null ? null : Math.round((a - b) * 10) / 10);
  let char = $state('');   // '' = all characters; starts on the character played last
  $effect(() => { const n = id; data.then(([pr]) => { if (n === id) char = defaultChar(pr.data); }).catch(() => {}); });
  const byChar = (p: any) => (char ? (p.by_character ?? []).find((c: any) => c.character === char) : null);
  // won vs lost rows: the profile's (all characters) or one character's, from player_character spectra
  const wl = (a: any, pc: any) => !pc ? a.spectra_by_result
    : (pc.spectra ?? []).filter((s: any) => s.n).map((s: any) => ({ axis: s.axis, mean_win: s.mean_win, n_win: s.n_win ?? 0,
        mean_loss: s.mean_loss, n_loss: s.n_loss ?? 0, sd_all: s.sd_all }));
</script>

{#await data}<Loading />{:then [pr, ar]}
  {@const p = pr.data}
  {@const a = ar.data}
  {@const pc = byChar(p)}
  {@const ca = pc ? archetypeOf(a.timeline, pc.character) : null}
  {@const usual = ca ? { archetype: ca.archetype, n: ca.n, sets: pc.sets, confidence: ca.confidence, rate: ca.deviation_rate }
                     : { archetype: p.archetype, n: p.archetype_n, sets: p.sets, confidence: p.confidence, rate: p.deviation_rate }}
  {@const byResult = pc ? archetypeCounts(a.timeline, pc.character) : a.summary}
  {@const rows = wl(a, pc)}
  {@const lc = pc ?? (p.by_character ?? [])[0]}
  {@const line = lc?.profile_line}
  {@const paL = lc ? (p.player_archetypes ?? []).find((x: any) => x.character === lc.character) : null}
  <PlayerHeader {p} active="profile" />
  {#if (p.by_character ?? []).length > 1}
    <div class="filters sticky-filter"><label class="small" for="bp-char">Character</label>
      <select id="bp-char" bind:value={char}><option value="">All characters</option>{#each p.by_character as c}<option value={c.character}>{c.character} ({c.sets} sets)</option>{/each}</select></div>
  {/if}

  <div class="cols">
    <div class="col">
      <div class="card">
        <h3>Archetype by result{pc ? ` on ${pc.character}` : ''}</h3>
        {#if byResult.length}
          <table><thead><tr><th>Archetype</th><th class="n">Sets</th><th class="n">Won</th><th class="n">Lost</th></tr></thead>
            <tbody>{#each byResult as r}<tr><td>{r.archetype}{r.archetype === usual.archetype ? ' (usual)' : ''}</td><td class="n">{r.sets}</td><td class="n ok">{r.wins}</td><td class="n bad">{r.losses}</td></tr>{/each}</tbody></table>
          <p class="muted small">Usual archetype: {usual.archetype ?? 'unread'} ({usual.n} of {usual.sets} sets, {usual.confidence}); deviates from it in {usual.rate == null ? '—' : Math.round(usual.rate * 100) + '%'} of sets.</p>
        {:else}<p class="muted">No archetype reads{pc ? ` on ${pc.character}` : ''} yet.</p>{/if}
      </div>

      <div class="card">
        <h3>Spectra in won vs lost sets{pc ? ` on ${pc.character}` : ''}</h3>
        {#if rows.length}
          <div class="wrap"><table>
            <thead><tr><th>Axis</th><th class="n">Won (n)</th><th class="n">Lost (n)</th><th class="n">Diff.</th><th class="n">Spread</th></tr></thead>
            <tbody>{#each rows as s}
              {@const d = diff(s.mean_win, s.mean_loss)}
              <tr><td>{s.axis}</td><td class="n">{num(s.mean_win)} ({s.n_win})</td><td class="n">{num(s.mean_loss)} ({s.n_loss})</td>
                <td class="n" style:font-weight={d != null && s.sd_all != null && Math.abs(d) > s.sd_all ? 700 : 400}>{d == null ? '—' : (d > 0 ? '+' : '') + d}</td><td class="n muted">{s.sd_all == null ? '—' : '±' + num(s.sd_all)}</td></tr>
            {/each}</tbody></table></div>
          <p class="muted small">Bold: the won-vs-lost difference is bigger than their normal set-to-set spread. Unfinished sets count in neither column.</p>
        {:else}<p class="muted">No spectra{pc ? ` on ${pc.character}` : ''} yet.</p>{/if}
      </div>
    </div>

    <div class="col card">
      <h3>Traits{lc ? ` on ${lc.character}` : ''}</h3>
      <!-- 2026-12-17 (T-75): the archetype, then the 2-3 spectra furthest from the middle (10+ sets on the character), the style
           labels that held in most sets, and every score behind a fold (style labels from averaged scores were unstable) -->
      {#if line}
        <p class="trait-line">{#if paL}<strong>{paL.archetype}{paL.secondary ? ` / ${paL.secondary}` : ''}.</strong> {/if}{line.text}.</p>
        {#if line.labels?.length}
          <p class="small">{#each line.labels as l, i}{#if i}; {/if}<a class="lbl" href="/glossary#labels" title={l.pair ?? ''}>{l.label}</a> in {l.n} of {l.of} sets{/each}</p>
        {/if}
        <p class="muted small">From {line.sets} sets on {lc.character}: the spectra at least 0.75 from the middle, strongest first.{line.labels?.length ? ' A style label shows when it held in more than half of the sets.' : ' No style label held in more than half of the sets.'}</p>
      {:else}
        <p class="muted small">The trait line needs 10+ sets{lc ? ` on ${lc.character}` : ' on one character'}{pc ? '' : ' (it follows the character with the most games)'}.</p>
      {/if}
      <details class="all">
        <summary>All spectra{pc ? ` on ${pc.character}` : ''}</summary>
        {#each [(pc ? pc.spectra : p.spectra) ?? []] as sp}
          {#if sp.filter((x: any) => x.score != null).length >= 3}
            <SpectraCompare series={[{ name: p.name, values: Object.fromEntries(sp.map((x: any) => [x.axis, x.score ?? null])) }]} />
          {/if}
        {/each}
        {#each (pc ? pc.spectra : p.spectra) as s}<SpectrumBar {s} />{/each}
        <p class="muted small">Averages of the set scores, against the character's average. Space and Drive spending show on set pages only.</p>
      </details>
    </div>
  </div>
{:catch e}<Loading error={e} />{/await}

<style>
  .cols { display: grid; gap: var(--gap); grid-template-columns: repeat(auto-fit, minmax(380px, 1fr)); align-items: start; }
  .col { display: grid; gap: var(--gap); }
  .col.card { display: block; }
  .trait-line { font-size: var(--fs-lead, 1.05rem); margin: 4px 0 6px; }
  .lbl { color: inherit; font-weight: 600; text-decoration: underline dotted; text-decoration-color: var(--muted); text-underline-offset: 3px; }
  .all { margin-top: 12px; }
  .all summary { cursor: pointer; font-weight: 600; }
</style>
