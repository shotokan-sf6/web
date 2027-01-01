<script lang="ts">
  // The Frame data tab, the character page's default (T-131, 2026-12-18; it was /characters/{slug}/moves, which now redirects
  // here). Old combo-sheet anchors (#lethal, #combos, ...) go on to the Combo routes tab.
  // One character's moves as SHOTOKAN measured them from the replay captures (GET /characters/{slug}/moves; schema 1.12,
  // T-114): one row per move id on the newest patch, in input notation with our label, one row per strength / OD.
  // T-128 (2026-12-18): one normal value per move (a clean hit on the first active frame); counter hit, punish counter and
  // Drive Rush by formula (no columns); recovery and total as X(Y) (on contact, whiff in brackets); "varies with height /
  // spacing" marks; under 3 clean samples "few samples", never a meaty value.
  // T-130 (2026-12-18): damage is the normal damage; counter hit and punish counter damage by the damage formula (1.2x).
  // Marks: few samples, carried from an older patch (~), changed in the patch notes and not re-measured (!).
  // T-132 (2026-12-18): rows in the tools' order (specials by motion and button, L / M / H / OD, follow-ups under their
  // starter; supers SA1, SA2, SA3, CA); inputs in one notation (236[HK] held, 236P > 2K follow-up, 4MP~4HK target combo);
  // hovering (or focusing) an input shows the move's name in the site's tooltip; normals show the input only; a move
  // with no known input shows its name, marked "input unknown".
  // T-264 (2026-12-26): the Total column of the normals gives whiff / hit / block (len_whiff / len_hit / len_block) where measured,
  // the plain total elsewhere (jump attacks, too few presses, a snapshot without the fields).
  // T-313 (2026-12-31): the Hit confirm section under the normals (ConfirmWindows.svelte), when the snapshot has the windows.
  import { page } from '$app/state';
  import { goto } from '$app/navigation';
  import { tick } from 'svelte';
  import { api } from '$lib/api';
  import Loading from '$lib/components/Loading.svelte';
  import ConfirmWindows from '$lib/components/ConfirmWindows.svelte';
  let slug = $derived(page.params.slug ?? '');
  // T-131: the combo sheet's sections used to live at /characters/<slug>#...; send those links on to the Combo routes tab
  const COMBO_ANCHORS = new Set(['combos', 'drive-impact', 'jump', 'side-switch', 'lethal', 'install', 'stocks']);
  let comboAnchor = $derived(COMBO_ANCHORS.has(decodeURIComponent(page.url.hash.slice(1))));
  $effect(() => { if (comboAnchor) goto(`/characters/${slug}/combos${page.url.hash}`, { replaceState: true }); });
  // a 404 (no measured moves for this character) is "not enough data yet", like an empty list
  let data = $derived(comboAnchor ? new Promise<any>(() => {}) : api(`/characters/${slug}/moves`).catch((e) => { if (e?.status === 404) return null; throw e; }));
  // this tab's own anchors (#how) render after the moves load: scroll to them then
  $effect(() => {
    const h = page.url.hash;
    if (!h || comboAnchor) return;
    data.then(async () => { await tick(); document.getElementById(decodeURIComponent(h.slice(1)))?.scrollIntoView(); }).catch(() => {});
  });
  let showVariants = $state(false);

  const GROUPS: [string, string][] = [['normal', 'Normals'], ['throw', 'Throws'], ['drive', 'Drive'], ['unique', 'Unique moves'],
    ['special', 'Specials'], ['super', 'Supers'], ['other', 'Other']];
  const COLS: [string, string, string][] = [
    ['startup', 'Startup', 'first frame that made contact (a projectile move: the frame it appears)'],
    ['active', 'Active', 'frames the move can hit, from the frames later hits connected on'],
    ['recovery', 'Recovery', 'frames after the active frames until the player can act; whiff / hit / block when they differ, X(Y) = on contact (on whiff)'],
    ['total', 'Total', 'frames until the player can act again; X(Y) = on contact (on whiff)'],
    ['block_adv', 'On block', 'normal value: blocked on the first active frame'],
    ['hit_adv', 'On hit', 'normal value: a clean hit on the first active frame, opponent standing'],
    ['damage', 'Damage', 'the whole move as a combo’s first move; counter hit and punish counter by formula'],
    ['drive_damage_block', 'Drive on block', 'Drive the blocker loses (10,000 = one bar)'],
    ['kd_adv_normal', 'Knockdown', 'knockdown advantage against a normal recovery'],
    ['reach', 'Reach', 'contact distance, training-room squares (90th percentile)'],
  ];
  const SIGNED = new Set(['block_adv', 'hit_adv', 'kd_adv_normal']);
  const XY = new Set(['total', 'recovery']);

  // T-264: a normal's total frames by result, "38 / 33 / 33" (whiff / hit / block, a dash for a result without enough presses),
  // in the Total column where measured; the plain total elsewhere. Recovery follows in the same order when the results differ:
  // startup and active are the same, so it moves by the difference in total (its value is the one on block, else on hit).
  const LEN: [string, string][] = [['len_whiff', 'whiff'], ['len_hit', 'hit'], ['len_block', 'block']];
  const LEN_TITLE = 'frames until the player can act again when the move whiffs / hits / is blocked (hitstop left out); one number: the plain total';
  const hasLen = (m: any) => m.fields.len_whiff?.value != null;
  const lens = (m: any): (number | null)[] => LEN.map(([k]) => m.fields[k]?.value ?? null);
  const differs = (m: any) => hasLen(m) && new Set(lens(m).filter((v) => v != null)).size > 1;
  const byResult = (k: string, m: any) => (k === 'total' ? hasLen(m) : k === 'recovery' && differs(m) && !m.fields.recovery?.few && m.fields.recovery?.value != null);
  function results(k: string, m: any): (number | null)[] {
    const shift = k === 'recovery' ? m.fields.recovery.value - (m.fields.len_block ?? m.fields.len_hit).value : 0;
    return lens(m).map((v) => (v == null ? null : v + shift));
  }
  const resultTip = (k: string, m: any) => (k === 'total' ? 'total frames: ' : 'recovery: ') + LEN.map(([f, l], i) => {
    const v = results(k, m)[i];
    return v == null ? `${l}: too few presses` : k === 'total' ? `${l} ${v} (${m.fields[f].n} presses)` : `${l} ${v}`;
  }).join(' · ');

  const day = (p: string | null | undefined) => (p && p.length === 8 ? `${p.slice(0, 4)}-${p.slice(4, 6)}-${p.slice(6)}` : p ?? '—');
  const sg = (v: number) => (v > 0 ? '+' : '') + v;
  // the field a column shows: total / recovery fall back to the whiff value alone, "(Y)"
  const fieldOf = (m: any, k: string) => m.fields[k] ?? (XY.has(k) ? m.fields[`${k}_whiff`] : undefined);
  function val(k: string, f: any): string {
    if (!f) return '—';
    if (f.few) return 'few samples';
    if (XY.has(k) && f.notation) return f.notation;
    const v = f.value;
    if (v == null) return 'few samples';
    if (typeof v !== 'number') return String(v);
    if (f.varies === 'height' && f.range) return `${sg(f.range[0])} to ${sg(f.range[1])}`;
    if (f.varies === 'spacing') return `${sg(v)}, best ${sg(f.best)}`;
    if (SIGNED.has(k)) return sg(v);
    return v.toLocaleString();
  }
  function tip(k: string, f: any): string {
    if (!f) return 'not measured yet';
    const bits = [`${f.n} sample${f.n === 1 ? '' : 's'}`];
    if (f.few && f.value != null) bits.push(`few samples (${typeof f.value === 'number' && SIGNED.has(k) ? sg(f.value) : f.value} so far)`);
    else if (f.value == null) bits.push('no clean first-frame sample yet');
    if (f.agree != null && f.agree < 1) bits.push(`${Math.round(f.agree * 100)}% at this value`);
    if (f.varies === 'height') bits.push(`varies with height; typical ${sg(f.value)}`);
    if (f.varies === 'spacing') bits.push(`varies with spacing: typical (median) ${sg(f.value)}, best case ${sg(f.best)}`);
    if (f.max != null) bits.push(`max ${f.max}`);
    if (f.carried_from) bits.push(`carried from the ${day(f.carried_from)} patch` + (f.new ? `; this patch so far: ${f.new.value} (${f.new.n})` : ''));
    if (f.changed_in) bits.push(`changed in the ${day(f.changed_in)} patch notes, not re-measured`);
    if (f.was != null) bits.push(`was ${f.was}`);
    return bits.join(' · ');
  }
</script>

{#snippet cell(k: string, m: any)}
  {@const f = fieldOf(m, k)}
  {#if byResult(k, m)}
  <td class="n len" class:differ={differs(m)} title={resultTip(k, m)}>{results(k, m).map((v) => v ?? '–').join(' / ')}{#if k === 'recovery' && f.carried_from}<sup title={tip(k, f)}>~</sup>{/if}</td>
  {:else}
  <td class="n" class:few={f?.few || (f && f.value == null)} class:dim={!f} title={tip(k, f)}>{val(k, f)}{#if f?.varies}<span class="vary" title={tip(k, f)}>{f.varies === 'height' ? 'height' : 'spacing'}</span>{/if}{#if f?.carried_from}<sup>~</sup>{/if}{#if f?.changed_in}<sup class="chg">!</sup>{/if}</td>
  {/if}
{/snippet}

<!-- the input with the move's name in the site's tooltip (Term / StyleLabels style; a button so a tap or Tab shows it);
     no input: the name, "input unknown" -->
{#snippet inp(m: any)}
  {#if m.input}
    {@const tipId = `mv-${m.move_id}`}
    {#if m.label && m.label !== m.input}<button type="button" class="inp" aria-describedby={tipId}><b>{m.input}</b><span class="tip" role="tooltip" id={tipId}>{m.label}</span></button>
    {:else}<b>{m.input}</b>{/if}
  {:else}<span class="unk">{m.label ?? '—'}</span><span class="chip" title="SHOTOKAN doesn't know this move's input yet">input unknown</span>{/if}
{/snippet}

{#snippet marks(m: any)}{#if m.variant_of}<span class="chip" title="another id with the same input">variant</span>{/if}{#if m.changed_in}<span class="chip warn" title="changed in the {day(m.changed_in)} patch notes">changed</span>{/if}{/snippet}

{#await data}<Loading what="the frame data" />{:then r}
  {#if !r?.data?.moves?.length}
  <div class="notice"><b>Not enough data yet.</b> SHOTOKAN hasn't measured this character's moves from the replay captures yet: frame data shows here once enough reviewed sets have them.</div>
  {:else}
  {@const d = r.data}
  <p class="muted">Measured from SHOTOKAN's replay captures, not taken from a frame data site: {d.moves.length} moves on the
    {day(d.patch)} patch. Hover an input for the move's name, a value for its samples (Total has them for a three-number Recovery).</p>
  <p class="small legend">
    <span class="chip few">few samples</span> under {d.thresholds?.min_n ?? 3} clean samples on the first active frame, or under {Math.round((d.thresholds?.min_agree ?? 0.8) * 100)}% agreeing
    {#if d.moves.some(hasLen)}<span class="chip">38 / 33 / 33</span> on whiff / on hit / on block, <b>bold</b> when they differ (– too few presses){/if}
    <span class="chip">X(Y)</span> {d.moves.some(hasLen) ? 'where that isn’t measured: ' : ''}on contact (on whiff)
    <span class="chip vary">height</span> varies with height
    <span class="chip vary">spacing</span> varies with spacing (typical, best case)
    <span class="chip">~ carried</span> from an older patch
    <span class="chip warn">! changed</span> in the patch notes, not re-measured yet
  </p>
  <p class="small"><b>Counter hit, punish counter, Drive Rush:</b> {d.formula}</p>
  {#if d.damage_formula}<p class="small"><b>Damage on counter hit and punish counter:</b> {d.damage_formula}</p>{/if}
  <p class="small"><b>Inputs:</b> numpad notation; <code>[HK]</code> held, <code>236P &gt; 2K</code> a follow-up after its starter,
    <code>4MP~4HK</code> a target combo, a doubled button the OD version.</p>
  <p class="small"><button class="toggle" aria-pressed={showVariants} onclick={() => (showVariants = !showVariants)}>Show variants</button>
    <span class="muted">other ids with the same input (holds, later versions)</span></p>

  {#each GROUPS as [gk, gl]}
    {@const ms = d.moves.filter((m: any) => m.kind === gk && (showVariants || !m.variant_of))}
    {@const named = gk !== 'normal'}
    {@const split = gk === 'normal' && ms.some(hasLen)}
    {#if ms.length}
      <h2>{gl}</h2>
      <div class="card flush"><div class="wrap"><table>
        <thead><tr><th>Input</th>{#if named}<th>Move</th>{/if}{#each COLS as [k, l, t]}<th class="n" title={k === 'total' && split ? LEN_TITLE : t}>{k === 'total' && split ? 'Total: whiff / hit / block' : l}</th>{/each}<th class="n" title="times started on this patch">Used</th></tr></thead>
        <tbody>{#each ms as m}
          <tr class:variant={m.variant_of}>
            <td class="st">{@render inp(m)}{#if !named}{@render marks(m)}{/if}</td>
            {#if named}<td class="lab">{m.label ?? '—'}{@render marks(m)}</td>{/if}
            {#each COLS as [k]}{@render cell(k, m)}{/each}
            <td class="n">{m.starts.toLocaleString()}</td>
          </tr>
        {/each}</tbody></table></div></div>
    {/if}
    {#if gk === 'normal' && d.hit_confirm}<ConfirmWindows w={d.hit_confirm} />{/if}
  {/each}

  <h2 id="how">How it's measured</h2>
  <ul class="small muted">
    <li><b>One row per move id:</b> the game's own number for the move the player started. Its parts that follow by themselves (a rise and its landing, a super's cinematic) count as the same move; a button pressed in between starts a new one.</li>
    <li><b>Normal value:</b> the advantage on a clean hit (or block) on the move's first active frame: the stun the opponent got minus the frames the move still had left. Meaties, counter hits, punish counters, Drive Rush and burnt-out opponents are left out; under {d.thresholds?.min_n ?? 3} such samples it reads "few samples", never a meaty's value.</li>
    <li><b>Other states</b> by formula from the normal value: counter hit +2 and punish counter +4 on hit only, Drive Rush +4 on block and on hit, added up.</li>
    <li><b>Varies:</b> an air normal's advantage depends on how high it hit (the range seen); some specials depend on the distance they hit from (the typical value and the best case).</li>
    <li><b>Active, recovery, total:</b> a hit on active frame k adds k − 1 to the advantage, so the frames later hits connected on show the active frames; recovery = total − startup − active + 1. X(Y): on contact, and on a whiff in brackets when the two differ.</li>
    <li><b>Total: whiff / hit / block</b> (normals): the total frames from the press until the player can act again, by what the move met, hitstop left out. The three can differ: many normals take longer when they whiff, some on hit or on block. From presses that were not cancelled or interrupted; shown when the whiffs and the hits or the blocks each have 10+ presses with 90%+ at the same number, and a dash for a result that has fewer. Where the three differ, Recovery is given in the same order. One number is the plain total: jump attacks and moves without enough presses. The On block and On hit columns come from blocked and landed moves, so any difference in length is already in them.</li>
    <li><b>Damage and gauges:</b> the whole move as a combo's first move, in the normal state; counter hit and punish counter do 1.2 times (on most multi-hit moves the first hit only). Drive and super in gauge units (10,000 = one Drive bar).</li>
    <li><b>Checked:</b> each kind of value is published only when 85%+ of the moves it could be compared on agree with other references; a value that disagrees is left out.</li>
    <li><b>Not measured yet:</b> {d.not_measured.join(', ')}.</li>
  </ul>
  {/if}
{:catch e}<Loading error={e} />{/await}

<style>
  h2 { margin-top: 28px; }
  .flush { padding: 0; margin-bottom: 8px; }
  .st { white-space: nowrap; }
  .lab { min-width: 200px; }
  .lab .chip, .st .chip { margin-left: 6px; }
  .inp { position: relative; background: none; border: 0; padding: 0; font: inherit; color: inherit; text-decoration: underline dotted; text-decoration-color: var(--muted); text-underline-offset: 3px; cursor: help; }
  /* the site's tooltip look (Term / StyleLabels), opened to the right on the row's own line: the table's .wrap scrolls
     sideways, so a tip below the input would be cut off on the last rows */
  .inp .tip { position: absolute; left: calc(100% + 8px); top: 50%; transform: translateY(-50%); z-index: 20; width: max-content;
              padding: 4px 9px; background: var(--panel); color: var(--fg); border: 1px solid var(--line); border-radius: 8px;
              box-shadow: 0 6px 18px rgba(0,0,0,.22); font-size: var(--fs-caption); font-weight: 400; line-height: 1.4; white-space: nowrap;
              display: none; pointer-events: none; }   /* display:none: a hidden tip must not widen the table */
  .inp:hover .tip, .inp:focus .tip, .inp:focus-visible .tip { display: block; }
  .unk { font-style: italic; }
  .legend .chip { margin-left: 10px; }
  .few { border: 1px dashed var(--line); color: var(--muted); }
  span.chip.few { background: transparent; }
  .dim { color: var(--muted); }
  .len { white-space: nowrap; }
  .differ { font-weight: 600; }
  .warn { background: color-mix(in srgb, var(--accent) 18%, var(--chip)); }
  .vary { margin-left: 4px; font-size: 0.75em; color: var(--muted); }
  span.chip.vary { margin-left: 10px; font-size: inherit; }
  sup { color: var(--muted); }
  sup.chg { color: var(--accent); }
  tr.variant td { color: var(--muted); }
</style>
