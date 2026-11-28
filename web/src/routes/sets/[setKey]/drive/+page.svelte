<script lang="ts">
  // Set page, Drive efficiency tab: what each player spent Drive and super on, what they lost and gained, burnouts,
  // and what the spending returned. Data: resources (per round), events and players[].stats from GET /sets/{key}.
  import { page } from '$app/stores';
  import { api } from '$lib/api';
  import Loading from '$lib/components/Loading.svelte';
  import SetHeader from '$lib/components/SetHeader.svelte';
  import TocLayout from '$lib/components/TocLayout.svelte';
  import Versus from '$lib/components/Versus.svelte';
  import StackBar from '$lib/components/StackBar.svelte';
  import { st, res, rounds, eventCount, lostRoundsWithSuper, supersUsed, f1, int, scope, per } from '$lib/setStats';
  import GameFilter from '$lib/components/GameFilter.svelte';

  let key = $derived($page.params.setKey);
  let data = $derived(api(`/sets/${key}`));
  let game = $derived($page.url.searchParams.get('game') ?? '');
  const TOC: [string, string][] = [['top', 'Return to top'], ['spent', 'Drive spent'], ['economy', 'Drive economy'], ['rush', 'Drive Rush'], ['super', 'Super'], ['return', 'What it returned']];
  const SPEND: [string, string][] = [['drive_rush', 'Drive Rush'], ['drive_parry', 'Drive Parry'], ['drive_impact', 'Drive Impact'], ['drive_reversal', 'Drive Reversal'], ['od_specials', 'OD specials'], ['drive_other', 'Other']];
  const pr = (d: any, p: any, k: string) => res(d, p.player_id, k) / rounds(d, p.player_id);
  const gained = (d: any, p: any) => (res(d, p.player_id, 'gain_hit') + res(d, p.player_id, 'gain_block') + res(d, p.player_id, 'parry_regain')) / rounds(d, p.player_id);
  const perBar = (d: any, p: any) => { const t = res(d, p.player_id, 'drive_total'); return t ? (st(p, 'damage_dealt') ?? 0) / t : null; };
</script>

{#await data}<Loading />{:then r}
  {@const d0 = r.data}
  {@const d = scope(d0, game)}
  {@const c = per(d)}
  {@const a = d.players[0]}
  {@const b = d.players[1]}
  {@const names = [`${a.name} (${a.character})`, `${b.name} (${b.character})`] as [string, string]}
  {@const la = lostRoundsWithSuper(d, a)}
  {@const lb = lostRoundsWithSuper(d, b)}
  <SetHeader d={d0} active="drive" />
  <TocLayout items={TOC} sticky>
  <GameFilter d={d0} />
  {#if d.game && !d.perGameStats}<p class="notice small">This set was reviewed before per-game stats were kept, so stat rows for one game are empty; hits, Drive and events still cover the game.</p>{/if}
  <h2 id="spent">Drive spent</h2>
  <div class="card">
    <StackBar parts={SPEND.map((x) => x[1])} unit=" bars" fmt={f1}
              rows={d.players.map((p: any) => ({ name: p.name, values: SPEND.map(([k]) => res(d, p.player_id, k) * d.k) }))} />
    <p class="muted small" style="margin-bottom:0">Bars of Drive spent {d.game ? 'in this game' : 'per game'} (6 bars to a full gauge), by what they went on. Drive Rush counts every kind (raw, pressure and combo cancels).</p>
  </div>

  <h2 id="economy">Drive economy (per round)</h2>
  <Versus {names} rows={[
    { label: 'Drive spent', a: pr(d, a, 'drive_total'), b: pr(d, b, 'drive_total'), fmt: f1, note: 'bars' },
    { label: 'Lost blocking', a: pr(d, a, 'loss_block'), b: pr(d, b, 'loss_block'), fmt: f1, note: 'bars' },
    { label: 'Lost getting hit', a: pr(d, a, 'loss_hit'), b: pr(d, b, 'loss_hit'), fmt: f1, note: 'bars' },
    { label: 'Gained (hits, blocks, parries)', a: gained(d, a), b: gained(d, b), fmt: f1, note: 'bars' },
    { label: 'Burnouts', a: c(eventCount(d, a.player_id, 'burnout')), b: c(eventCount(d, b.player_id, 'burnout')), note: d.game ? 'in the game' : 'per game' },
    { label: 'Burnouts into a kill', a: c(eventCount(d, a.player_id, 'lethal burnout')), b: c(eventCount(d, b.player_id, 'lethal burnout')), note: 'not counted as burnouts' },
    { label: 'Perfect parries', a: c(eventCount(d, a.player_id, 'perfect parry')), b: c(eventCount(d, b.player_id, 'perfect parry')) },
  ]} />

  <h2 id="rush">Drive Rush</h2>
  <Versus {names} rows={[
    { label: 'Raw Drive Rush', a: c(st(a, 'raw_drive_rush')), b: c(st(b, 'raw_drive_rush')), note: '1 bar, from neutral' },
    { label: 'Pressure Drive Rush cancel', a: c(st(a, 'pressure_drive_rush_cancel')), b: c(st(b, 'pressure_drive_rush_cancel')), note: '3 bars, in a blockstring' },
    { label: 'Combo Drive Rush cancel', a: c(st(a, 'combo_drive_rush_cancel')), b: c(st(b, 'combo_drive_rush_cancel')), note: '3 bars, in a combo' },
    { label: 'Whiffed Drive Rush cancel', a: c(st(a, 'whiff_drive_rush_cancel')), b: c(st(b, 'whiff_drive_rush_cancel')), note: 'cancelled from a whiff' },
  ]} />
  <p class="muted small">Raw Drive Rush is cheap and a fine way to start pressure; it's a problem only when it keeps getting checked and the player doesn't adjust.</p>

  <h2 id="super">Super</h2>
  <Versus {names} rows={[
    { label: 'Super bars spent', a: c(res(d, a.player_id, 'super_bars')), b: c(res(d, b.player_id, 'super_bars')), fmt: f1 },
    { label: 'Supers used', a: c(supersUsed(d, a.player_id).total), b: c(supersUsed(d, b.player_id).total), fmt: d.k === 1 ? int : f1 },
    { label: '… Level 3 / Critical Art', a: c(supersUsed(d, a.player_id)[3]), b: c(supersUsed(d, b.player_id)[3]), fmt: d.k === 1 ? int : f1 },
    { label: 'Lost rounds ending with 3 bars unused', a: la.full, b: lb.full, note: d.game ? 'in this game' : 'in the whole set', fmt: int },
  ]} />
  <p class="muted small">Lost rounds: {a.name} {la.lost}, {b.name} {lb.lost}. Super left unused in a lost round is damage that was never cashed in.</p>

  <h2 id="return">What it returned</h2>
  <Versus {names} rows={[
    { label: 'Damage dealt', a: c(st(a, 'damage_dealt')), b: c(st(b, 'damage_dealt')), fmt: int },
    { label: 'Damage per bar of Drive spent', a: perBar(d, a), b: perBar(d, b), fmt: int },
  ]} />
  <p class="muted small">Damage per bar is a rough return on Drive: it counts every damage, so meterless punishes raise it too.</p>
  </TocLayout>
{:catch e}<Loading error={e} />{/await}
