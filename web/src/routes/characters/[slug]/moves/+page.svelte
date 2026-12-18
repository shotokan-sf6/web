<script lang="ts">
  // One character's moves as SHOTOKAN measured them from the replay captures (GET /characters/{slug}/moves; schema 1.12,
  // T-114): one row per move id on the newest patch, in input notation with our label, one row per strength / OD.
  // Marks: few samples (dashed), carried from an older patch (~), changed in the patch notes and not re-measured (!).
  import { page } from '$app/stores';
  import { api } from '$lib/api';
  import Loading from '$lib/components/Loading.svelte';
  let slug = $derived($page.params.slug);
  let data = $derived(api(`/characters/${slug}/moves`));
  let showVariants = $state(false);

  const GROUPS: [string, string][] = [['normal', 'Normals'], ['throw', 'Throws'], ['drive', 'Drive'], ['unique', 'Unique moves'],
    ['special', 'Specials'], ['super', 'Supers'], ['other', 'Other']];
  const COLS: [string, string, string][] = [
    ['startup', 'Startup', 'first frame that made contact (a projectile move: the frame it appears)'],
    ['total', 'Total', 'frames until the player can act again (whiff or block)'],
    ['recovery', 'Recovery', 'projectile moves: frames after the projectile appears until the player can act'],
    ['block_adv', 'On block', 'advantage on block at the first active frame (range: later active frames seen)'],
    ['hit_adv', 'On hit', 'advantage on a clean hit, grounded'],
    ['ch_adv', 'Counter', 'advantage on a counter hit'],
    ['pc_adv', 'Punish counter', 'advantage on a punish counter'],
    ['damage', 'Damage', 'the whole move as a combo’s first move'],
    ['drive_damage_block', 'Drive on block', 'Drive the blocker loses (10,000 = one bar)'],
    ['kd_adv_normal', 'Knockdown', 'knockdown advantage against a normal recovery'],
    ['reach', 'Reach', 'contact distance, training-room squares (90th percentile)'],
  ];
  const EXTRA: [string, string][] = [['block_adv_dr', 'On block out of a Drive Rush'], ['hit_adv_dr', 'On hit out of a Drive Rush'],
    ['block_adv_burnout', 'On block vs a burnt-out opponent'], ['damage_ch', 'Damage on counter hit'], ['damage_pc', 'Damage on punish counter'],
    ['starter_scaling', 'Next hit after it (% of its damage)'], ['drive_gain_block', 'Drive gained on block'], ['drive_gain_hit', 'Drive gained on hit'],
    ['drive_damage_hit', 'Drive the opponent loses on hit'], ['super_gain_block', 'Super gained on block'], ['super_gain_hit', 'Super gained on hit'],
    ['super_gain_opp_block', 'Opponent super on block'], ['super_gain_opp_hit', 'Opponent super on hit'], ['hitstop_block', 'Hitstop on block'],
    ['hitstop_hit', 'Hitstop on hit'], ['kd_adv_back', 'Knockdown, back recovery'], ['kd_adv_hard', 'Knockdown, hard'], ['on_hit', 'On hit'],
    ['total_hit', 'Total on hit'], ['reach_vs_move', 'Reach vs an attacking opponent'], ['cancels', 'Cancels players used']];
  const SIGNED = new Set(['block_adv', 'hit_adv', 'ch_adv', 'pc_adv', 'block_adv_dr', 'hit_adv_dr', 'block_adv_burnout']);

  const day = (p: string | null | undefined) => (p && p.length === 8 ? `${p.slice(0, 4)}-${p.slice(4, 6)}-${p.slice(6)}` : p ?? '—');
  const sg = (v: number) => (v > 0 ? '+' : '') + v;
  function val(k: string, f: any): string {
    if (!f) return '—';
    const v = f.value;
    if (typeof v !== 'number') return String(v);
    if (SIGNED.has(k)) return f.range ? `${sg(f.range[0])}..${sg(f.range[1])}` : sg(v);
    return v.toLocaleString();
  }
  function tip(k: string, f: any): string {
    if (!f) return 'not measured yet';
    const bits = [`${f.n} sample${f.n === 1 ? '' : 's'}`];
    if (f.agree != null && f.agree < 1) bits.push(`${Math.round(f.agree * 100)}% at this value`);
    if (f.max != null) bits.push(`max ${f.max}`);
    if (f.few) bits.push('few samples');
    if (f.carried_from) bits.push(`carried from the ${day(f.carried_from)} patch` + (f.new ? `; this patch so far: ${f.new.value} (${f.new.n})` : ''));
    if (f.changed_in) bits.push(`changed in the ${day(f.changed_in)} patch notes, not re-measured`);
    if (f.was != null) bits.push(`was ${f.was}`);
    return bits.join(' · ');
  }
  const extras = (m: any) => EXTRA.filter(([k]) => m.fields[k]);
</script>

{#snippet cell(k: string, m: any)}
  {@const f = m.fields[k]}
  <td class="n" class:few={f?.few} class:dim={!f} title={tip(k, f)}>{val(k, f)}{#if f?.carried_from}<sup>~</sup>{/if}{#if f?.changed_in}<sup class="chg">!</sup>{/if}</td>
{/snippet}

{#await data}<Loading />{:then r}
  {@const d = r.data}
  <p class="small"><a href="/characters">Combo routes</a> / <a href="/characters/{slug}">{d.character}</a> /</p>
  <h1>{d.character} moves</h1>
  <p class="muted">Measured from SHOTOKAN's replay captures, not taken from a frame data site: {d.moves.length} moves on the
    {day(d.patch)} patch. Hover a value for its samples.</p>
  <p class="small legend">
    <span class="chip few">few samples</span> under {d.thresholds?.min_n ?? 3} samples or under {Math.round((d.thresholds?.min_agree ?? 0.8) * 100)}% agreeing
    <span class="chip">~ carried</span> from an older patch until this one has {d.thresholds?.carry_n ?? 3} agreeing samples
    <span class="chip warn">! changed</span> in the patch notes, not re-measured yet
  </p>
  <p class="small"><button class="toggle" aria-pressed={showVariants} onclick={() => (showVariants = !showVariants)}>Show variants</button>
    <span class="muted">other ids with the same input (holds, later versions)</span></p>

  {#each GROUPS as [gk, gl]}
    {@const ms = d.moves.filter((m: any) => m.kind === gk && (showVariants || !m.variant_of))}
    {#if ms.length}
      <h2>{gl}</h2>
      <div class="card flush"><div class="wrap"><table>
        <thead><tr><th>Input</th><th>Move</th>{#each COLS as [, l, t]}<th class="n" title={t}>{l}</th>{/each}<th class="n" title="times started on this patch">Used</th></tr></thead>
        <tbody>{#each ms as m}
          <tr class:variant={m.variant_of}>
            <td class="st"><b>{m.input ?? '—'}</b></td>
            <td class="lab">{m.label ?? '—'}{#if m.variant_of}<span class="chip" title="another id with the same input">variant</span>{/if}{#if m.changed_in}<span class="chip warn" title="changed in the {day(m.changed_in)} patch notes">changed</span>{/if}
              {#if extras(m).length}<details class="small"><summary>more</summary><ul>
                {#each extras(m) as [k, l]}<li>{l}: <span class:few={m.fields[k].few} title={tip(k, m.fields[k])}>{val(k, m.fields[k])}</span>{#if m.fields[k].carried_from}<sup>~</sup>{/if}</li>{/each}
              </ul></details>{/if}</td>
            {#each COLS as [k]}{@render cell(k, m)}{/each}
            <td class="n">{m.starts.toLocaleString()}</td>
          </tr>
        {/each}</tbody></table></div></div>
    {/if}
  {/each}

  <h2 id="how">How it's measured</h2>
  <ul class="small muted">
    <li><b>One row per move id:</b> the game's own number for the move the player started. Its parts that follow by themselves (a rise and its landing, a super's cinematic) count as the same move; a button pressed in between starts a new one.</li>
    <li><b>Advantage:</b> the stun the opponent got minus the frames the move still had left, at the move's first active frame; a range shows hits on later active frames. Only the normal state: out of a Drive Rush and against a burnt-out opponent (both +4) are under "more".</li>
    <li><b>Damage and gauges:</b> the whole move as a combo's first move; Drive and super in gauge units (10,000 = one Drive bar).</li>
    <li><b>Checked:</b> each kind of value is published only when 85%+ of the moves it could be compared on agree with other references; a value that disagrees is left out.</li>
    <li><b>Not measured yet:</b> {d.not_measured.join(', ')}.</li>
  </ul>
{:catch e}<Loading error={e} />{/await}

<style>
  h2 { margin-top: 28px; }
  .flush { padding: 0; margin-bottom: 8px; }
  .st { white-space: nowrap; }
  .lab { min-width: 200px; }
  .lab .chip { margin-left: 6px; }
  .lab details ul { margin: 4px 0 0; padding-left: 18px; }
  .legend .chip { margin-left: 10px; }
  .few { border: 1px dashed var(--line); color: var(--muted); }
  span.chip.few { background: transparent; }
  .dim { color: var(--muted); }
  .warn { background: color-mix(in srgb, var(--accent) 18%, var(--chip)); }
  sup { color: var(--muted); }
  sup.chg { color: var(--accent); }
  tr.variant td { color: var(--muted); }
</style>
