<script lang="ts">
  // Archetypes: general notes (web/src/lib/archetypeNotes.ts) plus live tables from GET /analysis/archetypes?band=.
  import { api } from '$lib/api';
  import { num } from '$lib/format';
  import Loading from '$lib/components/Loading.svelte';
  import TocLayout from '$lib/components/TocLayout.svelte';
  import Bar from '$lib/components/Bar.svelte';
  import BandFilter from '$lib/components/BandFilter.svelte';
  import ContextFilter from '$lib/components/ContextFilter.svelte';
  import { ARCH_NOTES, ARCH_GENERAL, ARCH_NOTES_AS_OF, PLAYER_ARCH_NOTES, PLAYER_ARCH_AS_OF } from '$lib/archetypeNotes';

  let band = $state('all');
  let context = $state('ranked');
  let data = $derived(api('/analysis/archetypes', { band: band === 'all' ? undefined : band, context }));
  const MAIN = ['Aggressive', 'Balanced', 'Defensive', 'Fundamentalist'];
  const cell = (m: any[], a: string, b: string) => m.find((x) => x.archetype === a && x.opp_archetype === b);
  const TOC: [string, string][] = [['top', 'Return to top'], ['players', 'Player archetypes'], ['who', 'Who is which'], ['four', 'Set styles'], ['by-mr', 'By MR'],
    ['head-to-head', 'Head to head'], ['spectra', 'Spectra by set style']];
  // fixed colour per set style (categorical slots 1-4, validated as adjacent pairs, light and dark), for the spectra dots
  const ARCH_C: Record<string, string> = { Aggressive: 'var(--am-1)', Balanced: 'var(--am-2)', Defensive: 'var(--am-3)', Fundamentalist: 'var(--am-4)' };
  const players = api('/analysis/archetypes', { context: 'all' });   // player archetypes don't follow the set filters
  // head to head heat: green above 50%, red below, stronger further from 50 (5+ sets only)
  const heat = (c: any) => (!c || c.sets < 5 || c.win_pct == null ? 'transparent'
    : `color-mix(in srgb, var(${c.win_pct >= 50 ? '--ok' : '--bad'}) ${Math.round(Math.min(1, Math.abs(c.win_pct - 50) / 30) * 38)}%, transparent)`);
  const sx = (v: number) => 8 + ((v - 1) / 4) * 164;   // spectrum 1-5 on a 180px strip
</script>

<h1 id="top">Archetypes</h1>
<TocLayout items={TOC}>
<p class="muted">Two kinds of label. A <b>player archetype</b> describes a player on one character, from all their sets on it (10 or more). A <b>set style</b> describes how someone played one set, and it moves from set to set. What each looks like, how to play against it, and how each does.</p>

<h2 id="players">Player archetypes</h2>
<details class="method small"><summary>How a player archetype is worked out</summary><p class="muted">As of {PLAYER_ARCH_AS_OF}. Each behaviour is compared with that character's own average and with players in a broad MR group (below 1600, 1600-1799, 1800-1999, 2000+: wider than the site's MR bands, so each group has enough sets), so a Cammy isn't Rushdown just for being Cammy and a low-MR player isn't a Maniac for doing what most players at that level do (fireball volume is the one exception, since zoning is partly the kit). The archetype whose signature fits best wins; if none stands out the player is Balanced. Players often sit between two styles, so each label is checked across 100 resamples of the player's sets: "A / B" means B won at least a fifth of them. A Full review can overrule the numbers (Reviewer's call).</p></details>
<div class="grid">{#each PLAYER_ARCH_NOTES as n}
  <div class="card"><h3>{n.archetype}</h3><p>{n.looks}</p><p class="small"><b>Playing against it:</b> {n.beat}</p></div>
{/each}</div>

{#await players}<Loading />{:then pr}
  {@const pa = pr.data.player_archetypes ?? []}
  <h2 id="who">Who is which</h2>
  {#if !pa.length}<div class="notice">No player archetypes in this snapshot yet.</div>{:else}
  <div class="wrap card" style="padding:0"><table>
    <thead><tr><th>Archetype</th><th class="n">Players</th><th class="n">Sets</th><th class="n">Sets won</th><th>Players (character, sets)</th></tr></thead>
    <tbody>{#each pa as a}
      <tr><td>{a.archetype}</td><td class="n">{a.pools}</td><td class="n">{a.sets}</td><td class="n">{a.win_pct == null ? '—' : `${a.win_pct}% (${a.won} of ${a.decided})`}</td>
        <td class="small">{#each a.players as p, i}{i ? ', ' : ''}<a href={`/players/${p.player_id}`}>{p.name}</a> {p.secondary ? ` / ${p.secondary}` : ''} ({p.character}, {p.sets}){#if p.override_reason}<span class="muted" title={`Reviewer's call: ${p.override_reason}`}> * computed {p.computed}</span>{/if}{/each}{#if !a.players.length}<span class="muted">none yet</span>{/if}</td></tr>
    {/each}</tbody></table></div>
  <p class="muted small">Players with 10+ sets on a character, every set type; a player shown as "A / B" is listed under A. * = reviewer's call, with the archetype the numbers gave. Win rates lean on who happens to have many sets; read them as hints.</p>
  {/if}
{:catch e}<Loading error={e} />{/await}

<h2 id="four">Set styles</h2>
<p class="muted small">Every reviewed set reads each player as one of four set styles. Fundamentalist is a set style; Footsies Enjoyer is the player archetype. Notes as of {ARCH_NOTES_AS_OF}, from ranked sets in all MR bands. The tables below follow the set and MR filters.</p>
<div class="grid">{#each ARCH_NOTES as n}
  {@const sents = n.body.split(/(?<=\.)\s+(?=[A-Z0-9])/)}
  {@const words = sents.filter((x) => !/\d/.test(x))}
  {@const nums = sents.filter((x) => /\d/.test(x))}
  <!-- 2026-12-09: what the style does stays in view; the counts and rates fold into "The numbers" (like Stats by MR band) -->
  <div class="card"><h3>{n.archetype}</h3>{#if words.length}<p>{words.join(' ')}</p>{/if}<p class="small"><b>Why players lean this way:</b> {n.why}</p>
    {#if nums.length}<details><summary class="small">The numbers</summary><p class="small">{nums.join(' ')}</p></details>{/if}</div>
{/each}</div>
<ul class="small" style="margin-top:12px">{#each ARCH_GENERAL as g}<li>{g}</li>{/each}</ul>

{#await data}<Loading />{:then r}
  {@const d = r.data}
  <h2 id="by-mr">By MR</h2>
  <ContextFilter bind:value={context} />
  <BandFilter bands={r.bands} bind:value={band} />
  <p class="muted small">{d.player_sets} player-sets with a set style{band === 'all' ? '' : ' in this band'}.</p>

  <div class="wrap card" style="padding:0"><table>
    <thead><tr><th>Set style</th><th class="n">Share</th><th style="width:12%"><span class="sr">Share chart</span></th><th class="n">Player-sets</th><th class="n">Players</th><th class="n">Sets won</th><th style="width:12%"><span class="sr">Win rate chart</span></th><th>Most common characters</th><th>Most common leans</th></tr></thead>
    <tbody>{#each d.summary as s}
      <tr><td>{s.archetype}</td><td class="n">{s.share_pct == null ? '—' : s.share_pct + '%'}</td>
        <td><Bar value={s.share_pct} title={`${s.share_pct ?? 0}% of player-sets read as ${s.archetype}`} /></td><td class="n">{s.player_sets}</td><td class="n">{s.players}</td>
        <td class="n">{s.win_pct == null ? '—' : `${s.win_pct}% (${s.won} of ${s.decided})`}</td>
        <td><Bar value={s.win_pct} mid={50} title={`Set win rate ${s.win_pct ?? '—'}% (line: 50%)`} /></td>
        <td class="small">{s.top_characters.map((c: any) => `${c.character} ${c.n}`).join(', ') || '—'}</td>
        <td class="small">{s.top_leans.slice(0, 3).map((l: any) => `${l.lean} (${l.n})`).join('; ') || '—'}</td></tr>
    {/each}</tbody></table></div>

  <h2 id="head-to-head">Head to head</h2>
  <div class="wrap card" style="padding:0"><table>
    <thead><tr><th>Row vs column</th>{#each MAIN as b}<th class="n">{b}</th>{/each}</tr></thead>
    <tbody>{#each MAIN as a}
      <tr><td>{a}</td>{#each MAIN as b}{@const c = cell(d.matrix, a, b)}
        <td class="n" class:dim={!c || c.sets < 5} style:background={heat(c)} title={c ? `${a} won ${c.won} of ${c.sets} sets against ${b}` : 'no sets'}>{c ? `${c.win_pct}% (${c.won}/${c.sets})` : '—'}</td>{/each}</tr>
    {/each}</tbody></table></div>
  <p class="muted small">Set win rate of the row archetype against the column archetype; green above 50%, red below, stronger the further from 50%. The MR filter applies to the row player. Dimmed and unshaded: fewer than 5 sets.</p>

  <h2 id="spectra">Spectra by set style (1-5)</h2>
  <div class="legend small am">{#each d.summary as s}<span><span class="key" style:background={ARCH_C[s.archetype] ?? 'var(--muted)'}></span>{s.archetype}</span>{/each}</div>
  <div class="wrap card am" style="padding:0"><table>
    <thead><tr><th>Spectrum</th>{#each d.summary as s}<th class="n">{s.archetype}</th>{/each}<th>1 · · · 5</th></tr></thead>
    <tbody>{#each d.summary[0].spectra as ax, i}
      <tr><td>{ax.axis} <span class="muted small">(high = {ax.high_end})</span></td>
        {#each d.summary as s}{@const x = s.spectra[i]}<td class="n" class:dim={!x.n || x.n < 5}>{x.mean == null ? '—' : num(x.mean, 2)}</td>{/each}
        <td><svg viewBox="0 0 180 18" width="180" height="18" role="img" aria-label={`${ax.axis}: ${d.summary.map((s: any) => `${s.archetype} ${s.spectra[i].mean == null ? 'no data' : num(s.spectra[i].mean, 2)}`).join(', ')}`}>
          <line x1="8" x2="172" y1="9" y2="9" stroke="var(--line)" stroke-width="2" /><line x1={sx(3)} x2={sx(3)} y1="3" y2="15" stroke="var(--muted)" stroke-width="1" />
          {#each d.summary as s}{@const x = s.spectra[i]}{#if x.mean != null}
            <circle cx={sx(x.mean)} cy="9" r="5" fill={ARCH_C[s.archetype] ?? 'var(--muted)'} stroke="var(--panel)" stroke-width="2" opacity={!x.n || x.n < 5 ? 0.45 : 1}><title>{s.archetype}: {num(x.mean, 2)}</title></circle>
          {/if}{/each}
        </svg></td></tr>
    {/each}</tbody></table></div>
{:catch e}<Loading error={e} />{/await}
</TocLayout>

<style>
  .method { margin: 4px 0 12px; } .method summary { cursor: pointer; color: var(--muted); }
  .dim { opacity: .5; }
  .sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }
  .am { --am-1: var(--c1); --am-2: var(--c2); --am-3: var(--c3); --am-4: var(--c4); }
  .legend { display: flex; flex-wrap: wrap; gap: 14px; margin: 4px 0 8px; }
  .key { display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 6px; vertical-align: -1px; }
  svg { display: block; }
</style>
