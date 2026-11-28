<script lang="ts">
  // Game win rates per character the player used (GET /players/{id}/winrates): against the opponent's MR in
  // 100-point bands (only bands with games) and against each opponent character. "All characters" sums every
  // character's games into one block (2026-11-28); picking a character shows that character's own tables.
  import { api } from '$lib/api';
  import Pager from '$lib/components/Pager.svelte';

  let { pid }: { pid: number | string } = $props();

  type Row = { games: number; won: number; lost: number; win_pct: number | null };
  type Band = Row & { band: string; mr_from: number };
  type Opp = Row & { opp_character: string };
  type H2H = Row & { opp_id: number; name: string; sets: [string, number | null][]; sets_won: number; sets_lost: number; last_played: string };
  type Char = Row & { character: string; by_mr: Band[]; mr_games: number; by_opponent_character: Opp[]; by_opponent?: H2H[] };

  let ranked = $state(false);
  let chars: Char[] = $state([]);
  let pick = $state('');
  let loading = $state(true);
  let error = $state('');
  const SMALL = 5;   // fewer games than this: shown dimmed, too few to read much into

  $effect(() => {
    const id = pid, ctx = ranked ? 'ranked' : undefined;
    loading = true; error = '';
    api(`/players/${id}/winrates`, { context: ctx }).then((r: any) => {
      chars = r.data; loading = false;
      if (!chars.some((c) => c.character === pick)) pick = '';
    }).catch((e: any) => { error = String(e?.message ?? e); loading = false; });
  });

  // sum rows that share a key across characters, with the win % recomputed from the totals
  const pctOf = (w: number, g: number) => (g ? Math.round((100 * w) / g) : null);
  function merge<T extends Row>(lists: T[][], key: (r: T) => string): T[] {
    const m = new Map<string, T>();
    for (const r of lists.flat()) {
      const k = key(r), cur = m.get(k);
      if (!cur) m.set(k, { ...r });
      else { cur.games += r.games; cur.won += r.won; cur.lost += r.lost; }
    }
    return [...m.values()].map((r) => ({ ...r, win_pct: pctOf(r.won, r.games) }));
  }
  // head to head across characters: games summed, sets de-duplicated by set key (a set with a character switch counts once)
  function mergeH2H(lists: H2H[][]): H2H[] {
    const m = new Map<number, H2H & { _sets: Map<string, number | null> }>();
    for (const r of lists.flat()) {
      let cur = m.get(r.opp_id);
      if (!cur) { cur = { ...r, games: 0, won: 0, lost: 0, _sets: new Map() }; m.set(r.opp_id, cur); }
      cur.games += r.games; cur.won += r.won; cur.lost += r.lost;
      for (const [k, w] of r.sets) cur._sets.set(k, w);
      if (r.last_played > cur.last_played) cur.last_played = r.last_played;
    }
    return [...m.values()].map(({ _sets, ...r }) => {
      const v = [..._sets.values()];
      return { ...r, sets: [..._sets.entries()], sets_won: v.filter((x) => x === 1).length, sets_lost: v.filter((x) => x === 0).length, win_pct: pctOf(r.won, r.games) };
    });
  }
  const total = $derived.by((): Char | null => {
    if (chars.length < 2) return null;
    const games = chars.reduce((s, c) => s + c.games, 0), won = chars.reduce((s, c) => s + c.won, 0);
    return { character: 'All characters', games, won, lost: games - won, win_pct: pctOf(won, games),
      mr_games: chars.reduce((s, c) => s + c.mr_games, 0),
      by_mr: merge(chars.map((c) => c.by_mr), (b) => b.band).sort((a, b) => a.mr_from - b.mr_from),
      by_opponent_character: merge(chars.map((c) => c.by_opponent_character), (o) => o.opp_character)
        .sort((a, b) => b.games - a.games || a.opp_character.localeCompare(b.opp_character)),
      by_opponent: mergeH2H(chars.map((c) => c.by_opponent ?? [])) };
  });
  // head to head: opponents A-Z (case-insensitive), 25 a page; back to page 1 when the filters change
  const H2H_PER = 25;
  let h2hPage = $state(1);
  $effect(() => { pid; ranked; pick; h2hPage = 1; });
  const byName = (xs: H2H[]) => [...xs].sort((a, b) => a.name.localeCompare(b.name, undefined, { sensitivity: 'base' }) || a.opp_id - b.opp_id);
  const h2hPageOf = (xs: H2H[]) => {
    const pages = Math.max(1, Math.ceil(xs.length / H2H_PER)), page = Math.min(h2hPage, pages);
    return { rows: byName(xs).slice((page - 1) * H2H_PER, page * H2H_PER), page: { page, per_page: H2H_PER, total: xs.length, pages } };
  };
  const shown = $derived(pick ? chars.filter((c) => c.character === pick) : total ? [total] : chars);
</script>

<div class="filters sticky-filter">
  <button class="preset" class:on={!ranked} onclick={() => (ranked = false)}>All reviewed games</button>
  <button class="preset" class:on={ranked} onclick={() => (ranked = true)}>Ranked only</button>
  {#if chars.length > 1}
    <label class="small" for="wr-char" style="margin-left:8px">Character</label>
    <select id="wr-char" bind:value={pick}><option value="">All characters</option>{#each chars as c}<option value={c.character}>{c.character} ({c.games} games)</option>{/each}</select>
  {/if}
</div>

{#if loading}<p class="muted small">Loading…</p>
{:else if error}<p class="bad small">{error}</p>
{:else if !chars.length}<p class="muted">No decided games yet.</p>
{:else}
  {#each shown as c (c.character)}
    {#if chars.length > 1}<h3 style="margin-top:14px">{c.character} <span class="muted small">{c.won}-{c.lost} in games ({c.win_pct}%){c === total ? ` · ${chars.map((x) => x.character).join(' + ')}` : ''}</span></h3>{/if}
    {@const hp = h2hPageOf(c.by_opponent ?? [])}
    <div class="card">
      <h3>vs opponent MR</h3>
      {#if c.by_mr.length}
        <table><thead><tr><th>Opponent MR</th><th class="n">Games</th><th class="n">W-L</th><th class="n">Win %</th><th style="width:34%"></th></tr></thead>
          <tbody>{#each c.by_mr as b (b.band)}
            <tr class:dim={b.games < SMALL} title={`${b.won} won, ${b.lost} lost vs opponents at ${b.band} MR`}>
              <td>{b.band}</td><td class="n">{b.games}</td><td class="n">{b.won}-{b.lost}</td><td class="n">{b.win_pct}%</td>
              <td><div class="bar"><div class="fill" style:width={`${b.win_pct}%`}></div><div class="mid"></div></div></td></tr>
          {/each}</tbody></table>
        <p class="muted small">{c.mr_games} of {c.games} games had an opponent MR (Master rank, ranked).</p>
      {:else}<p class="muted small">No games against an opponent with an MR.</p>{/if}
    </div>
    <div class="grid pair">
      <div class="card">
        <h3>vs character</h3>
        <table><thead><tr><th>Opponent</th><th class="n">Games</th><th class="n">W-L</th><th class="n">Win %</th><th style="width:34%"></th></tr></thead>
          <tbody>{#each c.by_opponent_character as o (o.opp_character)}
            <tr class:dim={o.games < SMALL} title={`${o.won} won, ${o.lost} lost vs ${o.opp_character}`}>
              <td>{o.opp_character}</td><td class="n">{o.games}</td><td class="n">{o.won}-{o.lost}</td><td class="n">{o.win_pct}%</td>
              <td><div class="bar"><div class="fill" style:width={`${o.win_pct}%`}></div><div class="mid"></div></div></td></tr>
          {/each}</tbody></table>
      </div>
      {#if c.by_opponent?.length}
        <div class="card">
          <h3>Head to head</h3>
          <div class="wrap"><table><thead><tr><th>Opponent</th><th class="n">Sets W-L</th><th class="n">Games W-L</th><th class="n">Win %</th><th style="width:28%"></th><th class="icon">h2h notes</th></tr></thead>
            <tbody>{#each hp.rows as o (o.opp_id)}
              <tr class:dim={o.games < SMALL} title={`${o.sets_won} sets won, ${o.sets_lost} lost; ${o.won} games won, ${o.lost} lost vs ${o.name}${o.sets.length > o.sets_won + o.sets_lost ? ` (${o.sets.length - o.sets_won - o.sets_lost} unfinished)` : ''}`}>
                <td><a href={`/h2h/${pid}/${o.opp_id}`}>{o.name}</a></td><td class="n">{o.sets_won}-{o.sets_lost}</td><td class="n">{o.won}-{o.lost}</td><td class="n">{o.win_pct}%</td>
                <td><div class="bar"><div class="fill" style:width={`${o.win_pct}%`}></div><div class="mid"></div></div></td>
                <td class="icon"><a class="open" href={`/h2h/${pid}/${o.opp_id}`} title={`Open the head to head with ${o.name}`}><img src="/catnote.png" width="28" height="27" alt={`Open the head to head with ${o.name}`} /></a></td></tr>
            {/each}</tbody></table></div>
          <Pager page={hp.page} onpage={(n) => (h2hPage = n)} />
          <p class="muted small">Opponents A-Z. Unfinished sets count in games but not in sets. Click a name for the full head to head.</p>
        </div>
      {/if}
    </div>
  {/each}
  <p class="muted small">Win rate in games (a character switch inside a set counts each game under the character used). Dimmed: fewer than {SMALL} games. The line marks 50%.</p>
{/if}

<style>
  .preset { font: inherit; font-size: .85rem; color: var(--fg); background: var(--panel); border: 1px solid var(--line); border-radius: 999px; padding: 4px 11px; cursor: pointer; }
  .preset.on { background: var(--chip); border-color: var(--muted); font-weight: 600; }
  .bar { position: relative; height: 10px; background: var(--chip); border-radius: 5px; overflow: hidden; }
  .fill { position: absolute; inset: 0 auto 0 0; background: var(--accent); opacity: .75; }
  .mid { position: absolute; left: 50%; top: 0; bottom: 0; width: 1px; background: var(--muted); }
  tr.dim td { opacity: .55; }
  th.icon, td.icon { width: 1%; white-space: nowrap; text-align: center; padding: 3px 10px; }
  tr.dim td.icon { opacity: 1; }
  .open { display: inline-block; border-radius: 6px; line-height: 0; border: 1px solid transparent; transition: border-color .12s, transform .12s; }
  .open img { display: block; border-radius: 5px; }
  .open:hover, .open:focus-visible { border-color: var(--accent); transform: scale(1.08); }
  .pair { margin-top: var(--gap); align-items: start; }
</style>
