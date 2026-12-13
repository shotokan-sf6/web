<script lang="ts">
  // Set page, Neutral / Footsies tab: whiff punishing, jump-ins and anti-airs, space (corner time), the buttons that
  // won neutral, and damage taken by lens. Data: players[].stats and hits from GET /sets/{key}.
  import { page } from '$app/stores';
  import { api } from '$lib/api';
  import Loading from '$lib/components/Loading.svelte';
  import SetHeader from '$lib/components/SetHeader.svelte';
  import TocLayout from '$lib/components/TocLayout.svelte';
  import PairColumns from '$lib/components/PairColumns.svelte';
  import StackBar from '$lib/components/StackBar.svelte';
  import DamagePie from '$lib/components/DamagePie.svelte';
  import Bar from '$lib/components/Bar.svelte';
  import { st, rate, pct0, int, f1, damageBy, starters, scope, per, isThrow, pokeTable } from '$lib/setStats';
  import GameFilter from '$lib/components/GameFilter.svelte';

  let key = $derived($page.params.setKey);
  let data = $derived(api(`/sets/${key}`));
  let game = $derived($page.url.searchParams.get('game') ?? '');
  const TOC: [string, string][] = [['top', 'Return to top'], ['poke-use', 'Pokes'], ['lights', 'Lights in neutral'], ['cancellables', 'Cancellable normals'], ['pokes', 'Buttons that won neutral'], ['lenses', 'Damage taken by lens'],
    ['air', 'Jump-ins and anti-airs'], ['space', 'Space'], ['whiffs', 'Whiff punishing']];
  // seconds cornering the opponent (frames / 60); per game on All games
  const secs = (p: any) => { const f = st(p, 'cornering_frames'); return f == null ? null : f / 60; };
  const frac = (p: any, k: string) => { const t = st(p, 'active_frames'); return t ? (100 * (st(p, k) ?? 0)) / t : null; };
  // damage taken by lens: every lens as [lens, % of the damage the analyzer could place, raw damage], largest first
  const lensPie = (d: any, pid: number): [string, number, number][] => {
    const m = damageBy(d, pid, 'lens', 'taken'); delete m['unclear']; delete m['Unclear / super'];
    const xs = Object.entries(m).sort((x, y) => y[1] - x[1]), tot = xs.reduce((s, x) => s + x[1], 0);
    return tot ? xs.map(([k, v]) => [k, Math.round((1000 * v) / tot) / 10, v]) : [];
  };
  const n0 = (v: number | null) => Math.max(0, v ?? 0);
  // what happened to the jump-ins a player was free to answer (stopped includes the anti-airs)
  const AIR = ['Anti-aired', 'Parried or landing punished', 'Hit them', 'Blocked', 'Other (empty jump, whiff)'];
  const air = (c: any, p: any) => {
    const free = n0(c(st(p, 'jump_ins_free'))), aa = n0(c(st(p, 'jump_ins_anti_aired'))), stop = n0(c(st(p, 'jump_ins_stopped')));
    const hit = n0(c(st(p, 'jump_ins_hit'))), blk = n0(c(st(p, 'jump_ins_blocked')));
    return [aa, Math.max(0, stop - aa), hit, blk, Math.max(0, free - stop - hit - blk)];
  };
  const PC = ['var(--s1)', 'var(--s2)'];   // the two players' colours
</script>

{#await data}<Loading />{:then r}
  {@const d0 = r.data}
  {@const d = scope(d0, game)}
  {@const c = per(d)}
  {@const a = d.players[0]}
  {@const b = d.players[1]}
  {@const names = [`${a.name} (${a.character})`, `${b.name} (${b.character})`] as [string, string]}
  <SetHeader d={d0} active="neutral" />
  <TocLayout items={TOC} sticky>
  <GameFilter d={d0} />
  {#if d.game && !d.perGameStats}<p class="notice small">This set was reviewed before per-game stats were kept, so stat rows for one game are empty; hits, Drive and events still cover the game.</p>{/if}
  {#each [['poke-use', 'Pokes', 'poke', 'pokes', 'poke', 'pokes'], ['lights', 'Lights in neutral', 'light', 'neutral_lights', 'neutral_light', 'lights'], ['cancellables', 'Cancellable normals', 'cancellable', 'neutral_cancellables', 'neutral_cancellable', 'cancellable normals']] as [id, title, cls, den, pre, noun]}
  <h2 {id}>{title}</h2>
  {#if !(d.pokes ?? []).some((x: any) => (x.class ?? 'poke') === cls)}<p class="muted">No {noun} measured for this set.</p>
  {:else}
  <div class="stack">{#each d.players as p}
    {@const pt = pokeTable(d, p.player_id, cls)}
    <div class="card"><h3>{p.name} <span class="muted small">({p.character})</span></h3>
      <p class="small" style="margin-top:0">{d.k === 1 ? pt.n : f1(pt.n * d.k)} {noun}{d.game ? '' : ' a game'}, net {pt.per == null ? '-' : int(pt.per)} damage each</p>
      {#if pt.rows.length}
        <div class="wrap tw"><table class="small"><thead><tr><th>Button</th><th class="n sm-hide">Presses</th><th class="n">Range</th><th class="n">Hit</th><th class="n">Got hit</th><th class="n sm-hide">Whiff</th><th class="n">Net each</th><th class="sm-hide">Usual follow-up</th></tr></thead>
          <tbody>{#each pt.rows.slice(0, 10) as r}<tr><td>{r.move}</td><td class="n sm-hide">{d.k === 1 ? r.n : f1(r.n * d.k)}</td><td class="n">{r.sq.toFixed(2)} sq</td><td class="n">{pct0(r.hit)}</td><td class="n">{pct0(r.gotHit)}</td><td class="n sm-hide">{pct0(r.whiff)}</td><td class="n">{int(r.reward)}</td><td class="sm-hide">{r.follow}</td></tr>{/each}</tbody></table></div>
      {/if}
    </div>
  {/each}</div>
  <PairColumns {names} items={[
    { label: `${title} that hit`, a: rate(a, `${pre}_hits`, den), b: rate(b, `${pre}_hits`, den), fmt: pct0 },
    { label: `${title} that got hit`, a: rate(a, `${pre}_got_hit`, den), b: rate(b, `${pre}_got_hit`, den), fmt: pct0 },
    { label: `${title} that whiffed`, a: rate(a, `${pre}_whiffs`, den), b: rate(b, `${pre}_whiffs`, den), fmt: pct0 },
  ]} />
  {/if}
  {/each}
  <p class="muted small">Ground normals pressed in neutral while the opponent was free, outside an oki or pressure string (a blocked button the attacker could follow with a medium in reach opens pressure instead; see Offense / Defense), split three ways: <b>pokes</b> are mediums and heavies that can't be cancelled and are safe on block when spaced (sweeps and buttons at -10 or worse are left out), <b>lights</b> are every light normal, and <b>cancellable normals</b> are mediums and heavies that cancel into a special, super or Drive Rush (measured from the combos in the database, so a button rarely cancelled can be missed). Net each is the damage dealt minus taken in the 2 seconds after the press, so the combo off a hit and the opponent's whiff punish both count. A whiffed light at range is often a feint. Range in training-room squares. Definitions: <a href="https://github.com/shotokan-sf6/web/blob/main/docs/situations.md">situations</a>.</p>

  <h2 id="pokes">Buttons that won neutral</h2>
  <div class="grid">{#each d.players as p}
    {@const xs = starters(d, p.player_id, (h) => h.situation === 'neutral' && !isThrow(h))}
    {@const top = xs[0]?.[1] || 1}
    <div class="card"><h3>{p.name} <span class="muted small">({p.character})</span></h3>
      {#if xs.length}
        <table class="small"><thead><tr><th>Starter</th><th class="n">Hits</th><th class="n">Damage</th><th style="width:34%"><span class="sr">Chart</span></th></tr></thead>
          <tbody>{#each xs as [s, dmg, n]}<tr><td>{s}</td><td class="n">{d.k === 1 ? n : f1(n * d.k)}</td><td class="n">{int(dmg * d.k)}</td><td><Bar value={(100 * dmg) / top} title={`${s}: ${int(dmg)} damage in neutral from ${n} hit${n === 1 ? '' : 's'}`} /></td></tr>{/each}</tbody></table>
      {:else}<p class="muted small">No neutral hits.</p>{/if}
    </div>
  {/each}</div>
  <p class="muted small">Hits that started in neutral (nobody pressuring, knocked down or getting up), by the move that started them. Throws are left out here; see the Throws section of <a href={`/sets/${key}/offense#throws`}>Offense / Defense</a>.</p>

  <h2 id="lenses">Damage taken by lens</h2>
  <div class="stack">{#each d.players as p}
    {@const sl = lensPie(d, p.player_id)}
    <div><h3>{p.name} <span class="muted small">({p.character})</span></h3>
      {#if sl.length}<DamagePie slices={sl} games={d.game ? 1 : d.games.length} />{:else}<p class="muted small">No hits on {p.name} could be placed in this set.</p>{/if}
    </div>
  {/each}</div>

  <h2 id="air">Jump-ins and anti-airs</h2>
  {#if c(st(a, 'jump_ins')) == null && c(st(b, 'jump_ins')) == null}<p class="muted">This set was reviewed before jump-ins were measured.</p>
  {:else}
    <div class="card">
      <StackBar parts={AIR} fmt={f1} rows={[a, b].map((p: any) => ({ name: p.name, values: air(c, p) }))} />
      <p class="muted small" style="margin-bottom:0">What happened to the jump-ins each player faced while free to answer them ({d.game ? 'in this game' : 'per game'}). Jump-ins taken while busy (in their own move, blockstun, hitstun or a knockdown) aren't counted: {a.name} {f1(n0(c(st(a, 'jump_ins_busy'))))}, {b.name} {f1(n0(c(st(b, 'jump_ins_busy'))))}.</p>
    </div>
    <PairColumns {names} items={[
      { label: 'Anti-aired (when free)', a: rate(a, 'jump_ins_anti_aired', 'jump_ins_free'), b: rate(b, 'jump_ins_anti_aired', 'jump_ins_free'), fmt: pct0, note: 'anti-air, air-to-air or trade' },
      { label: 'Stopped (when free)', a: rate(a, 'jump_ins_stopped', 'jump_ins_free'), b: rate(b, 'jump_ins_stopped', 'jump_ins_free'), fmt: pct0, note: 'also parried or landing punished' },
      { label: 'Jump-ins faced', a: c(st(a, 'jump_ins')), b: c(st(b, 'jump_ins')), fmt: f1 },
      { label: 'Blocked, then opened up', a: c(st(a, 'jump_ins_blocked_opened')), b: c(st(b, 'jump_ins_blocked_opened')), fmt: f1, note: 'hit within 2 s' },
      { label: 'Anti-airs landed', a: c(st(a, 'anti_airs')), b: c(st(b, 'anti_airs')), fmt: f1 },
    ]} />
  {/if}

  <h2 id="space">Space</h2>
  {#if frac(a, 'cornering_frames') != null || frac(b, 'cornering_frames') != null}
    {@const ca = frac(a, 'cornering_frames') ?? 0}
    {@const cb = frac(b, 'cornering_frames') ?? 0}
    <div class="card sbwrap">
      <StackBar pct fmt={(v: number) => `${Math.round(v)}%`} parts={[`${a.name} cornering ${b.name}`, 'Nobody cornered', `${b.name} cornering ${a.name}`]}
                colors={[PC[0], 'var(--chip-strong)', PC[1]]} rows={[{ name: 'Live time', values: [ca, Math.max(0, 100 - ca - cb), cb] }]} />
    </div>
  {/if}
  <PairColumns {names} items={[
    { label: 'Time cornering the opponent', a: c(secs(a)), b: c(secs(b)), fmt: (v: number) => `${v.toFixed(1)} s`, note: d.game ? 'in this game' : 'per game' },
    { label: 'Cornered the opponent', a: c(st(b, 'cornered_entries')), b: c(st(a, 'cornered_entries')), fmt: f1, note: 'times' },
  ]} />

  <h2 id="whiffs">Whiff punishing</h2>
  {#if c(st(a, 'whiff_chances')) == null && c(st(b, 'whiff_chances')) == null}<p class="muted">This set was reviewed before whiff punishes were measured.</p>
  {:else}
    <div class="card">
      <StackBar parts={['Punished', 'Missed']} colors={['var(--ok)', 'var(--chip-strong)']} fmt={f1}
                rows={[a, b].map((p: any) => ({ name: p.name, values: [n0(c(st(p, 'whiff_punishes'))), Math.max(0, n0(c(st(p, 'whiff_chances'))) - n0(c(st(p, 'whiff_punishes'))))] }))} />
      <p class="muted small" style="margin-bottom:0">Reactable whiff-punish chances ({d.game ? 'in this game' : 'per game'}): the opponent whiffed with 15+ frames of recovery, in reach, while this player was free.</p>
    </div>
    <PairColumns {names} items={[
      { label: 'Reactable chances converted', a: rate(a, 'whiff_punishes', 'whiff_chances'), b: rate(b, 'whiff_punishes', 'whiff_chances'), fmt: pct0 },
      { label: 'Short whiffs (<15f) converted', a: rate(a, 'whiff_short_punishes', 'whiff_short_chances'), b: rate(b, 'whiff_short_punishes', 'whiff_short_chances'), fmt: pct0, note: 'spacing traps, pre-pressed buttons' },
      { label: 'Short whiffs in range', a: c(st(a, 'whiff_short_chances')), b: c(st(b, 'whiff_short_chances')), fmt: f1 },
    ]} />
    <p class="muted small">Reactable chances are whiffs a player could punish on reaction; short whiffs (under 15 frames) can only be punished with a spacing trap or a button already pressed.</p>
  {/if}
  </TocLayout>
{:catch e}<Loading error={e} />{/await}

<style>.stack { display: grid; gap: var(--gap); grid-template-columns: minmax(0, 1fr); }   /* minmax(0) lets wide tables scroll inside their card instead of stretching it (audit 2026-12-13) */ .stack h3 { margin-top: 8px; } .card + :global(.pc) { margin-top: 12px; } .sbwrap { margin-bottom: 12px; }
.tw { --wrap-bg: var(--panel); } .stack .card h3 { margin-top: 0; }
@media (max-width: 700px) { .tw :global(th), .tw :global(td) { padding-left: 7px; padding-right: 7px; } }
.sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }</style>
