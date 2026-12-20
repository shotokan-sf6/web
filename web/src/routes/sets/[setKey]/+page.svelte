<script lang="ts">
  // Set page, Summary tab: what decided the set, the story, players side by side (reads, numbers, spectra), the games,
  // the prediction and its grade, and every hit at the bottom. Gameplans and habits, and fixes and drills, are on their own tabs. A table of contents on the left jumps to each section.
  import { page } from '$app/stores';
  import { api } from '$lib/api';
  import { winnerFirst } from '$lib/format';
  import SpectrumBar from '$lib/components/SpectrumBar.svelte';
  import Loading from '$lib/components/Loading.svelte';
  import Term from '$lib/components/Term.svelte';
  import SetHeader from '$lib/components/SetHeader.svelte';
  import TocLayout from '$lib/components/TocLayout.svelte';
  import SpectraCompare from '$lib/components/SpectraCompare.svelte';
  import { counterNote } from '$lib/wording';
  import StyleLabels from '$lib/components/StyleLabels.svelte';
  import TsText from '$lib/components/TsText.svelte';
  import { ENDS } from '$lib/styleLabels';
  import { charLabel } from '$lib/setStats';

  let key = $derived($page.params.setKey);
  let data = $derived(api(`/sets/${key}`));
  const CATS = ['Neutral', 'Offense', 'Defense', 'Player reads / profile'];
  // spectra ends, in the site's axis order (publish/common.py; $lib/styleLabels; 2026-12-17: 14 kept visible + 2 internal, all shown on set pages)
  const AXES = Object.keys(ENDS);

  function kpis(d: any, pid: number) {
    const h = d.hits.filter((x: any) => x.attacker_id === pid), e = d.events.filter((x: any) => x.player_id === pid);
    return { 'Anti-airs': h.filter((x: any) => x.anti_air).length, 'Counter hits': h.filter((x: any) => x.hit_kind === 'counter hit').length,
      'Punish counters': h.filter((x: any) => x.hit_kind === 'punish counter').length, Burnouts: e.filter((x: any) => x.type === 'burnout').length,
      'Perfect parries': e.filter((x: any) => x.type === 'perfect parry').length };
  }
  function drive(d: any, pid: number) {
    const r = d.resources.filter((x: any) => x.player_id === pid), s = (k: string) => Math.round(r.reduce((a: number, x: any) => a + (x[k] || 0), 0) * 10) / 10;
    return { rounds: r.length, spent: s('drive_total'), cancels: s('drive_rush_cancel'), parry: s('drive_parry'), impact: s('drive_impact'), od: s('od_specials'),
      lost_block: s('loss_block'), lost_hit: s('loss_hit'), gained: Math.round((s('gain_hit') + s('gain_block') + s('parry_regain')) * 10) / 10 };
  }
  function share(d: any, victim: number, field: string) {
    const h = d.hits.filter((x: any) => x.victim_id === victim), tot = h.reduce((a: number, x: any) => a + (x.damage || 0), 0) || 1, m: Record<string, number> = {};
    for (const x of h) m[x[field] || 'unclear'] = (m[x[field] || 'unclear'] || 0) + (x.damage || 0);
    return Object.entries(m).map(([k, v]) => [k, Math.round((100 * v) / tot)] as [string, number]).sort((a, b) => b[1] - a[1]);
  }
  // "what happened" as bullet points: one per sentence (a sentence ends at . ! ? before a capital, digit or bracket)
  const bullets = (t?: string | null) => (t ?? '').split(/(?<=[.!?])\s+(?=[A-Z0-9(])/).map((x) => x.trim()).filter(Boolean);
  // the two or three facts that decided the set: the review's top story rows, else the graded prediction's "what happened"
  // story polarity -> the chip on "What decided it" (2026-12-09: stories say 'Worked well', not 'Strength'; 'Change' and 'Neutral' get no chip)
  const POL: Record<string, string> = { 'Worked well': 'Worked', Strength: 'Worked', 'To improve': 'Cost' };
  const decided = (d: any): { text: string; detail?: string; pol?: string }[] => {
    const rows = (d.docs.story ?? []).filter((x: any) => x.scope === 'set' && x.confidence !== 'Low').sort((a: any, b: any) => a.rank - b.rank);
    if (rows.length) return rows.slice(0, 3).map((x: any) => ({ text: x.headline, detail: x.try_this ? `Try this: ${x.try_this}` : undefined, pol: POL[x.polarity] }));
    // very short sentences ("Swept.") join the next one rather than standing as a fact of their own
    const out: string[] = [];
    for (const t of d.predictions.flatMap((p: any) => bullets(p.body.what_happened))) {
      if (out.length && out[out.length - 1].length < 25) out[out.length - 1] += ' ' + t; else out.push(t);
    }
    return out.slice(0, 3).map((t: string) => ({ text: t }));
  };
  const toc = (d: any): [string, string][] => [['top', 'Return to top'], ...(decided(d).length ? [['decided', 'What decided it'] as [string, string]] : []),
    ...(d.docs.story?.length ? [['story', 'Story of the set'] as [string, string]] : []), ['players', 'Players'],
    ...(d.docs.tournament?.length ? [['tournament', 'Tournament review'] as [string, string]] : []),
    ['games', 'Games'], ...(d.predictions.length ? [['prediction', 'Prediction'] as [string, string]] : []), ['hits', 'Every hit']];
  // round winners as one entry per round, for the pips
  const roundList = (g: any) => String(g.round_winners ?? '').split(/,\s*/).filter(Boolean);
  let hitFilter = $state('');
</script>

{#await data}<Loading />{:then r}
  {@const d = r.data}
  {@const names = Object.fromEntries(d.players.map((p: any) => [p.player_id, p.name]))}
  <SetHeader {d} active="summary" />
  <TocLayout items={toc(d)}>
  {@const facts = decided(d)}
  {#if facts.length}
    <h2 id="decided">What decided it</h2>
    <ol class="decided">{#each facts as f, i}<li><span class="n num" aria-hidden="true">{i + 1}</span><div>{#if f.pol}<span class="chip" class:ok={f.pol === 'Worked'} class:bad={f.pol === 'Cost'}>{f.pol === 'Worked' ? 'Strength' : 'Leak'}</span> {/if}{f.text}{#if f.detail}<span class="small muted next">{f.detail}</span>{/if}</div></li>{/each}</ol>
    <p class="small"><a href={`/sets/${d.summary.set_key}/fixes`}>What to practise from this set →</a></p>
  {/if}

  {#if d.docs.story?.length}
    <h2 id="story">Story of the set</h2>
    {@const setRows = d.docs.story.filter((x: any) => x.scope === 'set' && x.confidence !== 'Low')}
    <div class="grid">
      {#each [['Strengths', 'Worked well'], ['Leaks', 'To improve']] as [t, pol]}
        <div class="card"><h3>{t}</h3>{#each setRows.filter((x: any) => (x.polarity === 'Strength' ? 'Worked well' : x.polarity) === pol).sort((a: any, b: any) => a.rank - b.rank).slice(0, 3) as x}
          <div class="story small"><b>{x.headline}</b>{#if x.try_this}<span class="try" style="display:block">Try this: {x.try_this}</span>{/if}
            {#if x.detail || x.evidence}<details><summary>What happened</summary><p><TsText text={x.detail} /> {#if x.evidence}<span class="muted">(<TsText text={x.evidence} />)</span>{/if}</p></details>{/if}</div>{/each}</div>
      {/each}
    </div>
    <details><summary>All findings by category ({d.docs.story.length})</summary>
      {#each [...CATS, ...[...new Set(d.docs.story.map((x: any) => x.category))].filter((c: any) => c && !CATS.includes(c))] as c}{@const xs = d.docs.story.filter((x: any) => x.category === c)}{#if xs.length}<h3 style="margin-top:12px">{c}</h3>
        {#each xs as x}<p class="small"><span class="chip">{x.polarity}{x.change ? ` · ${x.change}` : ''}</span><b>{x.headline}</b> <TsText text={x.detail} /> <span class="muted">({x.scope === 'set' ? 'set' : x.scope}; <TsText text={x.evidence} />; {x.confidence})</span></p>{/each}{/if}{/each}
    </details>
  {/if}

  <h2 id="players">Players</h2>
  {@const ps = d.players}
  {@const ks = ps.map((p: any) => kpis(d, p.player_id))}
  {@const drs = ps.map((p: any) => drive(d, p.player_id))}
  <div class="wrap card" style="padding:0"><table class="cmp">
    <thead><tr><th scope="col">In this set</th>{#each ps as p, i}<th scope="col" class="n"><i class={`dot d${i}`} aria-hidden="true"></i><a class={`pn${i}`} href={`/players/${p.player_id}`}>{p.name}</a> <span class="muted">{charLabel(d, p.player_id)}</span></th>{/each}</tr></thead>
    <tbody>
      {#if ps.some((p: any) => p.read)}<tr><th scope="row"><Term t="set style">Set style</Term></th>{#each ps as p}<td class="n txt">{p.read?.archetype ?? '—'}</td>{/each}</tr>{/if}
      {#each Object.keys(ks[0] ?? {}) as l}<tr><th scope="row">{l}</th>{#each ks as k}<td class="n">{k[l]}</td>{/each}</tr>{/each}
      <tr><th scope="row">Drive spent (bars)</th>{#each drs as x}<td class="n">{x.spent}</td>{/each}</tr>
      <tr><th scope="row">… on Drive Rush cancels</th>{#each drs as x}<td class="n">{x.cancels}</td>{/each}</tr>
      <tr><th scope="row">… on parries</th>{#each drs as x}<td class="n">{x.parry}</td>{/each}</tr>
      <tr><th scope="row">… on Drive Impact / OD</th>{#each drs as x}<td class="n">{x.impact} / {x.od}</td>{/each}</tr>
      <tr><th scope="row">Drive lost blocking / getting hit</th>{#each drs as x}<td class="n">{x.lost_block} / {x.lost_hit}</td>{/each}</tr>
      <tr><th scope="row">Drive gained</th>{#each drs as x}<td class="n">{x.gained}</td>{/each}</tr>
      <tr><th scope="row">Damage taken, mostly from</th>{#each ps as p}<td class="n txt wraps">{#each share(d, p.player_id, 'situation').slice(0, 2) as [a, b], i}{#if i}{', '}{/if}<span class="nowrap">{a} <span class="num">{b}%</span></span>{/each}</td>{/each}</tr>
    </tbody></table></div>
  {#if ps.some((p: any) => p.read?.evidence || p.read?.counter_note)}
    <div class="grid" style="margin-top:var(--gap)">{#each ps as p}{#if p.read}
      <div class="card"><h3>{p.name}: {p.read.archetype}</h3><p class="small muted">{p.read.lean} · confidence {p.read.confidence}</p>
        {#if p.read.counter_note}<p class="small try">{counterNote(p.read.counter_note, p.name)}</p>{/if}
        {#if p.read.evidence}<details><summary class="small">What the read is based on</summary><p class="small">{p.read.evidence}</p></details>{/if}</div>{/if}{/each}</div>
  {/if}
  {#if ps.some((p: any) => p.spectra?.length)}
    <h3 style="margin-top:20px"><Term t="spectra">Spectra</Term> in this set</h3>
    <div class="grid">{#each ps as p}<div><span class="muted small">{p.name}</span><StyleLabels stored={p.style_labels} spectra={p.spectra} /></div>{/each}</div>
    <div class="card"><SpectraCompare top={5} series={ps.map((p: any) => ({ name: p.name, values: Object.fromEntries(AXES.map((a) => [a, p.spectra.find((x: any) => x.axis === a)?.score ?? null])) }))} />
      <details style="margin-top:10px"><summary>What each score is based on</summary>
        <div class="grid" style="margin-top:8px">{#each ps as p}
          <div><h3>{p.name}</h3>{#each AXES as a}{@const sp = p.spectra.find((x: any) => x.axis === a)}{#if sp}<SpectrumBar s={{ ...sp, left: ENDS[a][0], right: ENDS[a][1] }} />{/if}{/each}</div>
        {/each}</div>
      </details></div>
  {/if}
  {#each ps as p}
    {#if p.baseline?.length}
      {@const bl = p.baseline.filter((x: any) => x.baseline != null)}
      <details style="margin-top:8px"><summary>{p.name} vs their last {p.baseline[0].window_days} days ({bl.length ? `${bl[0].n_sets} earlier sets` : 'no earlier sets'})</summary>
        {#if bl.length}<div class="wrap"><table class="small"><thead><tr><th>Stat</th><th class="n">This set</th><th class="n">Usual</th><th class="n">Change</th></tr></thead><tbody>
          {#each bl as x}
            {@const pct = x.label.startsWith('Pressed') || x.label.startsWith('Held') || x.label.startsWith('Share')}
            {@const f = (v: number) => (pct ? `${Math.round(v * 100)}%` : Math.abs(v) >= 100 ? Math.round(v).toString() : v.toFixed(2))}
            <tr><td>{x.label}{x.metric.startsWith('spectrum') ? ' (raw)' : ''}</td><td class="n">{f(x.value)}</td><td class="n">{f(x.baseline)}</td>
              <td class="n">{x.delta > 0 ? '+' : ''}{f(x.delta)}{x.delta_score ? ` (${x.delta_score > 0 ? '+' : ''}${x.delta_score} on the 1-5 scale)` : ''}</td></tr>
          {/each}</tbody></table></div>{/if}</details>
    {/if}
  {/each}
  <p class="small"><a href={`/sets/${d.summary.set_key}/gameplans`}>Gameplans and habits ({ps.map((p: any) => `${p.name} ${p.habits.length}`).join(', ')}) →</a></p>

  {#if d.docs.tournament?.length}
    <h2 id="tournament">Tournament review</h2>
    {#each [...new Set(d.docs.tournament.map((x: any) => x.part))] as part}
      <h3 style="margin-top:12px">{part}</h3>
      <div class="grid">{#each d.docs.tournament.filter((x: any) => x.part === part) as x}<div class="card"><b>{x.title}</b>{#if x.verdict} <span class="chip">{x.verdict}</span>{/if}<p class="small">{x.body}</p>{#if x.evidence}<div class="muted small">{x.evidence}</div>{/if}</div>{/each}</div>
    {/each}
  {/if}

  <h2 id="games">Games</h2>
  {@const pi = Object.fromEntries(d.players.map((p: any, i: number) => [p.name, i]))}
  <p class="legend small muted">One mark per round, in order: {#each d.players as p, i}<span><i class={`dot d${i}`} aria-hidden="true"></i>{p.name}</span>{/each}</p>
  <div class="wrap card" style="padding:0"><table class="games">
    <thead><tr><th scope="col">Game</th><th scope="col">Won by</th><th scope="col">Rounds</th><th scope="col">What happened</th></tr></thead>
    <tbody>{#each d.games as g}
      {@const sg = (d.docs.story_games || []).find((x: any) => x.game_id === g.replay_id || x.game_no === g.game_no)}
      {@const rl = roundList(g)}
      <tr><td class="nowrap g"><b title={`Replay ${g.replay_id}`}>G{g.game_no}</b></td>
        <td class="nowrap">{names[g.winner_player_id] ?? '—'} <span class="muted">{winnerFirst(g.round_score)}</span></td>
        <td class="nowrap"><span class="pips" role="img" aria-label={rl.map((w: string, i: number) => `R${i + 1} ${w}`).join(', ')}>{#each rl as w, i}<i class={`dot d${pi[w] ?? 9}`} title={`R${i + 1}: ${w}`}></i>{/each}</span></td>
        <td class="small what">{#if sg}<TsText text={sg.summary} />{#if sg.turning_point}{' '}<b>Turning point:</b> <TsText text={sg.turning_point} />{/if}{:else}<span class="muted">—</span>{/if}</td></tr>
    {/each}</tbody></table></div>

  {#each d.predictions as p, i}
    <h2 id={i === 0 ? 'prediction' : undefined}>Prediction <span class="muted small">(written before the set was reviewed)</span></h2>
    <div class="card">
      <span class="chip" class:ok={p.correct === 1} class:bad={p.correct === 0}>{p.verdict}</span>
      <p><b>Predicted:</b> {p.predicted}<br /><b>Actual:</b> {p.actual}</p>
      {#if p.body.predicted_path}<p><b>Path:</b> {p.body.predicted_path}</p>{/if}
      {#if bullets(p.body.what_happened).length}<ul class="pts">{#each bullets(p.body.what_happened) as x}<li>{x}</li>{/each}</ul>{/if}
      {#if p.body.lessons}<p class="try"><b>Lessons:</b> {p.body.lessons}</p>{/if}
    </div>
  {/each}


  <h2 id="hits">Every hit</h2>
  <details><summary>{d.hits.length} hits</summary>
    <div class="filters"><select bind:value={hitFilter}><option value="">Both players</option>{#each d.players as p}<option value={String(p.player_id)}>{p.name}</option>{/each}</select></div>
    <div class="wrap"><table>
      <thead><tr><th>Game</th><th>Round</th><th class="n">@</th><th>Attacker</th><th class="n">Damage</th><th>Starter</th><th class="n">Hits</th><th>Kind</th><th>Situation</th><th>Victim was</th></tr></thead>
      <tbody>{#each d.hits.filter((h: any) => !hitFilter || String(h.attacker_id) === hitFilter) as h}
        <tr><td>{h.replay_id}</td><td>{h.round}</td><td class="n">{h.round_timer}</td><td>{names[h.attacker_id]}</td><td class="n">{h.damage}</td><td>{h.starter}</td>
          <td class="n">{h.hits_in_combo}</td><td>{h.hit_kind}{h.anti_air ? ' · AA' : ''}</td><td>{h.situation}</td><td>{h.lens ?? '—'}</td></tr>
      {/each}</tbody></table></div>
  </details>
  </TocLayout>
{:catch e}<Loading error={e} />{/await}

<style>
  .pts { margin: 6px 0 10px; padding-left: 1.2em; } .pts li { margin: 3px 0; }
  /* numbered lessons (DESIGN.md): big headband-red numerals, most important first */
  .decided { list-style: none; margin: 0 0 8px; padding: 0; font-size: var(--fs-lead); line-height: 1.5; }
  .decided li { display: grid; grid-template-columns: 2.2rem minmax(0, 1fr); gap: 4px; margin: 0 0 12px; max-width: 72ch; }
  .decided .n { color: var(--stamp); font-size: 1.6rem; font-weight: 700; line-height: 1; padding-top: 1px; }
  .decided .next { display: block; margin-top: 2px; }
  .dot { display: inline-block; width: 12px; height: 12px; border-radius: 50%; background: var(--chip-strong); vertical-align: -1px; margin-right: 6px; }
  .dot.d0 { background: var(--s1); }
  .dot.d1 { background: transparent; border: 2.5px solid var(--s2); }
  .pips { display: inline-flex; gap: 2px; }
  .pips .dot { margin-right: 0; }
  .legend { display: flex; flex-wrap: wrap; gap: 4px 14px; align-items: center; max-width: none; }
  .cmp th[scope=row] { font-weight: 500; color: var(--fg); white-space: normal; }
  .cmp thead th { color: var(--fg); font-weight: 600; }
  .cmp a.pn0 { color: var(--p1); } .cmp a.pn1 { color: var(--p2); }
  .cmp td.wraps { white-space: normal; }
  .cmp td.wraps span { display: inline-block; }
  /* phones: two player columns must fit 390px, so names stack over their character and cells tighten */
  @media (max-width: 700px) {
    .cmp { table-layout: fixed; width: 100%; }
    .cmp th, .cmp td { min-width: 0; padding: 6px 8px; font-size: var(--fs-small); }
    .cmp thead th .muted { display: block; }
    .cmp th[scope=row] { width: 42%; }
  }
  .games td { vertical-align: top; }
  /* story items (2026-12-09): headline and Try this first, the numbers behind a disclosure */
  .story { margin: 0 0 14px; }
  .story details { margin-top: 4px; }
  .story summary { cursor: pointer; color: var(--muted); width: fit-content; }
  .story details p { margin: 6px 0 0; }
  /* phones (2026-12-09): each game is a small card: game, winner and pips on one line, what happened below at full width */
  @media (max-width: 700px) {
    .games thead { display: none; }
    .games tr { display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 12px; padding: 10px 12px; border-bottom: 1px solid var(--line); }
    .games td { display: block; padding: 0; border: 0; }
    .games td.what { flex-basis: 100%; }
  }
</style>
