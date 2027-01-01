<script lang="ts">
  // Player page, Summary tab: record, MR over time, per-game numbers, damage taken, strengths and weaknesses.
  // One character filter at the top drives the record tiles, MR over time and Per game (strengths / how to beat stay all-character).
  // A "Vs" filter (2026-12-12) narrows the record tiles, Per game and the damage pie to games against one opponent character,
  // computed live by /players/{id}/per-game; MR over time and Strengths and leaks stay across all opponents.
  import { page } from '$app/stores';
  import { api } from '$lib/api';
  import { num, pct } from '$lib/format';
  import { archetypeOf } from '$lib/archetype';
  import { defaultChar } from '$lib/defaultChar';
  import Loading from '$lib/components/Loading.svelte';
  import TocLayout from '$lib/components/TocLayout.svelte';
  import Term from '$lib/components/Term.svelte';
  import MrChart from '$lib/components/MrChart.svelte';
  import DamagePie from '$lib/components/DamagePie.svelte';
  import PlayerHeader from '$lib/components/PlayerHeader.svelte';
  import ConfirmNumbers from '$lib/components/ConfirmNumbers.svelte';

  let id = $derived($page.params.id);
  let data = $derived(Promise.all([api(`/players/${id}`), api(`/players/${id}/archetypes`)]));
  // T-313: hit confirms per character, over every game that marks its punish counters; [] in an older snapshot (no section then)
  let confirms = $derived(api(`/players/${id}/hit-confirms`).catch(() => null));
  let hasConfirms = $state(false);
  $effect(() => { const n = id; hasConfirms = false; confirms.then((r: any) => { if (n === id) hasConfirms = !!r?.data?.length; }); });
  // Per round average in three groups (2026-12-09: 13 equal tiles read as one block; per game until T-181, 2026-12-22: the numbers
  // are the registry's, per round, the same scale as the MR band medians beside them). Each tile: [player key, label, MR band
  // metric key or null, percent?, tooltip?]. The band median comes from /analysis/mr-bands for the player's latest band.
  type Tile = [string, string, string | null, boolean, string?];
  const GROUPS: [string, Tile[]][] = [
    ['Offense', [['throws', 'Throws', 'throws', false], ['counter_hits', 'Counter hits', 'counter_hits', false], ['punish_counters', 'Punish counters', 'punish_counters', false],
      ['whiff_punish_pct', 'Whiff-punish chances converted', 'whiff_punish_rate', true, 'Whiffed opponent ground normals (throws and throw techs count apart since 2026-12-12) with 15+ frames of recovery, while they were free and in reach, that they punished.'],
      ['lethal_pct', 'Lethals converted', 'lethal_rate', true]]],
    ['Defense', [['anti_air_pct', 'Jump-ins anti-aired (when free)', 'anti_air_rate', true, 'Jump-ins anti-aired (anti-air, air-to-air or trade) out of the jump-ins they were free to anti-air. Jump-ins taken while busy (in their own move, blockstun, hitstun or a knockdown) are not counted.'],
      ['anti_airs', 'Anti-airs', 'anti_airs', false], ['throw_techs', 'Throw techs', 'throw_techs', false], ['perfect_parries', 'Perfect parries', 'perfect_parries', false],
      ['after_block_attack_pct', 'Attacks first after blocking', null, true], ['wake_up_attack_pct', 'Attacks first on wake-up', 'wake_up_attack', true]]],
    ['Drive', [['raw_drive_rush', 'Raw Drive Rushes', 'raw_drive_rush', false], ['burnouts', 'Burnouts', 'burnouts', false]]]];
  const bandData = api('/analysis/mr-bands', { context: 'all' }).catch(() => null);
  // which way is good (2026-12-09): +1 higher is better, -1 lower is better; tiles left out are style, not skill (raw Drive Rushes, attacking first)
  const GOOD: Record<string, number> = { throws: 1, counter_hits: 1, punish_counters: 1, whiff_punish_pct: 1, lethal_pct: 1, anti_air_pct: 1, anti_airs: 1, throw_techs: 1, perfect_parries: 1, burnouts: -1 };
  const vsBand = (k: string, v: number | null | undefined, med: number) => {
    if (v == null || !isFinite(v)) return null;
    const gap = Math.abs(v - med), close = gap <= Math.max(0.1 * Math.abs(med), 0.05);
    if (close) return { word: 'at band', cls: '' };
    const up = v > med, g = GOOD[k];
    return { word: up ? 'above band' : 'below band', cls: g == null ? '' : (up ? g > 0 : g < 0) ? 'good' : 'weak' };
  };
  const medianOf = (bd: any, label: string | null | undefined, key: string | null) => {
    if (!bd || !label || !key) return null;
    const b = bd.data.bands.find((x: any) => x.label === label);
    const m = bd.data.metrics.find((x: any) => x.key === key);
    return b && m && m.bands[b.id] && m.bands[b.id].n >= bd.data.small ? m.bands[b.id].median : null;
  };
  let char = $state('');   // '' = all characters; starts on the character played last
  let ready = $state(false);   // the player's default is set, so the "vs" list is asked for once
  $effect(() => {
    const n = id; ready = false;
    data.then(([pr]) => { if (n === id) { char = defaultChar(pr.data); ready = true; } }).catch(() => {});
  });
  // vs: '' = all opponent characters; otherwise live numbers from /players/{id}/per-game (character, opponent character, window)
  let vs = $state('');
  $effect(() => { id; vs = ''; });
  let opps = $state<any[]>([]);
  // a counter per request, so a slow answer to an older filter never overwrites a newer one
  let oppsReq = 0, liveReq = 0;
  $effect(() => { if (!ready) return; const n = ++oppsReq; api(`/players/${id}/per-game`, { character: char, stats: 0 }).then((r) => { if (n === oppsReq) opps = (r.opponents as any[]) ?? []; }).catch(() => { if (n === oppsReq) opps = []; }); });
  let live = $state<any>(null);
  let liveBusy = $state(false);
  $effect(() => {
    const n = ++liveReq, v = vs;
    if (!v) { live = null; liveBusy = false; return; }
    liveBusy = true;
    api(`/players/${id}/per-game`, { character: char, opp_character: v, window: win })
      .then((r) => { if (n === liveReq) { live = r.data; liveBusy = false; } })
      .catch(() => { if (n === liveReq) { live = null; liveBusy = false; } });
  });
  const vsLabel = $derived(vs ? ` vs ${vs}` : '');
  const byChar = (p: any) => (char ? (p.by_character ?? []).find((c: any) => c.character === char) : null);
  // the 5 most recent sets on the filter's character (or all), newest first, from the archetype timeline (played order)
  const recentSets = (tl: any[], ch: string) => tl.filter((t) => !ch || t.character === ch).slice(-5).reverse();
  // per_game.per === 'round' since T-181; an older snapshot's numbers are per game
  const unitOf = (pg: any) => (pg?.per === 'round' ? 'round' : 'game');
  const TOC: [string, string][] = [['top', 'Return to top'], ['mr', 'MR over time'], ['per-game', 'Per round average'],
    ['damage', 'Damage taken by situation'], ['hit-confirms', 'Hit confirms'], ['strengths', 'Strengths and leaks']];
  const winPct = (w: number, l: number) => (w + l ? Math.round((100 * w) / (w + l)) + '%' : '—');
  // strengths / leaks window: last 10 sets, last 7 days (before the snapshot was built) or all time
  const WINDOWS: [string, string][] = [['recent10', 'Last 10 sets'], ['last7', 'Last 7 days'], ['all', 'All time']];
  let win = $state('recent10');
  $effect(() => { id; win = 'recent10'; });
  // Per game average + damage pie window (same choices as strengths); all time is the main numbers, the others are
  // per_game.windows (publish 2026-11-28+; older snapshots: all time only)
  // one window drives Per game average and Strengths and leaks (2026-12-08); MR over time keeps its own date range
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
  {@const pg = vs ? live : pgOf(pgAll)}
  {@const rec = vs ? (live ? { sets: live.record.sets, sets_won: live.record.won, games_won: live.record.games_won, games_lost: live.record.games_lost } : { sets: 0, sets_won: 0, games_won: 0, games_lost: 0 })
              : pc ? { sets: pc.sets, sets_won: pc.sets_won, games_won: pc.games_won, games_lost: pc.games_lost } : p}
  {@const ca = pc ? archetypeOf(a.timeline, pc.character) : null}
  {@const arch = ca ? { archetype: ca.archetype, n: ca.n, confidence: ca.confidence, rate: ca.deviation_rate, dev_n: ca.deviation_n }
                    : { archetype: p.archetype, n: p.archetype_n, confidence: p.confidence, rate: p.deviation_rate, dev_n: p.deviation_n }}
  {@const hw = winOf(p)}
  {@const pa = p.player_archetypes ?? []}
  {@const paC = pc ? pa.find((x: any) => x.character === pc.character) : pa[0]}
  {@const line = paC ? (p.by_character ?? []).find((c: any) => c.character === paC.character)?.profile_line : null}
  {@const hb = beatOf(p.how_to_beat)}
  <div id="top" class="anchor"></div>
  <PlayerHeader {p} active="summary" />
  <TocLayout items={TOC.filter(([k]) => (k !== 'damage' || pg?.taken_share?.length) && (k !== 'hit-confirms' || hasConfirms))} sticky>
  <div class="filters sticky-filter">
    {#if (p.by_character ?? []).length > 1}<span class="field"><label class="small" for="char-pick">Character</label>
      <select id="char-pick" bind:value={char}><option value="">All characters</option>{#each p.by_character as c}<option value={c.character}>{c.character} ({c.games} games)</option>{/each}</select></span>{/if}
    {#if opps.length}<span class="field"><label class="small" for="vs-pick">Vs</label>
      <select id="vs-pick" bind:value={vs}><option value="">All characters</option>{#each opps as o}<option value={o.character}>{o.character} ({o.sets} set{o.sets === 1 ? '' : 's'})</option>{/each}</select></span>{/if}
    <span class="field"><label class="small" for="win-pick">Habits from</label>
      <select id="win-pick" bind:value={win}>{#each WINDOWS as [k, l]}<option value={k}>{l}</option>{/each}</select></span>
  </div>
  <nav class="navlinks" aria-label="Sets">
    <a class="navlink primary" href={`/players/${p.player_id}/sets${pc ? `?character=${encodeURIComponent(pc.character)}` : ''}`}>All {pc ? pc.sets : p.sets}{pc ? ` ${pc.character}` : ''} sets <span aria-hidden="true">→</span></a>
    {#each recentSets(a.timeline, pc ? pc.character : '') as t (t.set_key)}
      <a class="navlink" class:won={t.won === 1} class:lost={t.won === 0} href={`/sets/${t.set_key}`}
         aria-label={`${t.won === 1 ? 'Won' : t.won === 0 ? 'Lost' : 'Unfinished'} ${t.games_won ?? '?'}-${t.games_lost ?? '?'} vs ${t.opponent}, ${t.played_date}`}
         title={`${t.played_date}: ${t.won === 1 ? 'won' : t.won === 0 ? 'lost' : 'unfinished'} ${t.games_won ?? '?'}-${t.games_lost ?? '?'} vs ${t.opponent}${pc ? '' : ` (${t.character})`}. Open the set`}><span class="wl">{t.won === 1 ? 'W' : t.won === 0 ? 'L' : '–'}</span> vs {t.opponent} <span class="score">{t.games_won ?? '?'}-{t.games_lost ?? '?'}</span> <span aria-hidden="true">→</span></a>
    {/each}
  </nav>
  {#if vs}<p class="muted small">Record, Per round average and Damage taken{pc ? ` on ${pc.character}` : ''} in games against {vs}{liveBusy ? ' (loading…)' : ''}. MR over time and Strengths and leaks are against all characters.</p>{/if}
  <div class="tiles">
    <div class="card tile"><div class="muted small">Sets</div><div class="v">{rec.sets_won}-{rec.sets - rec.sets_won}</div></div>
    <div class="card tile"><div class="muted small">Games</div><div class="v">{rec.games_won}-{rec.games_lost}</div></div>
    <div class="card tile" title="Sets won out of sets played; games won out of games played under it."><div class="muted small">Sets won</div><div class="v">{winPct(rec.sets_won, rec.sets - rec.sets_won)}</div><div class="muted small">games won {winPct(rec.games_won, rec.games_lost)}</div></div>
    <div class="card tile play" title={paC ? paC.evidence + (paC.override_reason ? ` Reviewer's call: ${paC.override_reason} (the numbers said ${paC.computed}).` : '') : 'A player archetype needs 10+ sets on one character.'}>
      <div class="muted small">Plays as</div>
      <div class="v word">{paC ? paC.archetype + (paC.secondary ? ` / ${paC.secondary}` : '') : (arch.archetype ?? '—')}</div>
      {#if line?.text}<div class="trait" title="The spectra furthest from the middle over these sets (at least 0.75 away, 10+ sets). All scores: the Behavioral Profile tab.">{line.text}</div>{/if}
      <div class="muted small">{#if paC}<Term t="archetype">Archetype</Term>{paC && !pc && pa.length ? ` on ${paC.character}` : ''}, {paC.sets} sets{paC.override_reason ? " · reviewer's call" : ''}.
        {#if arch.archetype}Usual <Term t="set style">set style</Term> {arch.archetype}{arch.rate == null ? '' : `, varies in ${Math.round(arch.rate * 100)}% of sets`}.{/if}
        {:else}Usual <Term t="set style">set style</Term> in {arch.n} of {rec.sets} sets{arch.rate == null ? '' : `, varies in ${Math.round(arch.rate * 100)}%`}. An <Term t="archetype">archetype</Term> needs 10+ sets on one character.{/if}</div></div>
  </div>

  <h2 id="mr" class="anchor">MR over time{pc ? ` on ${pc.character}` : ''}</h2>
  <MrChart pid={p.player_id} character={char} />

  <h2 id="per-game" class="anchor">Per {unitOf(pgAll)} average{pc ? ` on ${pc.character}` : ''}{vsLabel}</h2>
  <p class="muted small">{WINDOWS.find((w) => w[0] === win)?.[1]}{pc ? `, ${pc.character} only` : ''}{vs ? `, games against ${vs} only` : ''}. Change it at the top of the page.</p>
  {#if vs && liveBusy && !live}<Loading />{:else if !vs && !pgAll.windows && pgWin !== 'all'}<p class="muted small">This snapshot only has all-time numbers.</p>{/if}
  {#if pg}
  {#if pg.sets}<p class="muted small">{pg.sets} set{pg.sets === 1 ? '' : 's'}, {pg.first === pg.last ? pg.first : `${pg.first} to ${pg.last}`}</p>{/if}
  {#await bandData then bd}
  {@const band = p.latest_band_label}
  {#each GROUPS as [g, tiles]}
    <h3 class="tgroup">{g}</h3>
    <div class="tiles">
      {#each tiles as [k, l, bk, isPct, tip]}{@const med = medianOf(bd, band, bk)}
        <div class="card tile" title={tip}><div class="muted small">{l}</div><div class="v">{isPct ? pct(pg[k]) : num(pg[k])}</div>
          {#if k === 'anti_air_pct' && pg.jump_ins_free}<div class="muted small">of {pg.jump_ins_free}</div>{/if}
          {#if k === 'whiff_punish_pct' && pg.whiff_chances}<div class="muted small">of {pg.whiff_chances}</div>{/if}
          {#if k === 'lethal_pct' && pg.lethal_chances}<div class="muted small">{pg.lethals_converted} of {pg.lethal_chances}{#if pg.lethal_missed_confirm != null && pg.lethal_chances > pg.lethals_converted}; missed: {pg.lethal_missed_confirm} confirm{pg.lethal_missed_confirm === 1 ? '' : 's'}, {pg.lethal_wrong_route} wrong route{pg.lethal_wrong_route === 1 ? '' : 's'}{/if}</div>{/if}
          {#if med != null}{@const vb = vsBand(k, pg[k], med)}<div class="muted small ref">band median <span class="num">{isPct ? `${Math.round(med)}%` : num(med)}</span>{#if vb}<span class="vb {vb.cls}">{vb.word}{vb.cls === 'good' ? ' (good)' : vb.cls === 'weak' ? ' (work on it)' : ''}</span>{/if}</div>{/if}</div>
      {/each}
    </div>
  {/each}
  {#if band}<p class="muted small">Band median: the middle player in {band}, this player's latest MR band (<a href="/analysis/mr-bands">Stats by MR band</a>). Per {unitOf(pg)} unless it's a %.</p>{/if}
  {/await}
  <p class="muted small">Over {pg.games} games{pg.rounds ? ` (${pg.rounds} rounds)` : ''}{pc && pc.stats_source === 'sets' ? ' (from whole-set stats: these sets were reviewed before per-game stats were kept)' : ''}. Opponents (all time{pc ? ', all characters' : ''}) counter-hit them {num(p.opp_did.counter_hits_taken)}×, anti-aired them {num(p.opp_did.anti_aired)}× and threw them {num(p.opp_did.thrown)}× a game.</p>
  {#if pg.taken_share?.length}
    <h3 id="damage" class="anchor" style="margin-top:16px">Damage taken by situation{pc ? ` on ${pc.character}` : ''}{vsLabel}</h3>
    <DamagePie slices={pg.taken_share} games={pg.games} />
    <p class="muted small">Each situation's part of the damage they took that the analyzer could place, over the sets in this window: share, damage per game and total. Super damage and unclear hits are left out. Hover a row to find its slice.</p>
  {/if}

  {:else}
    {#if !(vs && liveBusy)}<p class="muted">No sets in this window{vs ? ` against ${vs}` : ""}.</p>{/if}
  {/if}

  {#await confirms then hc}{#if hc?.data?.length}
  <h2 id="hit-confirms" class="anchor">Hit confirms{pc ? ` on ${pc.character}` : ''}</h2>
  <ConfirmNumbers chars={hc.data as any[]} only={pc?.character ?? null} filtered={win !== 'all' || !!vs} />
  {/if}{/await}

  <h2 id="strengths" class="anchor">Strengths and leaks{pc && charWin(p) ? ` on ${pc.character}` : ''}</h2>
  {#if pc && !charWin(p)}<p class="muted small">All characters (this snapshot has no per-character strengths yet).</p>{/if}
  {#if hw}
    <p class="muted small">{hw.sets} set{hw.sets === 1 ? '' : 's'}{hw.won != null ? ` (won ${hw.won}, lost ${hw.lost})` : ''}{hw.first ? `, ${hw.first === hw.last ? hw.first : `${hw.first} to ${hw.last}`}` : ''}{hw.games ? ` · ${hw.games} games` : ''}</p>
    <div class="grid">
      <div class="card"><h3>Strengths</h3>{#if points(hw.strengths).length}<ul class="pts">{#each points(hw.strengths) as x}<li>{x}</li>{/each}</ul>{:else}<p class="muted">—</p>{/if}</div>
      <div class="card"><h3>Leaks</h3>{#if points(hw.leaks).length}<ul class="pts">{#each points(hw.leaks) as x}<li>{x}</li>{/each}</ul>{:else}<p class="muted">—</p>{/if}</div>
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
  .tgroup { margin: 14px 0 6px; font-size: var(--fs-body); }
  .ref { margin-top: 2px; }
  @media (max-width: 520px) { .tile.play { grid-column: auto; } }
  .navlinks { display: flex; flex-wrap: wrap; gap: 8px; margin: 14px 0 18px; }
  .navlink { display: inline-flex; align-items: center; gap: 6px; padding: 6px 12px; border: 1px solid var(--line); border-radius: 8px;
             background: var(--panel, transparent); color: var(--fg, inherit); text-decoration: none; font-size: var(--fs-small); font-weight: 600;
             transition: border-color .12s, color .12s, background .12s; }
  .navlink:hover, .navlink:focus-visible { border-color: var(--accent); color: var(--accent); }
  .navlink.primary { border-color: var(--accent); color: var(--accent); }
  .navlink.primary:hover { background: var(--accent); color: var(--panel); }
  .navlink .score { font-family: var(--font-num); font-size: .92em; font-variant-numeric: tabular-nums; color: var(--muted, #777); font-weight: 500; }
  .navlink:hover .score { color: inherit; }
  .pts { margin: 6px 0 0; padding-left: 1.2em; } .pts li { margin: 3px 0; }  .vb { display: block; font-weight: 600; }
  .vb.good { color: var(--ok); }
  .vb.weak { color: var(--bad); }
  .trait { font-weight: 600; margin: 2px 0 4px; }   /* 2026-12-17 (T-75): the trait line under the archetype */
</style>
