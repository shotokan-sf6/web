<script lang="ts">
  // Set page, Neutral / Footsies tab: whiff punishing, jump-ins and anti-airs, space (corner time), the buttons that
  // won neutral, and damage taken by lens. Data: players[].stats and hits from GET /sets/{key}.
  import { page } from '$app/stores';
  import { api } from '$lib/api';
  import Loading from '$lib/components/Loading.svelte';
  import SetHeader from '$lib/components/SetHeader.svelte';
  import TocLayout from '$lib/components/TocLayout.svelte';
  import Versus from '$lib/components/Versus.svelte';
  import DamagePie from '$lib/components/DamagePie.svelte';
  import Bar from '$lib/components/Bar.svelte';
  import { st, rate, pct0, int, f1, damageBy, starters, scope, per, isThrow } from '$lib/setStats';
  import GameFilter from '$lib/components/GameFilter.svelte';

  let key = $derived($page.params.setKey);
  let data = $derived(api(`/sets/${key}`));
  let game = $derived($page.url.searchParams.get('game') ?? '');
  const TOC: [string, string][] = [['top', 'Return to top'], ['pokes', 'Buttons that won neutral'], ['lenses', 'Damage taken by lens'],
    ['air', 'Jump-ins and anti-airs'], ['space', 'Space'], ['whiffs', 'Whiff punishing']];
  // seconds cornering the opponent (frames / 60); per game on All games
  const secs = (p: any) => { const f = st(p, 'cornering_frames'); return f == null ? null : f / 60; };
  const frac = (p: any, k: string) => { const t = st(p, 'active_frames'); return t ? (100 * (st(p, k) ?? 0)) / t : null; };
  // damage taken by lens as pie slices: top 5 plus Other, as % of the hits the analyzer could place
  const lensPie = (d: any, pid: number): [string, number][] => {
    const m = damageBy(d, pid, 'lens', 'taken'); delete m['unclear']; delete m['Unclear / super'];
    const xs = Object.entries(m).sort((x, y) => y[1] - x[1]), tot = xs.reduce((s, x) => s + x[1], 0);
    if (!tot) return [];
    const top: [string, number][] = xs.slice(0, 5).map(([k, v]) => [k, Math.round((1000 * v) / tot) / 10]);
    const rest = Math.round((100 - top.reduce((s, x) => s + x[1], 0)) * 10) / 10;
    return xs.length > 5 && rest > 0 ? [...top, ['Other', rest]] : top;
  };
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
  <div class="grid">{#each d.players as p}
    {@const sl = lensPie(d, p.player_id)}
    <div><h3>{p.name} <span class="muted small">({p.character})</span></h3>
      {#if sl.length}<DamagePie slices={sl} />{:else}<p class="muted small">No hits on {p.name} could be placed in this set.</p>{/if}
    </div>
  {/each}</div>

  <h2 id="air">Jump-ins and anti-airs</h2>
  {#if c(st(a, 'jump_ins')) == null && c(st(b, 'jump_ins')) == null}<p class="muted">This set was reviewed before jump-ins were measured.</p>
  {:else}
    <Versus {names} rows={[
      { label: 'Jump-ins faced', a: c(st(a, 'jump_ins')), b: c(st(b, 'jump_ins')) },
      { label: 'Free to anti-air', a: c(st(a, 'jump_ins_free')), b: c(st(b, 'jump_ins_free')), note: 'not in their own move, blockstun, hitstun or a knockdown' },
      { label: 'Anti-aired (when free)', a: rate(a, 'jump_ins_anti_aired', 'jump_ins_free'), b: rate(b, 'jump_ins_anti_aired', 'jump_ins_free'), fmt: pct0, note: 'anti-air, air-to-air or trade' },
      { label: 'Stopped (when free)', a: rate(a, 'jump_ins_stopped', 'jump_ins_free'), b: rate(b, 'jump_ins_stopped', 'jump_ins_free'), fmt: pct0, note: 'also parried or landing punished' },
      { label: 'Jump-ins that hit while free', a: c(st(a, 'jump_ins_hit')), b: c(st(b, 'jump_ins_hit')) },
      { label: 'Jump-ins blocked while free', a: c(st(a, 'jump_ins_blocked')), b: c(st(b, 'jump_ins_blocked')), note: 'gives the jumper their offense' },
      { label: '… of those, opened up', a: c(st(a, 'jump_ins_blocked_opened')), b: c(st(b, 'jump_ins_blocked_opened')), note: 'hit within 2 s' },
      { label: 'Jump-ins taken while busy', a: c(st(a, 'jump_ins_busy')), b: c(st(b, 'jump_ins_busy')), note: 'not counted against the anti-air rate' },
      { label: 'Anti-airs landed', a: c(st(a, 'anti_airs')), b: c(st(b, 'anti_airs')) },
    ]} />
  {/if}

  <h2 id="space">Space</h2>
  <Versus {names} rows={[
    { label: 'Time cornering the opponent', a: frac(a, 'cornering_frames'), b: frac(b, 'cornering_frames'), fmt: pct0, note: 'of live time' },
    { label: 'Time cornering the opponent (seconds)', a: c(secs(a)), b: c(secs(b)), fmt: (v: number) => `${v.toFixed(1)} s`, note: d.game ? 'seconds in this game' : 'seconds per game' },
    { label: 'Cornered the opponent', a: c(st(b, 'cornered_entries')), b: c(st(a, 'cornered_entries')), note: 'times' },
  ]} />

  <h2 id="whiffs">Whiff punishing</h2>
  {#if c(st(a, 'whiff_chances')) == null && c(st(b, 'whiff_chances')) == null}<p class="muted">This set was reviewed before whiff punishes were measured.</p>
  {:else}
    <Versus {names} rows={[
      { label: 'Reactable whiff-punish chances', a: c(st(a, 'whiff_chances')), b: c(st(b, 'whiff_chances')), note: 'the opponent whiffed with 15+ frames of recovery, in reach, while this player was free' },
      { label: 'Reactable chances converted', a: c(st(a, 'whiff_punishes')), b: c(st(b, 'whiff_punishes')) },
      { label: 'Reactable conversion rate', a: rate(a, 'whiff_punishes', 'whiff_chances'), b: rate(b, 'whiff_punishes', 'whiff_chances'), fmt: pct0 },
      { label: 'Opponent whiffs (<15f recovery)', a: c(st(a, 'whiff_short_chances')), b: c(st(b, 'whiff_short_chances')), note: "too quick to react to reliably, but in range of this player's normals" },
      { label: '<15f whiffs converted', a: rate(a, 'whiff_short_punishes', 'whiff_short_chances'), b: rate(b, 'whiff_short_punishes', 'whiff_short_chances'), fmt: pct0, note: 'spacing traps and pre-pressed buttons' },
    ]} />
    <p class="muted small">Reactable chances are whiffs a player could punish on reaction; short whiffs (under 15 frames) can only be punished with a spacing trap or a button already pressed.</p>
  {/if}
  </TocLayout>
{:catch e}<Loading error={e} />{/await}

<style>.sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }</style>
