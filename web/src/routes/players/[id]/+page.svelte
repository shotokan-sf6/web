<script lang="ts">
  // Player page, Summary tab: record, MR over time, per-game numbers, damage taken, strengths and weaknesses.
  // One character filter at the top drives the record tiles, MR over time and Per game (strengths / how to beat stay all-character).
  import { page } from '$app/stores';
  import { api } from '$lib/api';
  import { num, pct } from '$lib/format';
  import { archetypeOf } from '$lib/archetype';
  import Loading from '$lib/components/Loading.svelte';
  import TocLayout from '$lib/components/TocLayout.svelte';
  import Term from '$lib/components/Term.svelte';
  import MrChart from '$lib/components/MrChart.svelte';
  import DamagePie from '$lib/components/DamagePie.svelte';
  import PlayerHeader from '$lib/components/PlayerHeader.svelte';

  let id = $derived($page.params.id);
  let data = $derived(Promise.all([api(`/players/${id}`), api(`/players/${id}/archetypes`)]));
  const PG: [string, string][] = [['throws', 'Throws'], ['throw_techs', 'Throw techs'], ['anti_airs', 'Anti-airs'], ['counter_hits', 'Counter hits'],
    ['punish_counters', 'Punish counters'], ['raw_drive_rush', 'Raw Drive Rushes'], ['burnouts', 'Burnouts'], ['perfect_parries', 'Perfect parries']];
  let char = $state('');   // '' = all characters
  $effect(() => { id; char = ''; });
  const byChar = (p: any) => (char ? (p.by_character ?? []).find((c: any) => c.character === char) : null);
  // the 5 most recent sets on the filter's character (or all), newest first, from the archetype timeline (played order)
  const recentSets = (tl: any[], ch: string) => tl.filter((t) => !ch || t.character === ch).slice(-5).reverse();
  const TOC: [string, string][] = [['top', 'Return to top'], ['mr', 'MR over time'], ['per-game', 'Per game average'],
    ['damage', 'Damage taken by situation'], ['strengths', 'Strengths and weaknesses']];
  const winPct = (w: number, l: number) => (w + l ? Math.round((100 * w) / (w + l)) + '%' : '—');
  // strengths / leaks window: last 10 sets, last 7 days (before the snapshot was built) or all time
  const WINDOWS: [string, string][] = [['recent10', 'Last 10 sets'], ['last7', 'Last 7 days'], ['all', 'All time']];
  let win = $state('recent10');
  $effect(() => { id; win = 'recent10'; });
  // Per game average + damage pie window (same choices as strengths); all time is the main numbers, the others are
  // per_game.windows (publish 2026-11-28+; older snapshots: all time only)
  // one window drives Per game average and Strengths and weaknesses (2026-12-08); MR over time keeps its own date range
  const pgWin = $derived(win);
  const pgOf = (src: any) => (pgWin === 'all' ? src : src?.windows ? src.windows[pgWin] : src);
  const points = (s?: string | null) => (s ?? '').split(/;\s+(?![^()]*\))/).map((x) => x.trim()).filter(Boolean).map((x) => x[0].toUpperCase() + x.slice(1));
  // how to beat: JSON {tips, notes_label, notes} since 2026-11-27; plain text in older snapshots
  const beatOf = (s?: string | null) => { try { const o = JSON.parse(s ?? ''); return o && Array.isArray(o.tips) ? o : null; } catch { return null; } };
  // on one character: that character's windows (publish 2026-11-28+); older snapshots fall back to all characters
  const charWin = (p: any) => (char ? p.habit_windows?.by_character?.[char] : null);
  const winOf = (p: any) => {
    const cw = charWin(p);
    if (cw) return cw[win] ?? null;
    const w = p.habit_windows ?? {};
    return w[win] ?? (win === 'all' || !Object.keys(w).length ? { strengths: p.strengths, leaks: p.leaks, sets: p.sets } : null);
  };
</script>

{#await data}<Loading />{:then [pr, ar]}
  {@const p = pr.data}
  {@const a = ar.data}
  {@const pc = byChar(p)}
  {@const pgAll = pc ? pc.per_game : p.per_game}
  {@const pg = pgOf(pgAll)}
  {@const rec = pc ? { sets: pc.sets, sets_won: pc.sets_won, games_won: pc.games_won, games_lost: pc.games_lost } : p}
  {@const ca = pc ? archetypeOf(a.timeline, pc.character) : null}
  {@const arch = ca ? { archetype: ca.archetype, n: ca.n, confidence: ca.confidence, rate: ca.deviation_rate, dev_n: ca.deviation_n }
                    : { archetype: p.archetype, n: p.archetype_n, confidence: p.confidence, rate: p.deviation_rate, dev_n: p.deviation_n }}
  {@const hw = winOf(p)}
  {@const pa = p.player_archetypes ?? []}
  {@const paC = pc ? pa.find((x: any) => x.character === pc.character) : pa[0]}
  {@const hb = beatOf(p.how_to_beat)}
  <div id="top" class="anchor"></div>
  <PlayerHeader {p} active="summary" />
  <TocLayout items={TOC.filter(([k]) => k !== 'damage' || pg?.taken_share?.length)} sticky>
  <div class="filters sticky-filter">
    {#if (p.by_character ?? []).length > 1}<span class="field"><label class="small" for="char-pick">Character</label>
      <select id="char-pick" bind:value={char}><option value="">All characters</option>{#each p.by_character as c}<option value={c.character}>{c.character} ({c.games} games)</option>{/each}</select></span>{/if}
    <span class="field"><label class="small" for="win-pick">Habits from</label>
      <select id="win-pick" bind:value={win}>{#each WINDOWS as [k, l]}<option value={k}>{l}</option>{/each}</select></span>
  </div>
  <nav class="navlinks" aria-label="Sets">
    <a class="navlink primary" href={`/players/${p.player_id}/sets${pc ? `?character=${encodeURIComponent(pc.character)}` : ''}`}>All {rec.sets}{pc ? ` ${pc.character}` : ''} sets <span aria-hidden="true">→</span></a>
    {#each recentSets(a.timeline, pc ? pc.character : '') as t (t.set_key)}
      <a class="navlink" class:won={t.won === 1} class:lost={t.won === 0} href={`/sets/${t.set_key}`}
         aria-label={`${t.won === 1 ? 'Won' : t.won === 0 ? 'Lost' : 'Unfinished'} ${t.games_won ?? '?'}-${t.games_lost ?? '?'} vs ${t.opponent}, ${t.played_date}`}
         title={`${t.played_date}: ${t.won === 1 ? 'won' : t.won === 0 ? 'lost' : 'unfinished'} ${t.games_won ?? '?'}-${t.games_lost ?? '?'} vs ${t.opponent}${pc ? '' : ` (${t.character})`}. Open the set`}><span class="wl">{t.won === 1 ? 'W' : t.won === 0 ? 'L' : '–'}</span> vs {t.opponent} <span class="score">{t.games_won ?? '?'}-{t.games_lost ?? '?'}</span> <span aria-hidden="true">→</span></a>
    {/each}
  </nav>
  <div class="tiles">
    <div class="card tile"><div class="muted small">Sets</div><div class="v">{rec.sets_won}-{rec.sets - rec.sets_won}</div></div>
    <div class="card tile"><div class="muted small">Games</div><div class="v">{rec.games_won}-{rec.games_lost}</div></div>
    <div class="card tile" title="Games won out of games played; sets won out of sets played under it."><div class="muted small">Win rate</div><div class="v">{winPct(rec.games_won, rec.games_lost)}</div><div class="muted small">sets {winPct(rec.sets_won, rec.sets - rec.sets_won)}</div></div>
    <div class="card tile play" title={paC ? paC.evidence + (paC.override_reason ? ` Reviewer's call: ${paC.override_reason} (the numbers said ${paC.computed}).` : '') : 'A player archetype needs 10+ sets on one character.'}>
      <div class="muted small">Plays as</div>
      <div class="v word">{paC ? paC.archetype + (paC.secondary ? ` / ${paC.secondary}` : '') : (arch.archetype ?? '—')}</div>
      <div class="muted small">{#if paC}<Term t="archetype">Archetype</Term>{paC && !pc && pa.length ? ` on ${paC.character}` : ''}, {paC.sets} sets{paC.override_reason ? " · reviewer's call" : ''}.
        {#if arch.archetype}Usual <Term t="set style">set style</Term> {arch.archetype}{arch.rate == null ? '' : `, varies in ${Math.round(arch.rate * 100)}% of sets`}.{/if}
        {:else}Usual <Term t="set style">set style</Term> in {arch.n} of {rec.sets} sets{arch.rate == null ? '' : `, varies in ${Math.round(arch.rate * 100)}%`}. An <Term t="archetype">archetype</Term> needs 10+ sets on one character.{/if}</div></div>
  </div>

  <h2 id="mr" class="anchor">MR over time{pc ? ` on ${pc.character}` : ''}</h2>
  <MrChart pid={p.player_id} character={char} />

  <h2 id="per-game" class="anchor">Per game average{pc ? ` on ${pc.character}` : ''}</h2>
  <p class="muted small">{WINDOWS.find((w) => w[0] === win)?.[1]}{pc ? `, ${pc.character} only` : ''}. Change it at the top of the page.</p>
  {#if !pgAll.windows && pgWin !== 'all'}<p class="muted small">This snapshot only has all-time numbers.</p>{/if}
  {#if pg}
  {#if pg.sets}<p class="muted small">{pg.sets} set{pg.sets === 1 ? '' : 's'}, {pg.first === pg.last ? pg.first : `${pg.first} to ${pg.last}`}</p>{/if}
  <div class="tiles">
    {#each PG as [k, l]}<div class="card tile"><div class="muted small">{l}</div><div class="v">{num(pg[k])}</div></div>{/each}
    <div class="card tile"><div class="muted small">Attacks first after blocking</div><div class="v">{pct(pg.after_block_attack_pct)}</div></div>
    <div class="card tile"><div class="muted small">Attacks first on wake-up</div><div class="v">{pct(pg.wake_up_attack_pct)}</div></div>
    <div class="card tile" title="Jump-ins anti-aired (anti-air, air-to-air or trade) out of the jump-ins they were free to anti-air. Jump-ins taken while busy (in their own move, blockstun, hitstun or a knockdown) aren't counted."><div class="muted small">Jump-ins anti-aired (when free)</div><div class="v">{pct(pg.anti_air_pct)}</div>{#if pg.jump_ins_free}<div class="muted small">of {pg.jump_ins_free}</div>{/if}</div>
    <div class="card tile" title="Whiffed opponent normals or throws with 15+ frames of recovery, while they were free and in reach, that they punished."><div class="muted small">Whiff-punish chances converted</div><div class="v">{pct(pg.whiff_punish_pct)}</div>{#if pg.whiff_chances}<div class="muted small">of {pg.whiff_chances}</div>{/if}</div>
    <div class="card tile" title="Combos where a route from the character's combo library would have killed with the Drive, super, position and range they had at the first hit (or the combo killed), that they finished. Missed: a missed confirm is one button (not a light, 2MK, fireball or Drive Impact) that hit with nothing after it; a wrong route is a combo that went another way. Super routes count; Critical Art only at 25% life or less."><div class="muted small">Lethals converted</div><div class="v">{pct(pg.lethal_pct)}</div>{#if pg.lethal_chances}<div class="muted small">{pg.lethals_converted} of {pg.lethal_chances}{#if pg.lethal_missed_confirm != null && pg.lethal_chances > pg.lethals_converted}; missed: {pg.lethal_missed_confirm} confirm{pg.lethal_missed_confirm === 1 ? '' : 's'}, {pg.lethal_wrong_route} wrong route{pg.lethal_wrong_route === 1 ? '' : 's'}{/if}</div>{/if}</div>
  </div>
  <p class="muted small">Over {pg.games} games{pc && pc.stats_source === 'sets' ? ' (from whole-set stats: these sets were reviewed before per-game stats were kept)' : ''}. Opponents (all time{pc ? ', all characters' : ''}) counter-hit them {num(p.opp_did.counter_hits_taken)}×, anti-aired them {num(p.opp_did.anti_aired)}× and threw them {num(p.opp_did.thrown)}× a game.</p>
  {#if pg.taken_share?.length}
    <h3 id="damage" class="anchor" style="margin-top:16px">Damage taken by situation{pc ? ` on ${pc.character}` : ''}</h3>
    <DamagePie slices={pg.taken_share} games={pg.games} />
    <p class="muted small">Each situation's part of the damage they took that the analyzer could place, over the sets in this window: share, damage per game and total. Super damage and unclear hits are left out. Hover a slice or a row.</p>
  {/if}

  {:else}
    <p class="muted">No sets in this window.</p>
  {/if}

  <h2 id="strengths" class="anchor">Strengths and weaknesses{pc && charWin(p) ? ` on ${pc.character}` : ''}</h2>
  {#if pc && !charWin(p)}<p class="muted small">All characters (this snapshot has no per-character strengths yet).</p>{/if}
  {#if hw}
    <p class="muted small">{hw.sets} set{hw.sets === 1 ? '' : 's'}{hw.won != null ? ` (won ${hw.won}, lost ${hw.lost})` : ''}{hw.first ? `, ${hw.first === hw.last ? hw.first : `${hw.first} to ${hw.last}`}` : ''}{hw.games ? ` · ${hw.games} games` : ''}</p>
    <div class="grid">
      <div class="card"><h3 class="ok">Strengths</h3>{#if points(hw.strengths).length}<ul class="pts">{#each points(hw.strengths) as x}<li>{x}</li>{/each}</ul>{:else}<p class="muted">—</p>{/if}</div>
      <div class="card"><h3 class="bad">Leaks</h3>{#if points(hw.leaks).length}<ul class="pts">{#each points(hw.leaks) as x}<li>{x}</li>{/each}</ul>{:else}<p class="muted">—</p>{/if}</div>
    </div>
  {:else}
    <p class="muted">No sets in this window.</p>
  {/if}
  <div class="card try" style="margin-top:14px">
    {#if hb && (hb.tips.length || hb.notes.length)}
      <h3>What opponents can exploit</h3>
      <p class="muted small">Read as what to tighten: each line names a habit and how an opponent would use it.</p>
      {#if hb.tips.length}<ul class="pts">{#each hb.tips as x}<li>{x}</li>{/each}</ul>{/if}
      {#if hb.notes.length}<h4 class="muted small" style="margin:10px 0 0">{hb.notes_label} (newest reviews first)</h4><ul class="pts">{#each hb.notes as x}<li>{x}</li>{/each}</ul>{/if}
    {:else}{p.how_to_beat || '—'}{/if}
  </div>
  </TocLayout>

{:catch e}<Loading error={e} />{/await}

<style>
  .navlink.won { border-color: var(--ok); }
  .navlink.lost { border-color: var(--bad); }
  .tile.play { grid-column: span 2; }
  @media (max-width: 520px) { .tile.play { grid-column: auto; } }
  .navlinks { display: flex; flex-wrap: wrap; gap: 8px; margin: 14px 0 4px; }
  .navlink { display: inline-flex; align-items: center; gap: 6px; padding: 6px 12px; border: 1px solid var(--line); border-radius: 8px;
             background: var(--panel, transparent); color: var(--fg, inherit); text-decoration: none; font-size: var(--fs-small); font-weight: 600;
             transition: border-color .12s, color .12s, background .12s; }
  .navlink:hover, .navlink:focus-visible { border-color: var(--accent); color: var(--accent); }
  .navlink.primary { border-color: var(--accent); color: var(--accent); }
  .navlink.primary:hover { background: var(--accent); color: var(--panel); }
  .navlink .score { font-family: var(--font-num); font-size: .92em; font-variant-numeric: tabular-nums; color: var(--muted, #777); font-weight: 500; }
  .navlink:hover .score { color: inherit; }
  .seg { display: flex; gap: 6px; margin: 4px 0 8px; }
  .seg button { font: inherit; font-size: var(--fs-small); padding: 4px 12px; border: 1px solid var(--line); border-radius: 999px; background: var(--panel); color: var(--fg); cursor: pointer; }
  .seg button:hover { border-color: var(--accent); }
  .seg button.active { background: var(--accent); border-color: var(--accent); color: var(--on-accent); }
  .pts { margin: 6px 0 0; padding-left: 1.2em; } .pts li { margin: 3px 0; }</style>
