"""reports: standalone HTML reports (coaching write-ups for a training group) from cfg['reports_dir'].

Each report is one self-contained .html file (inline CSS, no scripts, no external files). Metadata comes from the file:
  <title>                                           the report's title
  <meta name="shotokan-date" content="YYYY-MM-DD">  when it was written (default: the file's modified date)
  <meta name="shotokan-players" content="A, B">     player names it covers; each is linked to the player when the name is in the snapshot
  <meta name="shotokan-summary" content="...">      one or two lines for the list page
  <meta name="shotokan-id" content="...">           URL id (default: the file name without .html)

The content never lives in the repo: only this loader does. Reports are skipped (with a message) if they contain a <script>
tag, an inline event handler or an external resource, and the whole step is skipped for anonymized snapshots, since reports
name players in free text.
"""
import datetime, glob, html, json, os, re

ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,80}$")
UNSAFE = [
    (re.compile(r"<script\b", re.I), "a <script> tag"),
    (re.compile(r"\son[a-z]+\s*=", re.I), "an inline event handler"),
    (re.compile(r"""(?:src|href)\s*=\s*["']?\s*(?:https?:|//|javascript:)""", re.I), "an external or javascript: link"),
    (re.compile(r"""url\(\s*["']?\s*(?:https?:|//)""", re.I), "an external url() in CSS"),
    (re.compile(r"@import", re.I), "a CSS @import"),
    (re.compile(r"<(?:iframe|object|embed|form)\b", re.I), "an embedded frame, object or form"),
]


def _meta(text, name):
    m = re.search(r'<meta\s+name=["\']' + re.escape(name) + r'["\']\s+content=["\'](.*?)["\']\s*/?>', text, re.I | re.S)
    return html.unescape(m.group(1).strip()) if m else None


def parse(path):
    """-> dict of the report's fields, or (None, reason) when it can't be published."""
    text = open(path, encoding="utf-8").read()
    for rx, what in UNSAFE:
        if rx.search(text):
            return None, f"contains {what}"
    rid = (_meta(text, "shotokan-id") or os.path.splitext(os.path.basename(path))[0]).lower()
    if not ID_RE.match(rid):
        return None, f"id {rid!r} must be lowercase letters, digits and dashes"
    t = re.search(r"<title>(.*?)</title>", text, re.I | re.S)
    date = _meta(text, "shotokan-date") or datetime.date.fromtimestamp(os.path.getmtime(path)).isoformat()
    players = [p.strip() for p in (_meta(text, "shotokan-players") or "").split(",") if p.strip()]
    return dict(id=rid, title=html.unescape(t.group(1).strip()) if t else rid, written_at=date,
                summary=_meta(text, "shotokan-summary") or "", players=players, html=text), None


def build(con, cfg):
    d = cfg.get("reports_dir")
    if not d or not os.path.isdir(d):
        return 0
    if cfg.get("anonymize"):
        print("  reports: skipped (anonymized snapshot)")
        return 0
    names = {}
    for pid, name in con.execute("select player_id, name from players"):
        names.setdefault(name.lower(), pid)
    try:   # other names a player has used, when the source carries them
        for pid, name in con.execute("select player_id, name from player_names"):
            names.setdefault(name.lower(), pid)
    except Exception:
        pass
    n = 0
    for p in sorted(glob.glob(os.path.join(d, "*.html"))):
        r, why = parse(p)
        if not r:
            print(f"  reports: skipped {os.path.basename(p)}: {why}")
            continue
        players = [dict(name=x, player_id=names.get(x.lower())) for x in r["players"]]
        con.execute("insert or replace into reports values (?,?,?,?,?,?)",
                    (r["id"], r["written_at"], r["title"], r["summary"], json.dumps(players), r["html"]))
        n += 1
    return n
