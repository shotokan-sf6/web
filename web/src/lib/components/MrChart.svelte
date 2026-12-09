<script lang="ts">
  // MR over time for one player, from reviewed ranked games (GET /players/{id}/mr). One line per character (MR is per
  // character), colours in fixed categorical order by first-played character, so a filter never repaints a line.
  import { api } from '$lib/api';

  // character: set by the page's own character filter (then this chart hides its picker); undefined = the chart's own picker
  let { pid, character = undefined }: { pid: number | string; character?: string } = $props();

  type Pt = { replay_id: string; set_key: string; at: string; character: string; mr: number; mr_after: number; change: number;
              source: string; opponent: string | null; opp_mr: number; won: boolean };
  const PRESETS: [string, string, number | null][] = [
    ['day', 'Last day', 1], ['week', 'Last week', 7], ['month', 'Last month', 30], ['phase', 'Last phase', null],
    ['90', '90 days', 90], ['year', 'Year', 365], ['all', 'All', null]];

  let preset = $state('all');
  let from = $state('');
  let to = $state('');
  let char = $state('');
  $effect(() => { if (character !== undefined) char = character; });
  let all: Pt[] = $state([]);
  let chars: string[] = $state([]);
  let phases: { name?: string; start: string }[] = $state([]);
  let loading = $state(true);
  let error = $state('');

  const iso = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  const lastPhase = $derived([...phases].filter((p) => p.start <= iso(new Date())).sort((a, b) => a.start.localeCompare(b.start)).at(-1));

  function pick(id: string) {
    preset = id;
    const p = PRESETS.find((x) => x[0] === id)!;
    if (id === 'all') { from = ''; to = ''; return; }
    if (id === 'phase') { from = lastPhase?.start ?? ''; to = ''; return; }
    const d = new Date(); d.setDate(d.getDate() - (p[2] as number));
    from = iso(d); to = '';
  }

  $effect(() => {
    const id = pid;
    loading = true; error = '';
    api(`/players/${id}/mr`).then((r: any) => {
      all = r.data; chars = (r.characters as string[]) ?? []; phases = (r.phases as any[]) ?? []; loading = false;
    }).catch((e) => { error = String(e?.message ?? e); loading = false; });
  });

  // light / dark categorical slots 1-3 (validated all-pairs in both modes); more characters fold onto a neutral
  const SLOT = ['var(--mr-s1)', 'var(--mr-s2)', 'var(--mr-s3)'];
  const color = (c: string) => SLOT[chars.indexOf(c)] ?? 'var(--muted)';

  const pts = $derived(all.filter((p) => (!char || p.character === char) && (!from || p.at.slice(0, 10) >= from) && (!to || p.at.slice(0, 10) <= to)));
  const series = $derived(chars.filter((c) => pts.some((p) => p.character === c)).map((c) => ({ c, pts: pts.filter((p) => p.character === c) })));

  let w = $state(640);
  const H = 260, M = { t: 12, r: 16, b: 28, l: 46 };
  const W = $derived(Math.max(240, w - 34));   // card padding
  // x is the game number, not time: every game gets the same width, so long gaps between sessions don't stretch the
  // line and busy days don't squash it. Slot 0 is the MR before the first game in range; game i ends at slot i + 1.
  const t = (s: string) => new Date(s.replace(' ', 'T')).getTime();
  const idx = $derived(new Map(pts.map((p, i) => [p, i])));
  const n = $derived(pts.length);
  const yv = $derived(pts.flatMap((p) => [p.mr, p.mr_after]));
  const ylo = $derived(yv.length ? Math.floor((Math.min(...yv) - 10) / 25) * 25 : 0);
  const yhi = $derived(yv.length ? Math.ceil((Math.max(...yv) + 10) / 25) * 25 : 1);
  const sx = (slot: number) => M.l + (n ? (slot / n) * (W - M.l - M.r) : (W - M.l - M.r) / 2);
  const sy = (v: number) => M.t + (1 - (v - ylo) / (yhi - ylo || 1)) * (H - M.t - M.b);
  const yticks = $derived.by(() => { const step = Math.max(25, Math.ceil((yhi - ylo) / 5 / 25) * 25); const o = []; for (let v = ylo; v <= yhi; v += step) o.push(v); return o; });
  const span = $derived(pts.length > 1 ? t(pts[n - 1].at) - t(pts[0].at) : 0);
  const fmtDay = (ms: number) => new Date(ms).toLocaleDateString(undefined, { month: 'short', day: 'numeric', ...(span > 300 * 864e5 ? { year: '2-digit' } : {}) });
  // where each day starts (slot i = before game i); faint lines there when there aren't too many to read
  const dayStarts = $derived.by(() => {
    const o: number[] = n ? [0] : [];
    for (let i = 1; i < n; i++) if (pts[i].at.slice(0, 10) !== pts[i - 1].at.slice(0, 10)) o.push(i);
    return o;
  });
  const dayBreaks = $derived(dayStarts.length <= 41 ? dayStarts.slice(1) : []);
  // date labels at the start of each day, skipping any that would sit within 70px of the one before
  const xticks = $derived.by(() => {
    const o: { slot: number; label: string }[] = [];
    let lastX = -Infinity;
    for (const sl of dayStarts) {
      const x = sx(sl);
      if (x - lastX >= 70) { o.push({ slot: sl, label: fmtDay(t(pts[sl].at)) }); lastX = x; }
    }
    return o;
  });
  // each series: its first MR before the first game, then MR after every game
  const path = (s: { pts: Pt[] }) => {
    const p = s.pts; if (!p.length) return '';
    let d = `M${sx(idx.get(p[0])!).toFixed(1)},${sy(p[0].mr).toFixed(1)}`;
    // a break where games on another character come between (2026-12-09): a flat line across them read as games played
    let prev = idx.get(p[0])!;
    for (const q of p) {
      const j = idx.get(q)!;
      if (j > prev + 1) d += ` M${sx(j).toFixed(1)},${sy(q.mr).toFixed(1)}`;
      d += ` L${sx(j + 1).toFixed(1)},${sy(q.mr_after).toFixed(1)}`;
      prev = j;
    }
    return d;
  };

  let hx: number | null = $state(null);
  const hover = $derived.by(() => {
    if (hx == null || !pts.length) return null;
    // nearest game end (slot i + 1 for game i)
    const k = Math.max(0, Math.min(n - 1, Math.round(((hx - M.l) / (W - M.l - M.r || 1)) * n) - 1));
    const best = pts[k];
    // one row per series: that series' latest game at or before the hovered game
    const rows = series.map((s) => ({ c: s.c, p: [...s.pts].reverse().find((q) => idx.get(q)! <= k) })).filter((r) => r.p);
    return { x: sx(k + 1), at: best.at, game: k + 1, rows };
  });
  function move(e: PointerEvent) {
    const r = (e.currentTarget as SVGRectElement).getBoundingClientRect();
    hx = e.clientX - r.left + M.l;
  }
  const sign = (n: number) => (n > 0 ? `+${n}` : `${n}`);
  const first = $derived(pts[0]);
  const last = $derived(pts[pts.length - 1]);
</script>

<div class="filters" role="group" aria-label="MR date range">
  {#each PRESETS as [id, label]}
    <button class="preset" class:on={preset === id} aria-pressed={preset === id} disabled={id === 'phase' && !lastPhase}
            title={id === 'phase' ? (lastPhase ? `${lastPhase.name ?? 'Phase'} from ${lastPhase.start}` : 'No phase dates set (publish config "phases")') : ''}
            onclick={() => pick(id)}>{label}</button>
  {/each}
  <label class="small" for="mr-from">From</label><input id="mr-from" type="date" bind:value={from} oninput={() => (preset = 'custom')} />
  <label class="small" for="mr-to">To</label><input id="mr-to" type="date" bind:value={to} oninput={() => (preset = 'custom')} />
  {#if chars.length > 1 && character === undefined}
    <select bind:value={char} aria-label="Character"><option value="">All characters</option>{#each chars as c}<option value={c}>{c}</option>{/each}</select>
  {/if}
</div>

<div class="card mr" class:dim={loading} bind:clientWidth={w}>
  {#if error}<p class="muted">Couldn't load MR: {error}</p>
  {:else if !pts.length}<p class="muted">{loading ? 'Loading…' : 'No reviewed ranked games with MR in this range.'}</p>
  {:else}
    <div class="head small">
      {#if series.length === 1}<span class="muted">{series[0].c} MR</span>{/if}
      <span><b class="num">{last.mr_after}</b> <span class="muted">now{last.character && !character ? ` on ${last.character}` : ""}</span> · <span class={last.mr_after - first.mr >= 0 ? 'ok' : 'bad'}>{sign(last.mr_after - first.mr)}</span> <span class="muted">over {pts.length} games</span></span>
    </div>
    <svg width={W} height={H} role="img" aria-label="MR over time">
      {#each yticks as v}<line x1={M.l} x2={W - M.r} y1={sy(v)} y2={sy(v)} class="grid" /><text x={M.l - 6} y={sy(v) + 4} class="tick" text-anchor="end">{v}</text>{/each}
      {#each dayBreaks as b}<line x1={sx(b)} x2={sx(b)} y1={M.t} y2={H - M.b} class="day" />{/each}
      {#each xticks as x}<text x={sx(x.slot)} y={H - 8} class="tick" text-anchor="start">{x.label}</text>{/each}
      {#each series as s}<path d={path(s)} fill="none" stroke={color(s.c)} stroke-width="2" stroke-linejoin="round" stroke-linecap="round" />{/each}
      {#if hover}
        <line x1={hover.x} x2={hover.x} y1={M.t} y2={H - M.b} class="cross" />
        {#each hover.rows as r}<circle cx={hover.x} cy={sy(r.p!.mr_after)} r="4" fill={color(r.c)} stroke="var(--panel)" stroke-width="2" />{/each}
      {/if}
      <rect x={M.l} y={M.t} width={Math.max(0, W - M.l - M.r)} height={H - M.t - M.b} fill="transparent" role="presentation"
            onpointermove={move} onpointerleave={() => (hx = null)} />
    </svg>
    {#if hover}
      <div class="tip small" style:left={`${Math.max(0, Math.min(hover.x + 12, W - 200))}px`}>
        <div class="muted">Game {hover.game} of {n} · {hover.at}</div>
        {#each hover.rows as r}
          <div class="row"><span class="key" style:background={color(r.c)}></span><b class="num">{r.p!.mr_after}</b>
            <span class={r.p!.change >= 0 ? 'ok' : 'bad'}>{sign(r.p!.change)}</span>
            <span class="muted">{series.length > 1 ? r.c + ' · ' : ''}{r.p!.won ? 'W' : 'L'} vs {r.p!.opponent ?? '?'} ({r.p!.opp_mr})</span></div>
        {/each}
      </div>
    {/if}
    {#if series.length > 1}
      <!-- per character: latest MR and the peak in this window (2026-12-09) -->
      <div class="legend small">{#each series as s}<span><span class="key" style:background={color(s.c)}></span>{s.c} <b class="num">{s.pts[s.pts.length - 1].mr_after}</b>
        <span class="muted">peak <span class="num">{Math.max(...s.pts.map((q) => q.mr_after))}</span>, {s.pts.length} game{s.pts.length === 1 ? '' : 's'}</span></span>{/each}</div>
    {/if}
    <details class="small"><summary>Table</summary>
      <div class="wrap"><table><thead><tr><th>When</th><th>Character</th><th>Opponent</th><th class="n">Before</th><th class="n">Change</th><th class="n">After</th><th>Source</th></tr></thead>
        <tbody>{#each [...pts].reverse() as p}<tr><td>{p.at}</td><td>{p.character}</td><td><a href={`/sets/${p.set_key}`}>{p.won ? 'W' : 'L'} vs {p.opponent ?? '?'}</a> ({p.opp_mr})</td>
          <td class="n">{p.mr}</td><td class="n {p.change >= 0 ? 'ok' : 'bad'}">{sign(p.change)}</td><td class="n">{p.mr_after}</td><td class="muted">{p.source}</td></tr>{/each}</tbody></table></div>
    </details>
  {/if}
</div>
<p class="muted small">One step per game: games are evenly spaced whatever the time between them, and dotted lines mark a new day. From reviewed ranked games only (sets in this database), so matches that weren't reviewed don't show. Each game's change comes from the next game's MR, or for a set's last game from the ranked MR formula (each game puts 16 MR at stake, split by each player's chance to win).</p>

<style>
  /* characters take the categorical slots, not the player colours (Hadoken Blue / Shoryuken Orange mean P1 / P2 on set pages; 2026-12-09) */
  .mr { position: relative; padding: 12px 16px; --mr-s1: var(--c1); --mr-s2: var(--c2); --mr-s3: var(--c3); }
  .dim { opacity: .55; }
  .head { display: flex; gap: 14px; margin-bottom: 4px; }
  svg { display: block; overflow: visible; }
  .grid { stroke: var(--line); stroke-width: 1; }
  .tick { fill: var(--muted); font-family: var(--font-num); font-size: var(--fs-chart); }
  .cross { stroke: var(--muted); stroke-width: 1; }
  .day { stroke: var(--line); stroke-width: 1; stroke-dasharray: 2 3; }
  .tip { position: absolute; top: 34px; background: var(--panel); border: 1px solid var(--line); border-radius: 8px; padding: 6px 9px; pointer-events: none; min-width: 200px; box-shadow: 0 2px 8px rgb(0 0 0 / .08); }
  .row { display: flex; gap: 6px; align-items: center; }
  .key { display: inline-block; width: 12px; height: 2px; border-radius: 1px; margin-right: 4px; vertical-align: middle; }
  .legend { display: flex; gap: 14px; margin-top: 4px; }
  .preset:disabled { opacity: .45; cursor: default; }
  details { margin-top: 8px; }
</style>
