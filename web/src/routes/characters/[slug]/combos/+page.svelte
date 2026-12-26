<script lang="ts">
  // The Combo routes tab (T-131, 2026-12-18; it was /characters/{slug}, whose old #anchors the Frame data tab sends here).
  // One character's combo sheet (GET /characters/{slug}): efficient routes by starter, start condition and position,
  // side-switch utility routes, and lethal routes by Drive budget. Starters whose route continues the same way share a row.
  import { page } from '$app/state';
  import { tick } from 'svelte';
  import { api } from '$lib/api';
  import Loading from '$lib/components/Loading.svelte';
  let slug = $derived(page.params.slug ?? '');
  // a 404 (no combo sheet for this character) is "not enough data yet", like a sheet without routes
  let data = $derived(api(`/characters/${slug}`).catch((e) => { if (e?.status === 404) return null; throw e; }));
  // routes in the sheet's tables (most-used, efficient and lethal); none = not enough data yet
  const count = (v: any): number => (Array.isArray(v) ? v.length : v && typeof v === 'object' ? Object.values(v).reduce((a: number, x) => a + count(x), 0) : 0);
  const routes = (d: any) => count(d?.common) + count(d?.efficient) + (d?.lethal ? Object.values(d.lethal).reduce((a: number, rows: any) => a + (rows ?? []).reduce((b: number, x: any) => b + (x.entries?.length ?? 0), 0), 0) : 0);
  // the sections render after the sheet loads, so an anchor in the link (#lethal) is scrolled to then
  $effect(() => {
    const h = page.url.hash;
    if (!h) return;
    data.then(async () => { await tick(); document.getElementById(decodeURIComponent(h.slice(1)))?.scrollIntoView(); }).catch(() => {});
  });

  const POS = [['midscreen', 'Midscreen'], ['corner', 'Corner only routes']];
  const CELLS = [['clean', 'Clean hit'], ['ch', 'Counter hit'], ['pcdr', 'Punish counter / Drive Rush']];
  const ALL = [['all', '']];
  const NEED: Record<string, string> = { natural: '', 'jump-in': '', CH: 'needs counter hit', PC: 'needs punish counter or Drive Rush', 'DR/meaty': 'needs Drive Rush or meaty' };
  // the cell's own condition isn't repeated as a tag: only a need beyond it is shown
  const COVERS: Record<string, string[]> = { clean: ['natural', 'jump-in'], ch: ['natural', 'jump-in', 'CH'], pcdr: ['natural', 'jump-in', 'CH', 'PC', 'DR/meaty'] };
  const need = (cell: string, rq: string) => (cell === 'all' || COVERS[cell].includes(rq) ? '' : NEED[rq]);
  const STARTS = [['clean', 'Clean-hit starts'], ['ch', 'Counter-hit starts (first link needs +2)'], ['pc', 'Punish counter / Drive Rush starts (first link needs +4)']];
  // ≈ when the damage shown was converted with the 20% counter bonus rather than seen on that kind of hit
  const est = (s: any, sk: string) => (s.n_clean == null ? '' : sk === 'clean' ? (s.n_clean ? '' : '≈') : (s.n_ch + s.n_pc ? '' : '≈'));
  const n = (v: number | null | undefined) => (v == null ? '—' : Math.round(v).toLocaleString());
  const res = (g: any) => [g.drive ? `${+g.drive.toFixed(1)} Drive` : '', g.super ? `${g.super} super` : ''].filter(Boolean).join(' + ') || 'none';
  // the resource a route spends: Mai's flame stocks, or Ryu's Denjin Charge (one at most, so no count; T-242)
  let denjin = $derived(slug === 'ryu');
  const stockChip = (k: number) => (denjin ? 'Denjin' : `${k} stock${k > 1 ? 's' : ''}`);
  let stockTitle = $derived(denjin ? 'uses the Denjin Charge' : 'flame stocks the route spends (powered specials)');
  const adv = (v: number | null | undefined) => (v == null ? '—' : (v > 0 ? '+' : '') + Math.round(v));
</script>

{#snippet effTables(E: any, stock: boolean)}
  {#each POS as [pk, pl]}
    <h3>{pl}</h3>
    {#each CELLS as [ck, cl]}
      {@const gs = E[pk][ck]}
      <h4>{cl}</h4>
      {#if !gs.length}<p class="muted small">{stock ? (pk === 'corner' ? 'No corner only stock route.' : 'No stock route beats the routes without stocks here.') : pk === 'corner' ? 'No corner only route: the midscreen routes are the best here too.' : 'No route with 3+ uses here yet.'}</p>{:else}
      <div class="card flush"><div class="wrap"><table>
        <thead><tr><th>Starter</th><th>Then</th><th class="n">Damage</th><th class="n">Net</th><th class="n">Carry</th><th class="n">Oki</th><th>Spends</th><th class="n">Uses</th></tr></thead>
        <tbody>{#each gs as g}
          <tr>
            <td>{#each g.starters as s}<div class="st">{s.starter}</div>{/each}</td>
            <td class="route">… &gt; {g.after}
              {#if need(ck, g.requires)}<span class="chip warn">{need(ck, g.requires)}</span>{/if}
              {#if g.standing_only}<span class="chip warn">standing only</span>{/if}{#if g.stocks}<span class="chip" title={stockTitle}>{stockChip(g.stocks)}</span>{/if}{#if g.crouch_alt}<span class="chip alt" title="the best route from this starter that also works on a crouching opponent (the one above is standing only)">vs crouching</span>{/if}
              {#if g.low_starter}<span class="chip">low starter</span>{/if}
              {#if g.starters.some((s: any) => s.few_uses)}<span class="chip few" title="fewer than 3 uses in this spot: the best route seen so far">few uses</span>{/if}
              {#if g.starters[0].side_switch >= 50}<span class="chip">side switch</span>{/if}</td>
            <td class="n">{#each g.starters as s}<div>{n(s.damage)}</div>{/each}</td>
            <td class="n">{#each g.starters as s}<div>{n(s.net)}</div>{/each}</td>
            <td class="n">{g.starters[0].carry?.toFixed(1) ?? '—'}</td>
            <td class="n">{adv(g.starters[0].kd_adv)}</td>
            <td>{res(g)}</td>
            <td class="n">{#each g.starters as s}<div>{s.n}</div>{/each}</td>
          </tr>
        {/each}</tbody></table></div></div>
      {/if}
    {/each}
  {/each}
{/snippet}

{#snippet commonTables(CM: any, kind: string, cells: any = CELLS, positions: any = POS)}
  {#each positions as [pk, pl]}
    <h3>{pl}</h3>
    {#each cells as [ck, cl]}
      {@const lst = CM?.[pk]?.[ck] ?? []}
      {#if cl}<h4>{cl}</h4>{/if}
      {#if !lst.length}<p class="muted small">{pk === 'corner' ? 'No corner only route: the midscreen routes are the ones used here too.' : kind === 'main' ? 'No route with 2+ uses here yet.' : 'None seen with 2+ uses yet.'}</p>{:else}
      <div class="card flush"><div class="wrap"><table>
        <thead><tr><th>Starter</th><th>Then</th><th class="n">Uses</th><th class="n" title="median damage">Damage</th><th class="n" title="frame advantage when both players are free">Oki</th><th>Spends</th></tr></thead>
        <tbody>{#each lst as s}
          {#each s.routes as r, i}
            <tr class:first={i === 0}>
              <td>{#if i === 0}<b>{s.starter}</b><div class="muted small">{s.n} combos</div>{/if}</td>
              <td class="route">… &gt; {r.after}
                {#if need(ck, r.requires)}<span class="chip warn">{need(ck, r.requires)}</span>{/if}
                {#if r.standing_only}<span class="chip warn" title="a move here whiffs on a crouching opponent and nothing before it forces stand">standing only</span>{/if}
                {#if r.crouch_alt}<span class="chip alt" title="the starter's most-used route that also works on a crouching opponent">vs crouching</span>{/if}
                {#if r.stocks}<span class="chip" title={stockTitle}>{stockChip(r.stocks)}</span>{/if}
                {#if pk === 'corner' && r.corner_only}<span class="chip" title="the ender needs the opponent at the wall">needs the wall</span>{/if}</td>
              <td class="n">{r.n}</td>
              <td class="n">{n(r.damage)}</td>
              <td class="n">{adv(r.kd_adv)}</td>
              <td>{res(r)}</td>
            </tr>
          {/each}
        {/each}</tbody></table></div></div>
      {/if}
    {/each}
  {/each}
{/snippet}


{#snippet lethalTables(LT: any, stock: boolean)}
  {#each POS as [pk, pl]}
    {@const rows = LT?.[pk] ?? []}
    <h3>{pl}</h3>
    {#if !rows.length}<p class="muted small">{pk === 'corner' ? 'No corner only route: the midscreen routes do the most here too.' : 'No route that spends a super and 4-6 Drive from a light, medium or heavy normal yet.'}</p>{:else}
    <div class="card flush"><div class="wrap"><table>
      <thead><tr><th>Spends</th><th>Starts with</th><th>Starter</th><th>Then</th><th class="n">Normal hit</th><th class="n">Punish counter</th><th class="n">Uses</th><th class="n">Killed</th></tr></thead>
      <tbody>{#each rows as r}
        {#each r.entries as e, i}
          <tr class:first={i === 0}>
            <td>{#if i === 0}<b>{r.sup_label}</b><div class="muted small">{r.dcat_label}</div>{/if}</td>
            <td>{e.strength_label}</td>
            <td class="st">{e.starter}</td>
            <td class="route">… &gt; {e.after}
              {#if e.needs_pc}<span class="chip warn">needs punish counter or Drive Rush</span>{/if}
              {#if e.standing_only}<span class="chip warn">standing only</span>{/if}
              {#if e.stocks}<span class="chip" title={stockTitle}>{stockChip(e.stocks)}</span>{/if}
              {#if pk === 'corner' && e.corner_only}<span class="chip">needs the wall</span>{/if}</td>
            <td class="n">{e.normal == null ? '—' : (e.est_normal ? '≈' : '') + n(e.normal)}</td>
            <td class="n">{e.pc == null ? '—' : (e.est_pc ? '≈' : '') + n(e.pc)}</td>
            <td class="n">{e.n}</td>
            <td class="n">{e.kills}</td>
          </tr>
        {/each}
      {/each}</tbody></table></div></div>
    {/if}
  {/each}
{/snippet}

{#await data}<Loading what="the combo routes" />{:then r}
  {#if !r?.data || !r.data.combos || !routes(r.data)}
  <div class="notice"><b>Not enough data yet.</b> There aren't enough reviewed combos for this character to rank routes: they show here once more sets are reviewed.</div>
  {:else}
  {@const d = r.data}
  <p class="muted">From {d.combos.toLocaleString()} {d.char} combos in the reviewed sets. Common starters:
    {#each d.starters as s}<span class="chip">{s.starter} <span class="muted">{s.n}</span></span>{/each}</p>

  <nav class="toc small">
    <a href="#combos">Combos</a>{#if d.drive_impact} · <a href="#drive-impact">Drive Impact</a>{/if}{#if d.jump} · <a href="#jump">{d.jump.label}</a>{/if} · <a href="#side-switch">Utility: side switch</a> · <a href="#lethal">Lethal</a>{#if d.install} · <a href="#install">{d.install.label}</a>{/if}{#if d.stocks} · <a href="#stocks">{d.stocks.label}</a>{/if} · <a href="#how">How it's measured</a>
  </nav>

  <h2 id="combos">Combos</h2>
  <p class="muted small">The {d.char} players in the reviewed sets: for each kind of hit, the five most-used starters and their two or three most-used routes (3+ hits, 2+ uses). Routes whose first link doesn't work on that kind of hit are left out. A standing-only route with nothing that forces stand shows with the starter's most-used route that also works on crouchers. Corner only routes are the ones used from the corner that the midscreen list doesn't already have and that need the wall or do more damage there.</p>
  {@render commonTables(d.common, 'main')}

  {#if d.drive_impact}
  <h2 id="drive-impact">{d.drive_impact.label}</h2>
  <p class="muted small">Combos off a Drive Impact, and combos off a stun whatever starts them (the Drive Impact that stuns a burned-out opponent who blocked isn't a hit itself), from {d.drive_impact.combos.toLocaleString()} of them. They're kept out of the lists above. Split by what the Drive Impact did (a stun needs a wall splat with no Drive left, so stuns and wall splats are always at the wall); most-used starters and routes, with routes seen once listed too. Combos that killed aren't counted here.</p>
  {#each d.drive_impact.types as t}
    <h3>{t.label} <span class="muted small">{t.combos} combos</span></h3>
    {@render commonTables(t.common, 'di', ALL, t.at_wall ? [['midscreen', 'At the wall']] : POS)}
  {/each}
  {/if}

  {#if d.jump}
  <h2 id="jump">{d.jump.label}</h2>
  <p class="muted small">Combos that start with a jump attack (jump normals and air specials), from {d.jump.combos.toLocaleString()} of them. They're kept out of the list above. Same rules: most-used starters and routes, corner only routes, a crouching alternative, and the lethal routes from a light, a medium and a heavy jump button.</p>
  {@render commonTables(d.jump.common, 'jump')}
  <h3>Lethal from a jump</h3>
  {@render lethalTables(d.jump.lethal, true)}
  {/if}

  <h2 id="side-switch">Utility: side switch</h2>
  <p class="muted small">Routes that swap sides when {d.char} starts with their own back to the wall: a way out of the corner. The score doesn't count the corner escape itself, so these sit apart. Other setups will be added here.</p>
  {#if !d.utility.side_switch.length}<p class="muted small">No side-switch route with 3+ uses from the corner yet.</p>{:else}
  <div class="card flush"><div class="wrap"><table>
    <thead><tr><th>Starter</th><th>Then</th><th class="n">Damage</th><th class="n">Net</th><th class="n">Oki</th><th>Spends</th><th class="n">Switched</th><th class="n">Uses</th></tr></thead>
    <tbody>{#each d.utility.side_switch as g}
      <tr>
        <td>{#each g.starters as s}<div class="st">{s.starter}</div>{/each}</td>
        <td class="route">… &gt; {g.after}{#if NEED[g.requires]}<span class="chip warn">{NEED[g.requires]}</span>{/if}{#if g.standing_only}<span class="chip warn">standing only</span>{/if}{#if g.stocks}<span class="chip" title={stockTitle}>{stockChip(g.stocks)}</span>{/if}{#if g.crouch_alt}<span class="chip alt" title="the best route from this starter that also works on a crouching opponent (the one above is standing only)">vs crouching</span>{/if}{#if g.starters.some((s: any) => s.few_uses)}<span class="chip few">few uses</span>{/if}</td>
        <td class="n">{#each g.starters as s}<div>{n(s.damage)}</div>{/each}</td>
        <td class="n">{#each g.starters as s}<div>{n(s.net)}</div>{/each}</td>
        <td class="n">{adv(g.starters[0].kd_adv)}</td>
        <td>{res(g)}</td>
        <td class="n">{#each g.starters as s}<div>{s.side_switch}%</div>{/each}</td>
        <td class="n">{#each g.starters as s}<div>{s.n}</div>{/each}</td>
      </tr>
    {/each}</tbody></table></div></div>
  {/if}

  <h2 id="lethal">Lethal</h2>
  <p class="muted small">The most damaging route when spending everything: for each super (SA1, SA2, SA3 or Critical Art) and Drive spend (two Drive Rush cancels, or 5 or 6 Drive with OD moves or a raw Drive Rush), the best route from a light, a medium and a heavy normal. Damage on a normal hit and on a punish counter (a punish counter adds 20% of the starter's damage; ≈ when worked out rather than seen). Routes whose first link needs a punish counter or Drive Rush are tagged; counter-hit-only routes are left out. A combo that killed is capped by the life it took, so treat those as a floor.</p>
  {@render lethalTables(d.lethal, false)}

  {#if d.install}
  <h2 id="install">{d.install.label}</h2>
  <p class="muted small">Combos started while {d.char}'s level 2 install (or mode) was running, from {d.install.combos} such combos. They're kept out of the lists above. Same rules: most-used starters and routes, corner only routes, a crouching alternative, and the most damaging route per budget. There are few install combos so far, so routes seen once are listed too.</p>
  {@render commonTables(d.install.common, 'install')}
  <h3>Lethal</h3>
  {@render lethalTables(d.install.lethal, true)}
  {/if}

  {#if d.stocks}
  <h2 id="stocks">{d.stocks.label}</h2>
  {#if denjin}
  <p class="muted small">Routes with a Hadoken, Hashogeki, SA1 or SA2 done with a Denjin Charge, kept out of the lists above. The charged Hashogeki (H) hits 10 frames sooner than the plain one, so more buttons combo into it. Most-used routes per starter, then the most damaging ones when spending everything, where the charge adds damage.</p>
  {:else}
  <p class="muted small">Routes that spend {d.stocks.resource}, kept out of the lists above. Most-used routes per starter, then the lethal routes: a stock route shows there only when it does more damage than the starter's best route without stocks, and each extra stock has to add damage too.</p>
  {/if}
  {#if d.stocks.common}{@render commonTables(d.stocks.common, 'stocks')}{/if}
  <h3>Lethal</h3>
  {@render lethalTables(d.stocks.lethal, true)}
  {/if}

  <h2 id="how">How it's measured</h2>
  <ul class="small muted">
    <li><b>Start condition:</b> clean hit (including jump-ins), counter hit (+2 on the starter) or punish counter / Drive Rush / meaty (+4). A route is listed under a condition only when it was landed that way and its first link works there (wiki hit advantage against the next button's startup). Counter-hit and punish-counter routes are never merged.</li>
    <li><b>Position:</b> corner when the opponent starts within 2.5 of the wall behind them; side-switch routes start with {d.char}'s own back within 2.5 of the wall.</li>
    <li><b>Net:</b> damage + the change in position value (from what happens in the 10 s after combos) + the oki value of the knockdown, minus Drive and super at {d.char}'s own values: the damage a bar of each adds to {d.char}'s combos from the same starter (about {d.calibration?.drive_bar ?? '—'} and {d.calibration?.super_bar ?? '—'}), blended toward the all-character values when there are few samples. Characters convert Drive differently, so the same spend can be efficient for one and not another. Carry is in stage units toward the wall behind the opponent; oki is the frame advantage when both players are free.</li>
    <li><b>Ranked routes:</b> 3+ hits (Drive Rush steps don't count) and 3+ uses in that spot for efficient routes (else the best with 2, else 1, tagged "few uses"), 2+ uses for lethal ones. Low starters (2LK, 2MK, 2HK) are flagged: they hit players who stand or walk back, which the score doesn't count.</li>
    <li><b>Lethal start types:</b> from the route's first link (wiki hit advantage against the next button's startup): 1-2 frames short needs a counter hit, 3-4 a punish counter or Drive Rush. Counter hits and punish counters add 20% of the starter's damage (on identical routes in the database, both do 1.2x), so damage is converted between hit types with the starter's wiki damage.</li>
    <li><b>Standing only / vs crouching:</b> a route is standing only when it has a move that whiffs on a crouching opponent (wiki notes) with nothing earlier that forces stand. When a starter's best route is standing only, its best route that also works on crouchers is listed too, tagged "vs crouching". Corner-only routes (the ender needs the wall) never show in midscreen tables.</li>
    <li><b>Corner only routes:</b> combo lists show corner routes that the midscreen list doesn't already have for that starter and that need the wall or do more damage there; lethal tables show corner routes that do more damage than the midscreen route in the same budget and super row.</li>
    <li><b>Drive Impact and stun combos:</b> a stun is found from the dizzy state (the capture's dizzy flag from 2 Dec 2026, before that the dizzy-loop animation). Crumple: the Drive Impact hit them during an attack or special; wall splat: near the wall.</li>
    <li><b>Jump-in combos:</b> combos that start with a jump attack (jump normals and air specials such as dive kicks) have their own section and are left out of the main lists.</li>
    <li><b>Install routes:</b> combos started with the attacker's level 2 install or mode running (the capture's install timer) are listed in their own section and left out of the main lists.</li>
    <li><b>Stocks (Mai):</b> routes with powered specials (Homura) spend one flame stock each. They have their own section; a stock route shows only when it beats the starter's best route without stocks, and each extra stock only when it adds damage. Other character states (drink levels, poison and so on) will get sections like it once they're captured.</li>
    <li><b>Denjin Charge (Ryu):</b> with a charge, Hadoken and Hashogeki (H and OD), SA1 and SA2 are moves of their own, marked (Denjin). Their routes have their own section.</li>
    <li><b>Lethal Drive spends:</b> 2 DRCs (4+ Drive, a burnout DRC included); 5 Drive or 6 Drive (one DRC with OD moves or a raw Drive Rush, or OD moves alone). Supers: SA1, SA2, SA3 / Critical Art.</li>
  </ul>
  {/if}
{:catch e}<Loading error={e} />{/await}

<style>
  .toc { margin: 4px 0 16px; }
  h2 { margin-top: 28px; } h4 { margin: 14px 0 6px; }
  .flush { padding: 0; margin-bottom: 8px; }
  .st { white-space: nowrap; }
  .route { min-width: 260px; }
  .route .chip { margin-left: 6px; }
  .alt { background: color-mix(in srgb, var(--ok) 18%, var(--chip)); }
  .few { background: transparent; border: 1px dashed var(--line); color: var(--muted); }
  .warn { background: color-mix(in srgb, var(--accent) 18%, var(--chip)); }
  tr.first td { border-top: 2px solid var(--line); }
</style>
