// Mermaid diagrams in the manual (2026-12-15), rendered in the browser. The library is loaded only when a page has a
// diagram (its own chunk, not in the site bundle). Colours come from the site's tokens (app.css), so a diagram sits on the
// desk in either theme; until it renders, and if it can't, the diagram's source shows as code.
type Mermaid = typeof import('mermaid').default;
let lib: Promise<Mermaid> | null = null;
let seq = 0;

function theme() {
  const cs = getComputedStyle(document.documentElement);
  const v = (n: string) => cs.getPropertyValue(n).trim();
  const dark = matchMedia('(prefers-color-scheme: dark)').matches;
  return {
    darkMode: dark, background: v('--bg'), fontFamily: 'Barlow, system-ui, sans-serif', fontSize: '14px',
    primaryColor: v('--panel'), primaryTextColor: v('--fg'), primaryBorderColor: v('--chip-strong') || v('--line'),
    secondaryColor: v('--chip'), secondaryTextColor: v('--fg'), secondaryBorderColor: v('--line'),
    tertiaryColor: v('--bg'), tertiaryTextColor: v('--fg'), tertiaryBorderColor: v('--line'),
    lineColor: v('--muted'), textColor: v('--fg'), mainBkg: v('--panel'), nodeBorder: v('--chip-strong') || v('--line'),
    clusterBkg: v('--chip'), clusterBorder: v('--line'), titleColor: v('--fg'), edgeLabelBackground: v('--panel'),
    noteBkgColor: v('--chip'), noteTextColor: v('--fg'), noteBorderColor: v('--line'),
  };
}

/** Size a rendered diagram: fit the column when that keeps the labels at least half their natural size, otherwise half
 *  size and the figure scrolls sideways (the pipeline flowchart is several screens wide at full size). */
function fit(el: HTMLElement) {
  const svg = el.querySelector('svg');
  const w = svg?.viewBox?.baseVal?.width;
  if (!svg || !w) return;
  const avail = el.clientWidth - 24;
  svg.removeAttribute('height');
  svg.style.width = `${Math.round(Math.max(Math.min(w, avail), w * 0.5))}px`;
  svg.style.height = 'auto';
}

/** Render every not-yet-rendered `figure.mermaid[data-src]` under root. */
export async function renderMermaid(root: HTMLElement | undefined): Promise<void> {
  const blocks = root ? Array.from(root.querySelectorAll<HTMLElement>('figure.mermaid[data-src]:not([data-done])')) : [];
  if (!blocks.length) return;
  lib ??= import('mermaid').then((m) => m.default);
  const mermaid = await lib;
  mermaid.initialize({ startOnLoad: false, securityLevel: 'strict', theme: 'base', themeVariables: theme(),
    flowchart: { htmlLabels: true, curve: 'basis', useMaxWidth: false } });   // natural size; the figure scrolls sideways
  for (const el of blocks) {
    if (!el.isConnected) continue;
    el.dataset.done = 'pending';
    try {
      const { svg } = await mermaid.render(`mmd-${++seq}`, el.dataset.src ?? '');
      el.innerHTML = svg;
      fit(el);
      el.dataset.done = 'ok';
    } catch {
      el.dataset.done = 'error';   // the source stays visible as code
      document.getElementById(`dmmd-${seq}`)?.remove();   // mermaid leaves an error box behind
    }
  }
}
