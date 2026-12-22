<script lang="ts">
  // Set page, Offense / Defense tab: how each player dealt damage (by situation), throws and counter hits, punishes;
  // then defense: what they did after blocking and on wake-up, throw techs and parries, and damage taken by situation.
  // Data: players[].stats, hits and events from GET /sets/{key}.
  import { page } from '$app/stores';
  import { api } from '$lib/api';
  import Loading from '$lib/components/Loading.svelte';
  import Term from '$lib/components/Term.svelte';
  import SetHeader from '$lib/components/SetHeader.svelte';
  import TocLayout from '$lib/components/TocLayout.svelte';
  import PairColumns from '$lib/components/PairColumns.svelte';
  import StackBar from '$lib/components/StackBar.svelte';
  import { st, rate, pct0, int, f1, damageBy, eventCount, scope, per, isThrow, stringSummary } from '$lib/setStats';
  import GameFilter from '$lib/components/GameFilter.svelte';

  let key = $derived($page.params.setKey);
  let data = $derived(api(`/sets/${key}`));
  let game = $derived($page.url.searchParams.get('game') ?? '');
  const TOC: [string, string][] = [['top', 'Return to top'], ['dealt', 'Damage dealt'], ['offense', 'Offense'], ['strings', 'Pressure and oki strings'], ['structure', 'Structure and conditioning'], ['throws', 'Throws'], ['lethals', 'Lethals'], ['punish', 'Punishes'],
    ['after-block', 'After blocking'], ['wake-up', 'On wake-up'], ['defense', 'Defense']];
  const SIT = ['neutral', 'pressure', 'oki', 'punish', 'defense'];
  const SIT_L = ['Neutral', 'Pressure', 'Oki', 'Punish', 'Defense', 'Other'];
  const sitValues = (d: any, pid: number, side: 'dealt' | 'taken') => {
    const m = damageBy(d, pid, 'situation', side), known = SIT.map((k) => m[k] || 0);
    const tot = Object.values(m).reduce((s, v) => s + v, 0);
    return [...known, Math.max(0, tot - known.reduce((s, v) => s + v, 0))];
  };
  // after blocking / on wake-up: the first thing they did, as shares of the situations seen
  const OPT = ['attack', 'hold', 'jump', 'parry'];
  const OPT_L = ['Attacked', 'Held block', 'Jumped', 'Parried', 'Other'];
  // lethal check (tools: lethal_check.py): combos where a library route would have killed
  const lethals = (d: any): any[] => d.lethal_chances ?? [];
  const missedLethals = (d: any) => lethals(d).filter((x: any) => !x.converted);
  // structure and conditioning (tools shared_core_structure.py, 2026-12-13): the first third of a set's strings vs the last third
  // (6+ strings of that kind), and the second half after 2+ oki throws landed in the first half. Set-level counters only.
  const SC: [string, string, string][] = [['Pressure: shimmies', 'p', 'shimmy'], ['Pressure: throws inside strings', 'p', 'throw'], ['Pressure: strings that landed', 'p', 'landed'],
    ['Oki: opened with a throw', 'o', 'throw'], ['Oki: shimmies', 'o', 'shimmy'], ['Oki: strings that landed', 'o', 'landed']];
  const scPct = (p: any, t: string, ph: string, s: string) => { const n = st(p, `sc_${t}_${ph}_n`); return n ? (100 * (st(p, `sc_${t}_${ph}_${s}`) ?? 0)) / n : null; };
  const scCell = (p: any, t: string, s: string) => { const e = scPct(p, t, 'early', s), l = scPct(p, t, 'late', s); return e == null || l == null ? '–' : `${pct0(e)} → ${pct0(l)}`; };
  const scCond = (p: any) => { for (const [c, l] of [['cond', '2+ oki throws landed in the first half'], ['nocond', 'no oki throw landed in the first half']]) { const n = st(p, `sc_${c}_n`); if (n) return `${l}: second-half oki landed ${pct0((100 * (st(p, `sc_${c}_landed`) ?? 0)) / n)}, ${int((st(p, `sc_${c}_damage`) ?? 0) / n)} damage a string (${n} strings)`; } return '1 oki throw landed in the first half, or too few oki strings'; };
  const adv = (v: number) => (v > 0 ? `+${v}` : `${v}`);
  const playerName = (d: any, id: number) => d.players.find((p: any) => p.player_id === id)?.name ?? '?';
  const gameNo = (d0: any, rid: string) => d0.games.find((g: any) => g.replay_id === rid)?.game_no;
  // throws (2026-12-04): landed throws and command grabs from hits; normal throw attempts and what came of them from press outcomes
  const CAUGHT = new Set(['got clean hit', 'got counter hit', 'got punish counter', 'got reversal', 'got throw', 'whiff punished', 'got hit after']);
  const throwStats = (d: any, pid: number) => {
    const mine = d.hits.filter((h: any) => isThrow(h) && h.attacker_id === pid), taken = d.hits.filter((h: any) => isThrow(h) && h.victim_id === pid);
    const dealt = d.hits.filter((h: any) => h.attacker_id === pid).reduce((s: number, h: any) => s + (h.damage || 0), 0);
    const gotHit = d.hits.filter((h: any) => h.victim_id === pid).reduce((s: number, h: any) => s + (h.damage || 0), 0);
    const att = (d.throw_attempts ?? []).filter((x: any) => x.player_id === pid);
    const caught = att.filter((x: any) => CAUGHT.has(x.outcome));
    const sum = (xs: any[]) => xs.reduce((s: number, h: any) => s + (h.damage || 0), 0);
    const dmg = sum(mine), lost = -caught.reduce((s: number, x: any) => s + (x.damage || 0), 0);
    // landed = the attempt is followed by that player's throw hit within 2 s of round timer (2026-12-09): the press outcome
    // "throw" alone also covers teched throws (0 damage), which made "landed" bigger than the throws actually landed
    const landedAtt = att.filter((x: any) => x.outcome === 'throw' && mine.some((h: any) => h.replay_id === x.replay_id && h.round === x.round && h.round_timer <= x.round_timer && x.round_timer - h.round_timer <= 2));
    const landedN = landedAtt.length;
    return { landedN, caughtN: caught.length, landed: mine.length, dmg, share: dealt ? (100 * dmg) / dealt : null, per: mine.length ? dmg / mine.length : null,
             attempts: att.length || null, landedPct: att.length ? (100 * landedN) / att.length : null,
             caughtPct: att.length ? (100 * caught.length) / att.length : null, lost, net: att.length ? (dmg - lost) / att.length : null,
             takenN: taken.length, takenDmg: sum(taken), takenShare: gotHit ? (100 * sum(taken)) / gotHit : null };
  };
  const n0 = (v: number | null) => Math.max(0, v ?? 0);
  // [done, not done] out of a number of chances, for a stacked bar
  // converted / missed confirm / wrong route (lethal_check.py miss kinds, 2026-12-08); older snapshots: all misses as wrong route
  const lethalSplit = (c: any, p: any) => { const n = n0(c(st(p, 'lethal_chances'))), k = n0(c(st(p, 'lethals_converted'))), mc = n0(c(st(p, 'lethal_missed_confirm'))); return [k, mc, Math.max(0, n - k - mc)]; };
  const split2 = (c: any, p: any, done: string, of: string) => { const n = n0(c(st(p, of))), k = n0(c(st(p, done))); return [k, Math.max(0, n - k)]; };
  const optValues = (p: any, pre: string) => {
    const n = st(p, `${pre}_n`) ?? 0, xs = OPT.map((k) => st(p, `${pre}_${k}`) ?? 0);
    return [...xs, Math.max(0, n - xs.reduce((s, v) => s + v, 0))];
  };
</script>

{#await data}<Loading />{:then r}
  {@const d0 = r.data}
  {@const d = scope(d0, game)}
  {@const c = per(d)}
  {@const a = d.players[0]}
  {@const b = d.players[1]}
  {@const names = [`${a.name} (${a.character})`, `${b.name} (${b.character})`] as [string, string]}
  <SetHeader d={d0} active="offense" />
  <TocLayout items={TOC} sticky>
  <GameFilter d={d0} />
  {#if d.game && !d.perGameStats}<p class="notice small">This set was reviewed before per-game stats were kept, so stat rows for one game are empty; hits, Drive and events still cover the game.</p>{/if}
  <h2 id="dealt">Damage dealt, by situation</h2>
  <div class="card">
    <StackBar parts={SIT_L} fmt={int} rows={d.players.map((p: any) => ({ name: p.name, values: sitValues(d, p.player_id, 'dealt').map((v) => v * d.k) }))} />
    <p class="muted small" style="margin-bottom:0">Where each player's damage came from: neutral, their pressure, oki after a knockdown, punishes, or while defending (reversals and counter-pokes).</p>
  </div>

  <div class="full">
    <div>
      <h2 id="offense">Offense</h2>
      <PairColumns {names} items={[
        { label: 'Counter hits', a: c(st(a, 'counter_hits')), b: c(st(b, 'counter_hits')), fmt: f1 },
        { label: 'Punish counters', a: c(st(a, 'punish_counters')), b: c(st(b, 'punish_counters')), fmt: f1 },
        { label: 'Pressure Drive Rush cancels', a: c(st(a, 'pressure_drive_rush_cancel')), b: c(st(b, 'pressure_drive_rush_cancel')), fmt: f1 },
        { label: 'Damage dealt', a: c(st(a, 'damage_dealt')), b: c(st(b, 'damage_dealt')), fmt: int },
      ]} />
      <h3 style="margin-top:16px">Lethal chances</h3>
      <div class="card">
        <StackBar parts={['Converted', 'Missed confirm', 'Wrong route']} colors={['var(--ok)', 'var(--c2)', 'var(--c3)']} fmt={f1} unit={d.game ? ' chances' : ' chances a game'}
                  rows={[a, b].map((p: any) => ({ name: `${p.name}${rate(p, 'lethals_converted', 'lethal_chances') != null ? ` · ${pct0(rate(p, 'lethals_converted', 'lethal_chances')!)}` : ''}`, values: lethalSplit(c, p) }))} />
        <p class="muted small" style="margin-bottom:0">A lethal chance is a combo where a route this character has landed would have killed, with the Drive, super, position and range at the first hit. A <Term t="missed confirm">missed confirm</Term> is one button that hit with nothing after it (a lone light, 2MK, fireball or Drive Impact doesn't count: those can't be confirmed); a <Term t="wrong route">wrong route</Term> is a combo that took a route that didn't kill.</p>
      </div>
    </div>
    <div>
      <h2 id="punish">Punishes</h2>
      <div class="card">
        <StackBar parts={['Punished', 'Not punished']} colors={['var(--ok)', 'var(--chip-strong)']} fmt={f1}
                  rows={[a, b].flatMap((p: any) => [['close', 'block punishes']].map(([k, l]) => ({ name: `${p.name}, ${l}${rate(p, `punishes_landed_${k}`, `punish_windows_${k}`) != null ? ` · ${pct0(rate(p, `punishes_landed_${k}`, `punish_windows_${k}`)!)}` : ''}`, values: split2(c, p, `punishes_landed_${k}`, `punish_windows_${k}`) })))} />
        <p class="muted small" style="margin-bottom:0"><Term t="block punish">Block punishes</Term>: a blocked unsafe move (-5 or worse) at close range, {d.game ? 'in this game' : 'per game'}, and how many each player punished.</p>
      </div>
    </div>
  </div>

  <h2 id="strings">Pressure and oki strings</h2>
  {#if !(d.pressure_strings ?? []).length && !(d.oki_strings ?? []).length}<p class="muted">No strings measured for this set yet.</p>
  {:else}
  {#each [['pressure_strings', 'Pressure', 'a blocked button with a medium in reach, while the opponent was free'], ['oki_strings', 'Oki', 'the opponent waking up from a knockdown']] as [tbl, lab, start]}
    {@const sa = stringSummary(d[tbl], a.player_id)}
    {@const sb = stringSummary(d[tbl], b.player_id)}
    <h3 style="margin-top:16px">{lab}</h3>
    <PairColumns {names} items={[
      { label: `${lab} strings`, a: c(sa.n), b: c(sb.n), fmt: f1 },
      { label: 'Follow-ups that frame trap or stay in blockstun', a: sa.ftPct, b: sb.ftPct, fmt: pct0, note: 'beat a 4f button' },
      { label: 'Follow-ups with a gap', a: sa.gapPct, b: sb.gapPct, fmt: pct0, note: 'a 4f button wins' },
      { label: 'Follow-up throws', a: c(sa.throws), b: c(sb.throws), fmt: f1 },
      { label: 'Strings that landed', a: sa.landedPct, b: sb.landedPct, fmt: pct0, note: 'strike or throw, or a hit right after the shimmy' },
      { label: 'Landed by the first press', a: c(sa.land.first), b: c(sb.land.first), fmt: f1, note: lab === 'Oki' ? 'meaty or not' : 'the opener' },
      { label: 'Landed by a later strike', a: c(sa.land.followup), b: c(sb.land.followup), fmt: f1, note: 'frame trap, blockstring or gap' },
      { label: 'Landed by a throw', a: c(sa.land.throw), b: c(sb.land.throw), fmt: f1 },
      { label: 'Landed after a shimmy', a: c(sa.land.shimmy), b: c(sb.land.shimmy), fmt: f1, note: 'walked back, then hit' },
      { label: 'Beaten by a reversal', a: sa.reversalPct, b: sb.reversalPct, fmt: pct0, note: 'DP, super, Drive Reversal' },
      { label: 'Got hit (not by a reversal)', a: sa.gotHitPct, b: sb.gotHitPct, fmt: pct0 },
      { label: 'Damage dealt per string', a: sa.dealtPer, b: sb.dealtPer, fmt: int },
      { label: 'Damage taken per string', a: sa.takenPer, b: sb.takenPer, fmt: int },
      { label: 'Net damage per string', a: sa.dmgPer, b: sb.dmgPer, fmt: int },
      { label: 'Damage per landed string', a: sa.perLanded, b: sb.perLanded, fmt: int },
    ]} />
    <div class="grid">{#each [[a, sa], [b, sb]] as [p, s]}
      <div class="card"><h3>{p.name} <span class="muted small">({p.character})</span></h3>
        {#if s.common.length}
          <table class="small"><thead><tr><th>Most common strings</th><th class="n">Times</th><th class="n">Damage</th></tr></thead>
            <tbody>{#each s.common as [k, v]}<tr><td>{k}</td><td class="n">{v.n}</td><td class="n">{int(v.dmg)}</td></tr>{/each}</tbody></table>
        {:else}<p class="muted small">No {lab.toLowerCase()} strings.</p>{/if}
      </div>
    {/each}</div>
    <p class="muted small">{lab} strings start at {start}, and run press by press until a blocked button isn't plus, the third light, or a press that isn't blocked. Moves in brackets weren't blocked (hit, got hit, beaten by a reversal, whiff). A press beaten by an invincible reversal is counted apart from other presses that got hit: it isn't a frame trap that lost.</p>
  {/each}
  <h3 id="structure" style="margin-top:16px">Structure and <Term t="structure and conditioning">conditioning</Term></h3>
  {#if d.game}<p class="muted small">Structure and conditioning is measured over the whole set: pick All games.</p>
  {:else if ![a, b].some((p: any) => st(p, 'sc_p_early_n') || st(p, 'sc_o_early_n'))}<p class="muted small">Too few strings in this set (needs 6+ pressure or oki strings from a player).</p>
  {:else}
    <div class="wrap card" style="padding:0"><table class="small">
      <thead><tr><th>First third of the set → last third</th><th>{a.name}</th><th>{b.name}</th></tr></thead>
      <tbody>{#each SC as [l, tk, s]}<tr><td>{l}</td><td>{scCell(a, tk, s)}</td><td>{scCell(b, tk, s)}</td></tr>{/each}</tbody></table></div>
    <ul class="small" style="margin-top:8px">{#each [a, b] as p}<li><b>{p.name}</b>: {scCond(p)}.</li>{/each}</ul>
    <p class="muted small">Structure: what a player shows early (shimmies, throws) so the opponent adjusts; conditioning: cashing in on that adjustment later. A shift is a hint, not proof of intent: corner position and life lead change the mix too.</p>
  {/if}
  <p class="muted small">Definitions and diagrams: <a href="https://github.com/shotokan-sf6/web/blob/main/docs/situations.md">situations</a>.</p>
  {/if}

  {@const ta = throwStats(d, a.player_id)}
  {@const tb = throwStats(d, b.player_id)}
  <h2 id="throws">Throws</h2>
  <div class="full">
    <div>
      <h3>Throw offense</h3>
      {#if ta.attempts || tb.attempts}
        <div class="card" style="margin-bottom:12px">
          <StackBar parts={['Landed', 'Caught (shimmied, hit)', 'Neither (teched, whiffed)']} colors={['var(--ok)', 'var(--c2)', 'var(--chip-strong)']} fmt={f1} unit={d.game ? ' attempts' : ' attempts a game'}
                    rows={[[a, ta], [b, tb]].map(([p, t]: any) => ({ name: p.name, values: [c(t.landedN) ?? 0, c(t.caughtN) ?? 0, Math.max(0, (c(t.attempts) ?? 0) - (c(t.landedN) ?? 0) - (c(t.caughtN) ?? 0))] }))} />
          <p class="muted small" style="margin-bottom:0">Throw attempts {d.game ? 'in this game' : 'per game'}: normal throws pressed as a decision. The table below counts every throw that landed, command grabs and throws outside a decision (after a hit, in a combo) included, so it can be higher.</p>
        </div>
      {/if}
      <PairColumns {names} items={[
        { label: 'Throws landed', a: c(ta.landed), b: c(tb.landed), fmt: f1, note: 'incl. command grabs' },
        { label: 'Throw damage', a: c(ta.dmg), b: c(tb.dmg), fmt: int },
        { label: 'Share of own damage', a: ta.share, b: tb.share, fmt: pct0 },
        { label: 'Damage per throw', a: ta.per, b: tb.per, fmt: int },
        { label: 'Net damage per attempt', a: ta.net, b: tb.net, fmt: int, note: 'likely' },
      ]} />
    </div>
    <div>
      <h3>Throw defense</h3>
      <PairColumns {names} items={[
        { label: 'Thrown', a: c(ta.takenN), b: c(tb.takenN), fmt: f1, note: 'incl. command grabs' },
        { label: 'Throw damage taken', a: c(ta.takenDmg), b: c(tb.takenDmg), fmt: int },
        { label: 'Share of damage taken', a: ta.takenShare, b: tb.takenShare, fmt: pct0 },
        { label: 'Throw techs', a: c(st(a, 'throw_techs')), b: c(st(b, 'throw_techs')), fmt: f1 },
      ]} />
    </div>
  </div>
  <p class="muted small">Throws are measured here rather than on Button Economy and Neutral, where they're left out of the starter lists. An attempt is a normal throw pressed as a decision (not a tech or a command grab). "Caught" means the attempt got hit (a shimmy, a counter hit, a reversal) before anything else happened. Taking a throw is often the safe choice: a delay tech that gets shimmied costs far more.</p>

  <h2 id="lethals">Missed <Term t="lethal chance">lethals</Term></h2>
  {#if !lethals(d).length}<p class="muted">No lethal chances recorded for {d.game ? 'this game' : 'this set'}{d0.lethal_chances?.length ? '' : ' (reviewed before the lethal check, or none found)'}.</p>
  {:else if !missedLethals(d).length}<p class="muted">Every lethal chance was converted ({lethals(d).length} of {lethals(d).length}).</p>
  {:else}
    <div class="wrap card" style="padding:0"><table class="small lethals">
      <thead><tr><th>When</th><th>Player</th><th class="n">Opp. life</th><th class="n">Drive / super</th><th>Kind</th><th>Route taken</th><th>Route that would have killed</th><th>Confidence</th></tr></thead>
      <tbody>
      {#each missedLethals(d) as x}
        <tr>
          <td data-l="When"><span class="ts">G{gameNo(d0, x.replay_id)} R{x.round} @{x.round_timer}</span></td>
          <td data-l="Player">{playerName(d, x.attacker_id)}</td>
          <td class="n" data-l="Opp. life">{int(x.victim_hp)}</td>
          <td class="n" data-l="Drive / super">{x.drive_before?.toFixed(1)} / {Math.floor(x.super_before ?? 0)}</td>
          <td class="nowrap" data-l="Kind">{x.miss_kind ?? '—'}</td>
          <td class="wide" data-l="Took">{x.route_taken} <span class="muted">({int(x.damage)}, {x.hit_kind}, {x.position}{x.route_taken_oki != null ? `; left ${adv(x.route_taken_oki)}` : ''})</span></td>
          <td class="wide" data-l="Would have killed">{x.lethal_route} <span class="muted">({int(x.lethal_route_damage)} typical{x.lethal_route_oki != null ? `; leaves ${adv(x.lethal_route_oki)} when it doesn't kill` : ''})</span></td>
          <td data-l="Confidence">{x.confidence}</td>
        </tr>
      {/each}
      </tbody>
    </table></div>
    <p class="muted small">A lethal chance is a combo where a route this character has landed (same starter, position and range, within the Drive and super the player had) typically does at least the opponent's remaining life. The route shown is the cheapest one that kills. Kind: a missed confirm is one button (not a light, 2MK, fireball or Drive Impact) that hit with nothing after it; a wrong route is a combo that went another way. "Left" is the frame advantage the route taken left (both players free again, after any knockdown); "leaves" is what the lethal route usually leaves on the combos where it didn't kill. "Likely" means that route hasn't killed in the database yet, or its damage comes from one combo.</p>
  {/if}

  <div class="grid pair">
    <div>
      <h2 id="after-block">After blocking</h2>
      <div class="card">
        <StackBar parts={OPT_L} pct fmt={int} rows={d.players.map((p: any) => ({ name: `${p.name} (${st(p, 'after_block_n') ?? 0})`, values: optValues(p, 'after_block') }))} />
        <p class="muted small" style="margin-bottom:0">The first thing each player did after blocking a string (count in brackets). Small segments show their share on hover.</p>
      </div>
    </div>
    <div>
      <h2 id="wake-up">On wake-up</h2>
      <div class="card">
        <StackBar parts={OPT_L} pct fmt={int} rows={d.players.map((p: any) => ({ name: `${p.name} (${st(p, 'wake_up_n') ?? 0})`, values: optValues(p, 'wake_up') }))} />
        <p class="muted small" style="margin-bottom:0">The first thing each player did on getting up from a knockdown.</p>
      </div>
    </div>
  </div>

  <h2 id="defense">Defense</h2>
  <PairColumns {names} items={[
    { label: 'Attacked first after blocking', a: rate(a, 'after_block_attack', 'after_block_n'), b: rate(b, 'after_block_attack', 'after_block_n'), fmt: pct0 },
    { label: 'Attacked first on wake-up', a: rate(a, 'wake_up_attack', 'wake_up_n'), b: rate(b, 'wake_up_attack', 'wake_up_n'), fmt: pct0 },
    { label: 'Throw techs', a: c(st(a, 'throw_techs')), b: c(st(b, 'throw_techs')), fmt: f1, note: 'pressing throw to escape one' },
    { label: 'Perfect parries', a: c(eventCount(d, a.player_id, 'perfect parry')), b: c(eventCount(d, b.player_id, 'perfect parry')), fmt: f1 },
    { label: 'Drive Reversals', a: c(st(a, 'drive_reversals')), b: c(st(b, 'drive_reversals')), fmt: f1 },
  ]} />
  </TocLayout>
{:catch e}<Loading error={e} />{/await}

<style>
  .pair { align-items: start; }
  .full > div + div { margin-top: 8px; }
  .full h3 { margin-top: 18px; }
  .pair h2 { margin-top: 24px; }
  /* phones (2026-12-09): each missed lethal is a card; labels come from data-l */
  @media (max-width: 700px) {
    .lethals thead { display: none; }
    .lethals tr { display: flex; flex-wrap: wrap; gap: 4px 14px; padding: 10px 12px; border-bottom: 1px solid var(--line); }
    .lethals td { display: block; padding: 0; border: 0; text-align: left; white-space: normal; }
    .lethals td::before { content: attr(data-l) ": "; color: var(--muted); }
    .lethals td.wide { flex-basis: 100%; }
  }
</style>
