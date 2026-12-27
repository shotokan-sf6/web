<script lang="ts">
  // Badge for a player flag (player_flags): "admin" = a pig face + "Boss Hog" (the site admin); "notable" = ★ Notable player; "azfgc" = Arizona state flag + AZFGC;
  // "display_name" = a name tag + "aka <note>" (the name a player is known by; not a filter); "og" = a gold crown + OG (a long-time veteran of the scene); community groups with their own logo (static/badges/*.png):
  // "fightrise" = FightRise, "nfc" = Newbie Fight Club, "exdojo" = E.X. Dojo;
  // "clown" = a clown face + its label (left a ranked set after one game; cosmetic, never counted as notable; T-270);
  // country codes (ca, do, fr, it, jp, kr, mx, no, gb, us) = that country's flag + its name. Flags are drawn as SVG because flag emoji
  // don't render on Windows. compact = icon only (player lists); the admin badge isn't shown compact. Accessible names say what a badge means, not what it draws.
  let { flag, compact = false }: { flag: { flag: string; label: string; note?: string | null }; compact?: boolean } = $props();

  const COUNTRIES: Record<string, { name: string; bg: string; who: string }> = {
    ca: { name: 'Canada', bg: '#D52B1E', who: 'Canadian player' },
    do: { name: 'Dominican Republic', bg: '#002D62', who: 'Dominican player' },
    fr: { name: 'France', bg: '#002654', who: 'French player' },
    it: { name: 'Italy', bg: '#008C45', who: 'Italian player' },
    jp: { name: 'Japan', bg: '#BC002D', who: 'Japanese player' },
    kr: { name: 'South Korea', bg: '#0047A0', who: 'South Korean player' },
    mx: { name: 'Mexico', bg: '#006847', who: 'Mexican player' },
    no: { name: 'Norway', bg: '#BA0C2F', who: 'Norwegian player' },
    gb: { name: 'United Kingdom', bg: '#012169', who: 'British player' },
    us: { name: 'United States', bg: '#0A3161', who: 'American player' },
  };
  const country = $derived(COUNTRIES[flag.flag]);
  const GROUPS: Record<string, { name: string; icon: string; who: string }> = {
    fightrise: { name: 'FightRise', icon: '/badges/fightrise-icon.png', who: 'FightRise community' },
    nfc: { name: 'Newbie Fight Club', icon: '/badges/nfc-icon.png', who: 'Newbie Fight Club community' },
    exdojo: { name: 'E.X. Dojo', icon: '/badges/exdojo-icon.png', who: 'E.X. Dojo community' },
  };
  const group = $derived(GROUPS[flag.flag]);

  // Arizona flag, simplified: 13 alternating red / gold rays over the top half, blue bottom half, copper star in the middle
  const CX = 15, CY = 10, R = 30;
  const rays = Array.from({ length: 13 }, (_, i) => {
    const a0 = Math.PI - (i * Math.PI) / 13, a1 = Math.PI - ((i + 1) * Math.PI) / 13;
    return { red: i % 2 === 0, pts: `${CX},${CY} ${CX + R * Math.cos(a0)},${CY - R * Math.sin(a0)} ${CX + R * Math.cos(a1)},${CY - R * Math.sin(a1)}` };
  });
  const star = Array.from({ length: 10 }, (_, i) => {
    const r = i % 2 === 0 ? 4.6 : 1.9, a = -Math.PI / 2 + (i * Math.PI) / 5;
    return `${(CX + r * Math.cos(a)).toFixed(2)},${(CY + r * Math.sin(a)).toFixed(2)}`;
  }).join(' ');
  // South Korean flag, simplified: taeguk (red over blue) and four solid trigrams at the corners
  const trigrams = [{ x: 5.5, y: 4.3, a: -59 }, { x: 24.5, y: 4.3, a: 59 }, { x: 5.5, y: 15.7, a: 59 }, { x: 24.5, y: 15.7, a: -59 }];
  // US flag, simplified: 13 stripes, blue canton with a grid of dots for the stars
  const stripes = Array.from({ length: 13 }, (_, i) => i).filter((i) => i % 2 === 0);
  const SH = 20 / 13;
  const dots = Array.from({ length: 20 }, (_, i) => ({ x: 1.3 + (i % 5) * 2.35, y: 1.3 + Math.floor(i / 5) * 2.6 }));

  const title = $derived(flag.flag === 'display_name' ? `Also known as ${flag.note ?? flag.label}` : flag.note && !country ? flag.note : flag.flag === 'azfgc' ? 'Arizona FGC player' : country ? country.who
    : flag.flag === 'og' ? 'OG: a long-time veteran of the fighting game scene' : group ? group.who
    : flag.flag === 'clown' ? 'Left a ranked set after one game'
    : flag.flag === 'notable' ? (flag.note ?? 'Notable / pro player: their sets are worth studying for their character') : flag.label);
</script>

{#if flag.flag === 'azfgc'}
  <span class="badge" style="background:#002868; color:#ffffff" class:compact {title}>
    <svg viewBox="0 0 30 20" width={compact ? 18 : 21} height={compact ? 12 : 14} role="img" aria-label={title}>
      <clipPath id="azclip"><rect width="30" height="20" rx="1.5" /></clipPath>
      <g clip-path="url(#azclip)">
        <rect width="30" height="10" fill="#FED700" />
        {#each rays as r}{#if r.red}<polygon points={r.pts} fill="#BF0A30" />{/if}{/each}
        <rect y="10" width="30" height="10" fill="#002868" />
        <polygon points={star} fill="#CE5C17" />
      </g>
    </svg>
    {#if !compact}<span>AZFGC</span>{/if}
  </span>
{:else if country}
  <span class="badge" style={`background:${country.bg}`} class:compact {title}>
    <svg viewBox="0 0 30 20" width={compact ? 18 : 21} height={compact ? 12 : 14} role="img" aria-label={title}>
      <clipPath id={`clip-${flag.flag}`}><rect width="30" height="20" rx="1.5" /></clipPath>
      <g clip-path={`url(#clip-${flag.flag})`}>
        {#if flag.flag === 'ca'}
          <rect width="30" height="20" fill="#fff" /><rect width="7.5" height="20" fill="#D52B1E" /><rect x="22.5" width="7.5" height="20" fill="#D52B1E" />
          <path d="M15 4 L15.9 6.2 L17.4 5.7 L16.9 8.6 L18.9 7.3 L19.3 8.6 L21 8.2 L20.2 10.4 L21.2 11 L17.5 13.6 L17.9 14.6 L15.4 14.2 L15.5 16.5 L14.5 16.5 L14.6 14.2 L12.1 14.6 L12.5 13.6 L8.8 11 L9.8 10.4 L9 8.2 L10.7 8.6 L11.1 7.3 L13.1 8.6 L12.6 5.7 L14.1 6.2 Z" fill="#D52B1E" />
        {:else if flag.flag === 'do'}
          <rect width="30" height="20" fill="#fff" />
          <rect width="13" height="8" fill="#002D62" /><rect x="17" width="13" height="8" fill="#CE1126" />
          <rect y="12" width="13" height="8" fill="#CE1126" /><rect x="17" y="12" width="13" height="8" fill="#002D62" />
          <rect x="13.6" y="8.6" width="2.8" height="2.8" fill="#00843D" opacity=".85" />
        {:else if flag.flag === 'mx'}
          <rect width="10" height="20" fill="#006847" /><rect x="10" width="10" height="20" fill="#fff" /><rect x="20" width="10" height="20" fill="#CE1126" />
          <circle cx="15" cy="10" r="2.6" fill="#8C5A2B" /><path d="M12.6 11.6 Q15 13.6 17.4 11.6" stroke="#006847" stroke-width=".8" fill="none" />
        {:else if flag.flag === 'fr'}
          <rect width="10" height="20" fill="#002654" /><rect x="10" width="10" height="20" fill="#fff" /><rect x="20" width="10" height="20" fill="#CE1126" />
        {:else if flag.flag === 'it'}
          <rect width="10" height="20" fill="#008C45" /><rect x="10" width="10" height="20" fill="#F4F5F0" /><rect x="20" width="10" height="20" fill="#CD212A" />
        {:else if flag.flag === 'jp'}
          <rect width="30" height="20" fill="#fff" />
          <circle cx="15" cy="10" r="6" fill="#BC002D" />
        {:else if flag.flag === 'kr'}
          <rect width="30" height="20" fill="#fff" />
          <circle cx="15" cy="10" r="5" fill="#0047A0" />
          <path d="M10 10 A5 5 0 0 1 20 10 Z" fill="#CD2E3A" />
          <circle cx="12.5" cy="10" r="2.5" fill="#CD2E3A" />
          <circle cx="17.5" cy="10" r="2.5" fill="#0047A0" />
          {#each trigrams as t}
            <g transform={`translate(${t.x} ${t.y}) rotate(${t.a})`} fill="#000">
              <rect x="-2.4" y="-1.9" width="4.8" height=".8" /><rect x="-2.4" y="-.4" width="4.8" height=".8" /><rect x="-2.4" y="1.1" width="4.8" height=".8" />
            </g>
          {/each}
        {:else if flag.flag === 'no'}
          <rect width="30" height="20" fill="#BA0C2F" />
          <rect x="8" width="5" height="20" fill="#fff" /><rect y="7.5" width="30" height="5" fill="#fff" />
          <rect x="9.25" width="2.5" height="20" fill="#00205B" /><rect y="8.75" width="30" height="2.5" fill="#00205B" />
        {:else if flag.flag === 'gb'}
          <rect width="30" height="20" fill="#012169" />
          <path d="M0 0 L30 20 M30 0 L0 20" stroke="#fff" stroke-width="4" />
          <path d="M0 0 L30 20 M30 0 L0 20" stroke="#C8102E" stroke-width="1.4" />
          <path d="M15 0 V20 M0 10 H30" stroke="#fff" stroke-width="6" />
          <path d="M15 0 V20 M0 10 H30" stroke="#C8102E" stroke-width="3.4" />
        {:else if flag.flag === 'us'}
          <rect width="30" height="20" fill="#fff" />
          {#each stripes as i}<rect y={i * SH} width="30" height={SH} fill="#B31942" />{/each}
          <rect width="12" height={7 * SH} fill="#0A3161" />
          {#each dots as d}<circle cx={d.x} cy={d.y} r=".55" fill="#fff" />{/each}
        {/if}
      </g>
      <rect x=".25" y=".25" width="29.5" height="19.5" rx="1.5" fill="none" stroke="rgba(0,0,0,.25)" stroke-width=".5" />
    </svg>
    {#if !compact}<span>{country.name}</span>{/if}
  </span>
{:else if group}
  <span class="badge grp" class:compact {title}>
    <img src={group.icon} alt={title} width={compact ? 16 : 18} height={compact ? 16 : 18} />
    {#if !compact}<span>{group.name}</span>{/if}
  </span>
{:else if flag.flag === 'og'}
  <span class="badge og" class:compact {title}>
    <svg viewBox="0 0 24 18" width={compact ? 18 : 20} height={compact ? 14 : 15} role="img" aria-label={title}>
      <path d="M2.5 14.5 L1.5 4.5 L7 9 L12 2 L17 9 L22.5 4.5 L21.5 14.5 Z" fill="#F2C14E" stroke="#8a5a00" stroke-width="1" stroke-linejoin="round" />
      <rect x="2.5" y="14.5" width="19" height="2.4" rx=".6" fill="#E0A82E" stroke="#8a5a00" stroke-width="1" />
      <circle cx="12" cy="2" r="1.3" fill="#fff4c2" /><circle cx="1.5" cy="4.5" r="1.1" fill="#fff4c2" /><circle cx="22.5" cy="4.5" r="1.1" fill="#fff4c2" />
    </svg>
    {#if !compact}<span>OG</span>{/if}
  </span>
{:else if flag.flag === 'admin' && !compact}
  <!-- the site owner's badge is an in-joke: shown on the owner's own player page only, not in lists (2026-12-09) -->
  <span class="badge hog" class:compact {title}>
    <svg viewBox="0 0 24 20" width={compact ? 18 : 20} height={compact ? 15 : 17} role="img" aria-label={title}>
      <path d="M4.2 7.2 L3 1.6 L8.4 4.2 Z M19.8 7.2 L21 1.6 L15.6 4.2 Z" fill="#e88aa8" stroke="#8a2f4f" stroke-width="1" stroke-linejoin="round" />
      <ellipse cx="12" cy="11" rx="9" ry="8" fill="#f7b6c8" stroke="#8a2f4f" stroke-width="1" />
      <circle cx="8.4" cy="8.6" r="1.1" fill="#3b1222" /><circle cx="15.6" cy="8.6" r="1.1" fill="#3b1222" />
      <ellipse cx="12" cy="13.4" rx="4.2" ry="2.9" fill="#ec8fae" stroke="#8a2f4f" stroke-width="1" />
      <ellipse cx="10.5" cy="13.4" rx=".85" ry="1.2" fill="#8a2f4f" /><ellipse cx="13.5" cy="13.4" rx=".85" ry="1.2" fill="#8a2f4f" />
    </svg>
    {#if !compact}<span>{flag.label}</span>{/if}
  </span>
{:else if flag.flag === 'clown'}
  <span class="badge clown" class:compact {title}>
    <svg viewBox="0 0 24 20" width={compact ? 18 : 20} height={compact ? 15 : 17} role="img" aria-label={title}>
      <circle cx="4" cy="8" r="3.4" fill="#e4572e" stroke="#7a2412" stroke-width=".8" /><circle cx="20" cy="8" r="3.4" fill="#e4572e" stroke="#7a2412" stroke-width=".8" />
      <circle cx="12" cy="10.5" r="7.6" fill="#fdf3e7" stroke="#7a2412" stroke-width="1" />
      <circle cx="9" cy="8.4" r="1.1" fill="#23303f" /><circle cx="15" cy="8.4" r="1.1" fill="#23303f" />
      <path d="M7.8 12.6 Q12 17.6 16.2 12.6 Z" fill="#c1272d" stroke="#7a2412" stroke-width=".7" stroke-linejoin="round" />
      <circle cx="12" cy="11" r="1.9" fill="#e4343a" stroke="#7a2412" stroke-width=".7" />
    </svg>
    {#if !compact}<span>{flag.label}</span>{/if}
  </span>
{:else if flag.flag === 'display_name'}
  <span class="badge aka" class:compact {title}>
    <svg viewBox="0 0 24 18" width={compact ? 18 : 20} height={compact ? 14 : 15} role="img" aria-label={title}>
      <rect x="1" y="2" width="22" height="14" rx="2.5" fill="#fff" stroke="#1d4e89" stroke-width="1.2" />
      <path d="M1 6.5 V4.5 A2.5 2.5 0 0 1 3.5 2 H20.5 A2.5 2.5 0 0 1 23 4.5 V6.5 Z" fill="#1d4e89" />
      <rect x="5" y="10" width="14" height="1.6" rx=".8" fill="#1d4e89" opacity=".55" />
    </svg>
    {#if !compact}<span>aka {flag.note ?? flag.label}</span>{/if}
  </span>
{:else}
  <span class="badge" class:compact {title} role={compact ? 'img' : undefined} aria-label={compact ? title : undefined}>★{#if !compact} {flag.label}{/if}</span>
{/if}

<style>
  .badge { display: inline-flex; align-items: center; gap: 6px; vertical-align: middle; margin-left: 10px; font: 600 var(--fs-caption)/1 var(--font-body); letter-spacing: .02em;
           color: var(--on-accent); background: var(--accent); border-radius: 999px; padding: 5px 10px; }
  .badge.compact { margin-left: 6px; padding: 0; background: none !important; color: var(--accent); }
  svg { display: block; border-radius: 2px; }
  .badge.hog { background: #b03a64; }
  .badge.og { background: #2b2118; color: #F2C14E; }
  .badge.og.compact { background: none; }
  .badge.grp { background: #23252b; }
  .badge.grp.compact { background: none; }
  img { display: block; object-fit: contain; }
  .badge.hog.compact { background: none; }
  .badge.clown { background: #5b3a86; }
  .badge.clown.compact { background: none; }
  .badge.aka { background: #1d4e89; }
  .badge.aka.compact { background: none; }
</style>
