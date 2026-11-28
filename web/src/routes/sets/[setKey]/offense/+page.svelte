<script lang="ts">
  // Set page, Offense / Defense tab: how each player dealt damage (by situation), throws and counter hits, punishes;
  // then defense: what they did after blocking and on wake-up, throw techs and parries, and damage taken by situation.
  // Data: players[].stats, hits and events from GET /sets/{key}.
  import { page } from '$app/stores';
  import { api } from '$lib/api';
  import Loading from '$lib/components/Loading.svelte';
  import SetHeader from '$lib/components/SetHeader.svelte';
  import TocLayout from '$lib/components/TocLayout.svelte';
  import Versus from '$lib/components/Versus.svelte';
  import StackBar from '$lib/components/StackBar.svelte';
  import { st, rate, pct0, int, damageBy, eventCount } from '$lib/setStats';

  let key = $derived($page.params.setKey);
  let data = $derived(api(`/sets/${key}`));
  const TOC: [string, string][] = [['top', 'Return to top'], ['dealt', 'Damage dealt'], ['offense', 'Offense'], ['punish', 'Punishes'],
    ['after-block', 'After blocking'], ['wake-up', 'On wake-up'], ['defense', 'Defense'], ['taken', 'Damage taken']];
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
  const optValues = (p: any, pre: string) => {
    const n = st(p, `${pre}_n`) ?? 0, xs = OPT.map((k) => st(p, `${pre}_${k}`) ?? 0);
    return [...xs, Math.max(0, n - xs.reduce((s, v) => s + v, 0))];
  };
</script>

{#await data}<Loading />{:then r}
  {@const d = r.data}
  {@const a = d.players[0]}
  {@const b = d.players[1]}
  {@const names = [`${a.name} (${a.character})`, `${b.name} (${b.character})`] as [string, string]}
  <SetHeader {d} active="offense" />
  <TocLayout items={TOC}>
  <h2 id="dealt">Damage dealt, by situation</h2>
  <div class="card">
    <StackBar parts={SIT_L} fmt={int} rows={d.players.map((p: any) => ({ name: p.name, values: sitValues(d, p.player_id, 'dealt') }))} />
    <p class="muted small" style="margin-bottom:0">Where each player's damage came from: neutral, their pressure, oki after a knockdown, punishes, or while defending (reversals and counter-pokes).</p>
  </div>

  <h2 id="offense">Offense</h2>
  <Versus {names} rows={[
    { label: 'Throws landed', a: st(a, 'throws'), b: st(b, 'throws') },
    { label: 'Counter hits', a: st(a, 'counter_hits'), b: st(b, 'counter_hits') },
    { label: 'Punish counters', a: st(a, 'punish_counters'), b: st(b, 'punish_counters') },
    { label: 'Pressure Drive Rush cancels', a: st(a, 'pressure_drive_rush_cancel'), b: st(b, 'pressure_drive_rush_cancel') },
    { label: 'Damage dealt', a: st(a, 'damage_dealt'), b: st(b, 'damage_dealt'), fmt: int },
  ]} />

  <h2 id="punish">Punishes</h2>
  <Versus {names} rows={[
    { label: 'Close punish windows', a: st(a, 'punish_windows_close'), b: st(b, 'punish_windows_close'), note: 'a blocked unsafe move in range' },
    { label: 'Punished (close)', a: rate(a, 'punishes_landed_close', 'punish_windows_close'), b: rate(b, 'punishes_landed_close', 'punish_windows_close'), fmt: pct0 },
    { label: 'Mid-range punish windows', a: st(a, 'punish_windows_mid'), b: st(b, 'punish_windows_mid') },
    { label: 'Punished (mid range)', a: rate(a, 'punishes_landed_mid', 'punish_windows_mid'), b: rate(b, 'punishes_landed_mid', 'punish_windows_mid'), fmt: pct0 },
  ]} />

  <h2 id="after-block">After blocking</h2>
  <div class="card">
    <StackBar parts={OPT_L} pct fmt={int} rows={d.players.map((p: any) => ({ name: `${p.name} (${st(p, 'after_block_n') ?? 0})`, values: optValues(p, 'after_block') }))} />
    <p class="muted small" style="margin-bottom:0">The first thing each player did after blocking a string (count in brackets). Hover a segment for its share.</p>
  </div>

  <h2 id="wake-up">On wake-up</h2>
  <div class="card">
    <StackBar parts={OPT_L} pct fmt={int} rows={d.players.map((p: any) => ({ name: `${p.name} (${st(p, 'wake_up_n') ?? 0})`, values: optValues(p, 'wake_up') }))} />
    <p class="muted small" style="margin-bottom:0">The first thing each player did on getting up from a knockdown.</p>
  </div>

  <h2 id="defense">Defense</h2>
  <Versus {names} rows={[
    { label: 'Attacked first after blocking', a: rate(a, 'after_block_attack', 'after_block_n'), b: rate(b, 'after_block_attack', 'after_block_n'), fmt: pct0 },
    { label: 'Attacked first on wake-up', a: rate(a, 'wake_up_attack', 'wake_up_n'), b: rate(b, 'wake_up_attack', 'wake_up_n'), fmt: pct0 },
    { label: 'Throw techs', a: st(a, 'throw_techs'), b: st(b, 'throw_techs'), note: 'pressing throw to escape one' },
    { label: 'Perfect parries', a: eventCount(d, a.player_id, 'perfect parry'), b: eventCount(d, b.player_id, 'perfect parry') },
    { label: 'Drive Reversals', a: st(a, 'drive_reversals'), b: st(b, 'drive_reversals') },
  ]} />

  <h2 id="taken">Damage taken, by situation</h2>
  <div class="card">
    <StackBar parts={SIT_L} fmt={int} rows={d.players.map((p: any) => ({ name: p.name, values: sitValues(d, p.player_id, 'taken') }))} />
    <p class="muted small" style="margin-bottom:0">How the opponent's damage on each player came: in neutral, from the opponent's pressure or oki, from punishes, or while the opponent was defending (a reversal or counter-poke beating this player's offense).</p>
  </div>
  </TocLayout>
{:catch e}<Loading error={e} />{/await}
