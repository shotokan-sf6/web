<script lang="ts">
  // Set page, Button Economy tab: who took the turns (decision presses), what each press earned, and which buttons the
  // damage started from. Data: players[].stats (set_stats) and hits from GET /sets/{key}.
  import { page } from '$app/stores';
  import { api } from '$lib/api';
  import Loading from '$lib/components/Loading.svelte';
  import Term from '$lib/components/Term.svelte';
  import SetHeader from '$lib/components/SetHeader.svelte';
  import TocLayout from '$lib/components/TocLayout.svelte';
  import PairColumns from '$lib/components/PairColumns.svelte';
  import ShareSplit from '$lib/components/ShareSplit.svelte';
  import Bar from '$lib/components/Bar.svelte';
  import { st, perGame, pct0, f1, int, starters, scope, per, isThrow } from '$lib/setStats';
  import GameFilter from '$lib/components/GameFilter.svelte';

  let key = $derived($page.params.setKey);
  let data = $derived(api(`/sets/${key}`));
  let game = $derived($page.url.searchParams.get('game') ?? '');
  const TOC: [string, string][] = [['top', 'Return to top'], ['presses', 'Decision presses'], ['starters', 'Where the damage started']];
  const perPress = (p: any) => { const n = st(p, 'decision_presses'); return n ? (st(p, 'damage_dealt') ?? 0) / n : null; };
  const perRound = (p: any) => { const n = st(p, 'press_rounds'); return n ? (st(p, 'decision_presses') ?? 0) / n : null; };
</script>

{#await data}<Loading />{:then r}
  {@const d0 = r.data}
  {@const d = scope(d0, game)}
  {@const c = per(d)}
  {@const a = d.players[0]}
  {@const b = d.players[1]}
  <SetHeader d={d0} active="buttons" />
  <TocLayout items={TOC} sticky>
  <GameFilter d={d0} />
  {#if d.game && !d.perGameStats}<p class="notice small">This set was reviewed before per-game stats were kept, so stat rows for one game are empty; hits, Drive and events still cover the game.</p>{/if}
  <h2 id="presses"><Term t="decision press">Decision presses</Term></h2>
  {#if c(st(a, 'decision_presses')) == null && c(st(b, 'decision_presses')) == null}
    <p class="muted">This set was reviewed before decision presses were counted.</p>
  {:else}
    {@const names = [`${a.name} (${a.character})`, `${b.name} (${b.character})`] as [string, string]}
    <ShareSplit {names} label="Share of the set's decision presses" a={c(st(a, 'decision_presses'))} b={c(st(b, 'decision_presses'))} />
    <PairColumns {names} items={[
      { label: 'Decision presses', a: c(st(a, 'decision_presses')), b: c(st(b, 'decision_presses')), fmt: int },
      { label: 'Decision presses per round', a: perRound(a), b: perRound(b), fmt: f1 },
      { label: 'All presses per game', a: perGame(a, 'presses'), b: perGame(b, 'presses'), fmt: f1, note: 'incl. combos and oki' },
      { label: 'Damage per decision press', a: perPress(a), b: perPress(b), fmt: int },
    ]} />
    <p class="muted small">A decision press is a new attack, special, super or throw started while nobody was being hit, knocked down or getting up: a choice to take a turn. Most players take 45-50% of a set's decision presses; damage per decision press shows who used their share better (the <Term t="economy of buttons">Economy of Buttons</Term>).</p>
  {/if}

  <h2 id="starters">Where the damage started</h2>
  <!-- one scale for both players (2026-12-09): the bars compare across the two panels, not just within each -->
  {@const top = Math.max(1, ...d.players.map((q: any) => starters(d, q.player_id, (h) => !isThrow(h))[0]?.[1] ?? 0))}
  <div class="grid">{#each d.players as p}
    {@const xs = starters(d, p.player_id, (h) => !isThrow(h))}
    <div class="card"><h3>{p.name} <span class="muted small">({p.character})</span></h3>
      {#if xs.length}
        <table class="small"><thead><tr><th>Starter</th><th class="n">Hits</th><th class="n">Damage</th><th style="width:34%"><span class="sr">Chart</span></th></tr></thead>
          <tbody>{#each xs as [s, dmg, n]}<tr><td>{s}</td><td class="n">{d.k === 1 ? n : f1(n * d.k)}</td><td class="n">{int(dmg * d.k)}</td><td><Bar value={(100 * dmg) / top} title={`${s}: ${int(dmg)} damage from ${n} hit${n === 1 ? '' : 's'}`} /></td></tr>{/each}</tbody></table>
      {:else}<p class="muted small">No hits.</p>{/if}
    </div>
  {/each}</div>
  <p class="muted small">The move that started each damaging sequence (combos count under their first hit), top 8 by damage. Both players' bars share one scale (the longest bar is the set's biggest starter). Throws and command grabs are left out here; they're measured in the Throws section of the <a href={`/sets/${key}/offense#throws`}>Offense</a> tab.</p>
  </TocLayout>
{:catch e}<Loading error={e} />{/await}

<style>.sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }</style>
