// Minimal markdown for observation bodies (2026-12-01): paragraphs, "- " lists, "| a | b |" tables (2026-12-03), **bold**, *italic* and `code`.
// The text is HTML-escaped first, so only these tags can come out. Underscores are left alone (set keys and
// tool names use them).
const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

const inline = (s: string) =>
  esc(s)
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/\*\*(\S(?:.*?\S)?)\*\*/g, '<strong>$1</strong>')
    .replace(/(^|[^*\w])\*(\S(?:[^*]*?\S)?)\*(?!\*)/g, '$1<em>$2</em>');

const isList = (l: string) => /^\s*[-*] /.test(l);
const isRow = (l: string) => /^\s*\|.*\|\s*$/.test(l);
const cells = (l: string) => l.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map((c) => c.trim());

function table(rows: string[]): string {
  // a "|---|---|" line after the first row makes that row the header
  const sep = rows.length > 1 && /^\s*\|?\s*:?-{3,}/.test(rows[1]) && cells(rows[1]).every((c) => /^:?-+:?$/.test(c));
  const head = sep ? `<thead><tr>${cells(rows[0]).map((c) => `<th>${inline(c)}</th>`).join('')}</tr></thead>` : '';
  const body = (sep ? rows.slice(2) : rows).map((r) => `<tr>${cells(r).map((c) => `<td>${inline(c)}</td>`).join('')}</tr>`).join('');
  return `<div class="wrap"><table>${head}<tbody>${body}</tbody></table></div>`;
}

export function md(text: string | null | undefined): string {
  if (!text) return '';
  const out: string[] = [];
  for (const block of text.replace(/\r\n/g, '\n').split(/\n\s*\n/)) {
    const lines = block.split('\n').filter((l) => l.trim());
    // a block can mix a lead-in sentence, a "- " list and a "| a | b |" table (2026-12-03): render each run on its own
    let i = 0;
    while (i < lines.length) {
      const kind = isRow(lines[i]) ? 'table' : isList(lines[i]) ? 'list' : 'text';
      let j = i + 1;
      while (j < lines.length && (isRow(lines[j]) ? 'table' : isList(lines[j]) ? 'list' : 'text') === kind) j++;
      const run = lines.slice(i, j);
      if (kind === 'table') out.push(table(run));
      else if (kind === 'list') out.push('<ul>' + run.map((l) => `<li>${inline(l.replace(/^\s*[-*] /, ''))}</li>`).join('') + '</ul>');
      else out.push(`<p>${run.map(inline).join('<br>')}</p>`);
      i = j;
    }
  }
  return out.join('');
}
