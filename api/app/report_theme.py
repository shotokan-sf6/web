"""The Dojo Board theme for reports (DESIGN.md, "Reports"): paper sheets pinned on the dark desk wall, bold condensed headings,
headband-red numerals on ordered lists, belt-style chips and tally tables.

Reports are self-contained HTML files written one at a time, with their own stylesheets. Rather than rewrite each one, the API
restyles them when it serves them:
  - the theme stylesheet goes in last, so it wins over the report's own rules;
  - every section that starts with an <h2> directly inside <body> or <main> is wrapped in <section class="sheet">, and what comes
    before the first <h2> (title, byline, contents) becomes the title sheet. Headings nested deeper are left where they are.
The report file itself is never changed. Fonts load from the site's own /fonts/ folder (the CSP allows font-src 'self').
"""
import functools
import re
from html.parser import HTMLParser

CSS = r"""
@font-face{font-family:"Barlow";src:url(/fonts/barlow-latin-400-normal.woff2) format("woff2");font-weight:400;font-display:swap}
@font-face{font-family:"Barlow";src:url(/fonts/barlow-latin-600-normal.woff2) format("woff2");font-weight:600;font-display:swap}
@font-face{font-family:"Barlow Condensed";src:url(/fonts/barlow-condensed-latin-500-normal.woff2) format("woff2");font-weight:500;font-display:swap}
@font-face{font-family:"Barlow Condensed";src:url(/fonts/barlow-condensed-latin-700-normal.woff2) format("woff2");font-weight:700;font-display:swap}
@font-face{font-family:"JetBrains Mono";src:url(/fonts/jetbrains-mono-latin-400-normal.woff2) format("woff2");font-weight:400;font-display:swap}
@font-face{font-family:"JetBrains Mono";src:url(/fonts/jetbrains-mono-latin-700-normal.woff2) format("woff2");font-weight:700;font-display:swap}

/* the wall is the site's desk; the sheets are paper in both themes */
html.dojo{--wall:#e8e7e2;--paper:#fbf8f1;--ink:#1b1a17;--muted:#5a5449;--rule:#ddd5c6;--tint:#f1ebdf;--belt:#1b1a17;--on-belt:#fbf8f1;
  --wall-ink:#5a5f6a;--red:#b3261b;--green:#1d6b3c;--blue:#1d5fb0;--orange:#9c4507;--gold:#7d6200;
  --body:"Barlow",system-ui,sans-serif;--display:"Barlow Condensed","Barlow",system-ui,sans-serif;--num:"JetBrains Mono",ui-monospace,monospace;
  background:var(--wall)!important;color-scheme:light}
@media (prefers-color-scheme:dark){html.dojo{--wall:#0f1115;--wall-ink:#9ba1ae}}
html.dojo body{background:transparent!important;color:var(--ink)!important;font-family:var(--body)!important;font-size:16px;line-height:1.55;
  max-width:880px!important;margin:0 auto!important;padding:18px 14px 28px!important}
html.dojo main{max-width:none!important;margin:0!important;padding:0!important;background:none!important}
html.dojo .sheet{display:block;background:var(--paper);color:var(--ink);border-radius:4px;padding:22px 26px 18px;margin:0 0 14px;
  box-shadow:0 1px 0 rgba(0,0,0,.08),0 6px 18px -10px rgba(0,0,0,.45)}
html.dojo .sheet.title{border-top:6px solid var(--red);padding-top:20px}
html.dojo .sheet>:first-child{margin-top:0!important}
html.dojo .sheet>:last-child{margin-bottom:0!important}

/* type */
html.dojo h1,html.dojo h2,html.dojo h3,html.dojo h4{font-family:var(--display)!important;font-weight:700!important;color:var(--ink)!important;
  letter-spacing:-.005em;line-height:1.1;border:0!important;padding:0!important;background:none!important}
html.dojo h1{font-size:clamp(2rem,1.4rem + 2.6vw,2.9rem)!important;margin:0 0 6px!important}
html.dojo h2{font-size:1.75rem!important;margin:0 0 10px!important}
html.dojo h3{font-size:1.25rem!important;margin:22px 0 6px!important}
html.dojo h4{font-size:1.05rem!important;margin:16px 0 4px!important}
html.dojo p,html.dojo li{max-width:72ch}
html.dojo a{color:var(--blue)!important;text-underline-offset:2px}
html.dojo .byline,html.dojo .meta,html.dojo .note,html.dojo .muted,html.dojo .small,html.dojo footer{color:var(--muted)!important}
html.dojo .byline,html.dojo .meta{font-size:.9rem}
html.dojo .note,html.dojo .small,html.dojo footer{font-size:.84rem!important}
html.dojo .lede{font-size:1.15rem!important;line-height:1.5;color:var(--ink)!important}
html.dojo .num,html.dojo td.num,html.dojo code{font-family:var(--num)!important;font-size:.92em;font-variant-numeric:tabular-nums}
html.dojo code{background:var(--tint)!important;padding:0 4px;border-radius:3px}
html.dojo pre{background:var(--tint)!important;border-radius:4px;font-family:var(--num);font-size:.85rem}
html.dojo body>:not(.sheet):not(main),html.dojo main>:not(.sheet){color:var(--wall-ink)!important}
html.dojo hr{border:0;border-top:1px solid var(--rule)}

/* numbered lessons: an ordered list is a real sequence, so its numbers get the headband red */
html.dojo ol:not(nav ol){list-style:none!important;counter-reset:dojo;padding-left:0!important;margin:10px 0 14px!important}
html.dojo ol:not(nav ol)>li{counter-increment:dojo;display:grid;grid-template-columns:2.4rem minmax(0,1fr);column-gap:4px;margin:0 0 10px!important}
html.dojo ol:not(nav ol)>li::before{content:counter(dojo);grid-row:1 / span 20;font-family:var(--num);font-weight:700;font-size:1.45rem;line-height:1.05;color:var(--red)}
html.dojo ol:not(nav ol)>li>*{grid-column:2}

/* contents: a row of black belts */
html.dojo nav{margin:14px 0 0!important;padding:0!important;background:none!important;border:0!important}
html.dojo nav p,html.dojo nav strong{font-family:var(--display);font-weight:500;font-size:.95rem;color:var(--muted)!important;margin:0 0 6px!important}
html.dojo nav ol,html.dojo nav ul{list-style:none!important;display:flex;flex-wrap:wrap;gap:6px;padding:0!important;margin:0!important}
html.dojo nav li{margin:0!important}
html.dojo nav a{display:inline-block;background:var(--belt);color:var(--on-belt)!important;text-decoration:none;border-radius:3px;
  padding:4px 10px;font-weight:600;font-size:.84rem}
html.dojo nav a:hover{background:var(--red)}

/* tallies */
html.dojo .wrap{overflow-x:auto}
html.dojo table{border-collapse:collapse!important;width:100%;margin:12px 0 16px!important;background:transparent!important;font-size:.92rem!important;border:0!important}
html.dojo th,html.dojo td{border:0!important;border-bottom:1px solid var(--rule)!important;padding:7px 10px!important;background:transparent!important;color:var(--ink)}
html.dojo thead th,html.dojo tr:first-child>th{font-family:var(--display)!important;font-weight:500!important;font-size:.95rem;color:var(--muted)!important;
  border-bottom:2px solid var(--ink)!important;vertical-align:bottom;text-transform:none!important;letter-spacing:0!important}
html.dojo tbody th{font-family:var(--display);font-weight:500;font-size:1rem}
html.dojo td.num,html.dojo th.num{text-align:right}
html.dojo tbody tr:hover>*{background:var(--tint)!important}

/* outcomes: words carry the meaning, colour backs it up */
html.dojo .better,html.dojo .good{color:var(--green)!important;font-weight:600}
html.dojo .worse,html.dojo .bad{color:var(--red)!important;font-weight:600}
html.dojo .chip,html.dojo .flag{display:inline-block;background:var(--belt)!important;color:var(--on-belt)!important;border:0!important;border-radius:3px;
  padding:1px 8px;font-size:.78rem;font-weight:600;line-height:1.5;vertical-align:1px}
html.dojo .flag.u{background:var(--orange)!important}
html.dojo .verdict{display:inline-block;border:2px solid currentColor;border-radius:3px;padding:0 7px;font-family:var(--display);font-weight:700;
  font-size:.95rem;transform:rotate(-2deg);background:none!important}

/* boxes on the sheet: practise cards, caveats */
html.dojo .try,html.dojo .box,html.dojo .caveat{background:var(--tint)!important;border:0!important;border-left:4px solid var(--belt)!important;
  border-radius:3px;padding:12px 16px!important;margin:12px 0!important;color:var(--ink)!important}
html.dojo .try{border-left-color:var(--red)!important}
html.dojo .caveat{border-left-color:var(--gold)!important}
html.dojo .cols{gap:14px}
html.dojo figure{margin:12px 0}

@media (max-width:600px){html.dojo body{padding:10px 8px 20px!important;font-size:15.5px}
  html.dojo .sheet{padding:16px 14px 14px}html.dojo h2{font-size:1.5rem!important}
  html.dojo ol:not(nav ol)>li{grid-template-columns:2rem minmax(0,1fr)}}
@media print{html.dojo{background:#fff!important}html.dojo .sheet{box-shadow:none;break-inside:avoid-page}}
"""


class _Scan(HTMLParser):
    """Finds the h2 headings that sit directly inside <body> or <main>, and where those containers open and close."""
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}

    def __init__(self, text):
        super().__init__(convert_charrefs=False)
        self.text = text
        self.lines = [0]
        for m in re.finditer("\n", text):
            self.lines.append(m.end())
        self.stack = []             # [(tag, id)]
        self.open = {}              # id -> offset just after the start tag
        self.ends = {}             # id -> offset of the end tag
        self.h2 = {}                # id -> [offsets of h2 start tags]
        self.n = 0

    def _off(self):
        line, col = self.getpos()
        return self.lines[line - 1] + col

    def handle_starttag(self, tag, attrs):
        if tag in self.VOID:
            return
        off = self._off()
        if tag == "h2" and self.stack and self.stack[-1][0] in ("body", "main"):
            self.h2.setdefault(self.stack[-1][1], []).append(off)
        self.n += 1
        if tag in ("body", "main"):
            self.open[self.n] = off + len(self.get_starttag_text() or "")
        self.stack.append((tag, self.n))

    def handle_endtag(self, tag):
        if not any(t == tag for t, _ in self.stack):
            return
        off = self._off()
        while self.stack:
            t, i = self.stack.pop()
            if t in ("body", "main") and i not in self.ends:
                self.ends[i] = off
            if t == tag:
                break


def _sheets(text):
    s = _Scan(text)
    try:
        s.feed(text)
        s.close()
    except Exception:
        return text
    # the innermost container that holds the sections (main if present, else body)
    cands = [i for i in s.h2 if i in s.open and i in s.ends]
    if not cands:
        return text
    cid = max(cands)
    heads = s.h2[cid]
    lead = text[s.open[cid]:heads[0]].strip()
    ins = [(s.open[cid], '<section class="sheet title">')] if lead else []
    for k, off in enumerate(heads):
        ins.append((off, ('</section>' if k or lead else '') + '<section class="sheet">'))
    ins.append((s.ends[cid], "</section>"))
    out, last = [], 0
    for off, frag in sorted(ins, key=lambda x: x[0]):
        out.append(text[last:off])
        out.append(frag)
        last = off
    out.append(text[last:])
    return "".join(out)


@functools.lru_cache(maxsize=64)
def apply(text: str) -> str:
    """The report's HTML with the Dojo Board theme applied. Returns the input unchanged if it can't find its structure."""
    t = _sheets(text)
    t, n = re.subn(r"<html\b([^>]*)>", lambda m: _add_class(m.group(0)), t, count=1, flags=re.I)
    if not n:
        t = '<html class="dojo">' + t
    style = '<style id="shotokan-dojo">' + CSS + "</style>"
    t, n = re.subn(r"</head>", style + "</head>", t, count=1, flags=re.I)
    if not n:
        t += style
    return t


def _add_class(tag):
    m = re.search(r'class\s*=\s*(["\'])(.*?)\1', tag, re.I)
    if m:
        return tag[:m.start(2)] + m.group(2) + " dojo" + tag[m.end(2):]
    return tag[:-1] + ' class="dojo">'
