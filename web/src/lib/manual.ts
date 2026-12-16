// The manual (2026-12-15): markdown for the /manual pages and links between them. The docs are richer than observation
// bodies (md.ts): headings with anchors, fenced code, Mermaid diagrams, nested lists, quotes and links. Every character is
// HTML-escaped first, so only the tags made here come out; a link is kept only when it points at another manual page or
// at http(s); any other link keeps its text.

export type ManualFile = { path: string; section: string | null; doc: string; title: string; source?: string; status?: string; differs_from_current?: boolean };
export type Heading = { id: string; text: string; level: number };
export type Rendered = { html: string; headings: Heading[]; title: string | null };
/** manual path + anchor -> an href, or null to keep the link's text only */
export type Linker = (path: string, anchor: string) => string | null;

const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

export const slug = (s: string) =>
  s.toLowerCase().replace(/`/g, '').replace(/<[^>]*>/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '') || 'section';

/** The route of a manual file in the current version. */
export function docHref(f: { section: string | null; doc: string }): string {
  if (f.section === 'metrics') return '/manual/metrics';
  return f.section ? `/manual/${f.section}/${f.doc}` : '/manual';
}

/** Links for the current version: manual:path -> /manual/<section>/<doc>#anchor. */
export function currentLinker(files: ManualFile[]): Linker {
  const by = new Map(files.map((f) => [f.path, f]));
  return (path, anchor) => {
    const f = by.get(path);
    return f ? docHref(f) + (anchor ? `#${anchor}` : '') : null;
  };
}

/** Links inside an older version: stay in that version. */
export function versionLinker(date: string, files: ManualFile[]): Linker {
  const have = new Set(files.map((f) => f.path));
  return (path, anchor) => (have.has(path) ? `/manual/history/${date}?file=${encodeURIComponent(path)}` + (anchor ? `#${anchor}` : '') : null);
}

function inline(s: string, link: Linker): string {
  const keep: string[] = [];
  const hold = (h: string) => `\u0000${keep.push(h) - 1}\u0000`;
  let t = s.replace(/\\\|/g, '|');
  t = t.replace(/`([^`]+)`/g, (_, c) => hold(`<code>${esc(c)}</code>`));
  t = t.replace(/\[([^\]\n]+)\]\(([^)\s]+)\)/g, (_, label: string, target: string) => {
    const text = inline(label, () => null);
    if (/^https?:\/\//.test(target)) return hold(`<a href="${esc(target)}" target="_blank" rel="noopener noreferrer">${text}</a>`);
    if (target.startsWith('manual:')) {
      const [p, a = ''] = target.slice(7).split('#');
      const href = link(p, a);
      return hold(href ? `<a href="${esc(href)}">${text}</a>` : text);
    }
    if (target.startsWith('#')) return hold(`<a href="${esc(target)}">${text}</a>`);
    return hold(text);
  });
  t = esc(t)
    .replace(/\*\*(\S(?:.*?\S)?)\*\*/g, '<strong>$1</strong>')
    .replace(/(^|[^*\w])\*(\S(?:[^*]*?\S)?)\*(?!\*)/g, '$1<em>$2</em>');
  return t.replace(/\u0000(\d+)\u0000/g, (_, i) => keep[+i]);
}

const FENCE = /^(\s*)(```+|~~~+)\s*([\w-]*)/;
const HEAD = /^(#{1,6})\s+(.+?)\s*#*\s*$/;
const ITEM = /^(\s*)([-*+]|\d+[.)])\s+(.*)$/;
const ROW = /^\s*\|.*\|\s*$/;
const RULE = /^\s*(?:-{3,}|\*{3,}|_{3,})\s*$/;
const QUOTE = /^\s*>\s?/;
const indent = (l: string) => l.length - l.trimStart().length;

function code(lines: string[], lang: string): string {
  const src = lines.join('\n');
  if (lang === 'mermaid')
    return `<figure class="mermaid" data-src="${esc(src)}"><pre class="code"><code>${esc(src)}</code></pre></figure>`;
  return `<pre class="code"><code>${esc(src)}</code></pre>`;
}

/** Read a fenced block starting at lines[i]; -> [html, next index]. */
function fenced(lines: string[], i: number): [string, number] {
  const m = FENCE.exec(lines[i])!;
  const pad = m[1].length, mark = m[2];
  const body: string[] = [];
  let j = i + 1;
  while (j < lines.length && !lines[j].trimStart().startsWith(mark)) {
    body.push(lines[j].slice(Math.min(pad, indent(lines[j]))));
    j++;
  }
  return [code(body, m[3].toLowerCase()), j + 1];
}

function cells(l: string): string[] {
  const t = l.trim().replace(/\\\|/g, '\u0001').replace(/^\|/, '').replace(/\|$/, '');
  return t.split('|').map((c) => c.trim().replace(/\u0001/g, '\\|'));
}

function table(rows: string[], link: Linker): string {
  const sep = rows.length > 1 && cells(rows[1]).every((c) => /^:?-{2,}:?$/.test(c));
  const head = sep ? `<thead><tr>${cells(rows[0]).map((c) => `<th>${inline(c, link)}</th>`).join('')}</tr></thead>` : '';
  const body = (sep ? rows.slice(2) : rows).map((r) => `<tr>${cells(r).map((c) => `<td>${inline(c, link)}</td>`).join('')}</tr>`).join('');
  return `<div class="wrap"><table>${head}<tbody>${body}</tbody></table></div>`;
}

/** A list block (items, their continuation lines, nested lists and fenced code) -> html. */
function list(lines: string[], link: Linker): string {
  const base = indent(lines[0]);
  const ordered = /\d/.test(ITEM.exec(lines[0])![2]);
  const items: { text: string[]; inner: string[] }[] = [];
  let i = 0;
  while (i < lines.length) {
    const l = lines[i];
    const m = ITEM.exec(l);
    if (m && indent(l) <= base) {
      items.push({ text: [m[3]], inner: [] });
      i++;
      continue;
    }
    const cur = items[items.length - 1];
    if (!cur) { i++; continue; }
    if (FENCE.test(l)) {
      const [h, j] = fenced(lines, i);
      cur.inner.push(h);
      i = j;
      continue;
    }
    if (m) {   // a nested list: every line deeper than this level until the next item at this level
      const sub: string[] = [];
      while (i < lines.length && !(ITEM.test(lines[i]) && indent(lines[i]) <= base)) sub.push(lines[i++]);
      const subItems = sub.filter((x) => x.trim());
      if (subItems.length) cur.inner.push(list(subItems, link));
      continue;
    }
    if (l.trim()) (cur.inner.length ? cur.inner.push(`<p>${inline(l.trim(), link)}</p>`) : cur.text.push(l.trim()));
    i++;
  }
  const tag = ordered ? 'ol' : 'ul';
  return `<${tag}>${items.map((it) => `<li>${inline(it.text.join(' '), link)}${it.inner.join('')}</li>`).join('')}</${tag}>`;
}

const starts = (l: string) => HEAD.test(l) || FENCE.test(l) || ROW.test(l) || ITEM.test(l) || QUOTE.test(l) || RULE.test(l);

/** Markdown -> html, the doc's headings (h2-h4, for the page's contents) and its first h1 (taken out as the page title). */
export function render(text: string, link: Linker, keepTitle = false): Rendered {
  const lines = (text ?? '').replace(/\r\n/g, '\n').split('\n');
  const out: string[] = [];
  const headings: Heading[] = [];
  const used = new Map<string, number>();
  let title: string | null = null;
  let i = 0;
  while (i < lines.length) {
    const l = lines[i];
    if (!l.trim()) { i++; continue; }
    if (FENCE.test(l)) { const [h, j] = fenced(lines, i); out.push(h); i = j; continue; }
    const h = HEAD.exec(l);
    if (h) {
      const level = h[1].length, raw = h[2];
      if (level === 1 && title === null && !keepTitle) { title = raw.replace(/`/g, ''); i++; continue; }
      let id = slug(raw);
      const n = used.get(id) ?? 0;
      used.set(id, n + 1);
      if (n) id = `${id}-${n}`;
      if (level >= 2 && level <= 4) headings.push({ id, text: raw.replace(/`/g, ''), level });
      out.push(`<h${level} id="${id}">${inline(raw, link)}</h${level}>`);
      i++;
      continue;
    }
    if (ROW.test(l)) {
      const rows: string[] = [];
      while (i < lines.length && ROW.test(lines[i])) rows.push(lines[i++]);
      out.push(table(rows, link));
      continue;
    }
    if (RULE.test(l)) { out.push('<hr>'); i++; continue; }
    if (QUOTE.test(l)) {
      const q: string[] = [];
      while (i < lines.length && lines[i].trim() && QUOTE.test(lines[i])) q.push(lines[i++].replace(QUOTE, ''));
      out.push(`<blockquote>${render(q.join('\n'), link, true).html}</blockquote>`);
      continue;
    }
    if (ITEM.test(l)) {
      const block: string[] = [];
      while (i < lines.length) {
        const x = lines[i];
        if (!x.trim()) {   // a blank line ends the list unless the next text is another item or indented under one
          let k = i + 1;
          while (k < lines.length && !lines[k].trim()) k++;
          if (k < lines.length && (ITEM.test(lines[k]) || indent(lines[k]) > indent(block[0]))) { i = k; continue; }
          break;
        }
        if (block.length && !ITEM.test(x) && indent(x) <= indent(block[0]) && starts(x)) break;
        if (block.length && !ITEM.test(x) && indent(x) === 0 && !FENCE.test(x)) {
          // a lazy continuation line of the last item (wrapped text without indent)
          block.push('  ' + x); i++; continue;
        }
        if (FENCE.test(x)) { const m = FENCE.exec(x)!; const mark = m[2]; block.push(x); i++;
          while (i < lines.length && !lines[i].trimStart().startsWith(mark)) block.push(lines[i++]);
          if (i < lines.length) block.push(lines[i++]);
          continue; }
        block.push(x);
        i++;
      }
      out.push(list(block, link));
      continue;
    }
    const para: string[] = [];
    while (i < lines.length && lines[i].trim() && !(para.length && starts(lines[i]))) para.push(lines[i++].trim());
    out.push(`<p>${inline(para.join(' '), link)}</p>`);
  }
  return { html: out.join('\n'), headings, title };
}

/** "2026-12-15" -> "15 Dec 2026" (the manual's dates; data pages use ISO). */
export function longDate(d: string): string {
  const [y, m, day] = d.split('-').map(Number);
  return `${day} ${['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][m - 1]} ${y}`;
}

export const REPOS: Record<string, string> = { web: 'Site', tools: 'Tools', 'claude-brain': 'Plugin' };
