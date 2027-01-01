"""The manual (/manual, schema 1.9): content-addressed versions of the docs, the CHANGELOG timeline, and the live metric
definitions. Snapshots before 1.9, or built without a manual_dir, have no manual: every function then says so."""
import difflib, functools, gzip, json, re
from .. import db
from ..db import rows, one
from ..util import loads

KIND = {"count": "per round", "rate": "rate (%), pooled", "ratio": "ratio, pooled", "gap": "percentage points, pooled", "share": "share of damage taken (%)",
        "base": "base count (n)", "value": "value"}


def available():
    return bool(rows("select 1 as x from sqlite_master where type='table' and name='manual_versions'")) and \
        bool(one("select count(*) as n from manual_versions")["n"])


@functools.lru_cache(maxsize=512)
def _blob(snapshot_id, sha):
    r = one("select body from manual_blobs where sha=:s", s=sha)
    return gzip.decompress(r["body"]).decode("utf-8") if r else None


def blob(sha):
    return _blob(db.meta()["id"], sha)


def _version_row(date=None):
    if date:
        return one("select * from manual_versions where date=:d", d=date)
    return one("select * from manual_versions order by date desc limit 1")


def _index(files):
    """A version's catalog (its index.json): sections and files with titles; [] for files it doesn't list."""
    h = files.get("index.json")
    idx = loads(blob(h), {}) if h else {}
    return idx.get("sections", []), [f for f in idx.get("files", []) if f["path"] in files]


def _version(r):
    files = loads(r["files_json"], {})
    return {"date": r["date"], "note": r["note"], "milestone": r["milestone"], "updated_at": r["updated_at"],
            "changed": loads(r["changed_json"], {}), "n_files": len(files)}


def overview():
    """The current (newest) version's catalog and every version's summary."""
    if not available():
        return {"available": False}
    cur = _version_row()
    sections, files = _index(loads(cur["files_json"], {}))
    versions = [_version(r) for r in rows("select * from manual_versions order by date desc")]
    return {"available": True, "current": _version(cur), "sections": sections, "files": files, "versions": versions}


def doc(path, date=None):
    """One file as of a version (the newest by default): its text and catalog entry."""
    if not available():
        return None
    r = _version_row(date)
    if not r:
        return None
    files = loads(r["files_json"], {})
    if path not in files:
        return None
    _, idx = _index(files)
    meta = next((f for f in idx if f["path"] == path), {"path": path, "title": path})
    cur = _version_row()
    return {**meta, "date": r["date"], "current_date": cur["date"], "body": blob(files[path]),
            "changed_since": loads(cur["files_json"], {}).get(path) != files[path]}


def version(date):
    """One version: its summary and catalog, each file marked added / modified / same against the version before it, and
    whether it differs from the newest version."""
    if not available():
        return None
    r = _version_row(date)
    if not r:
        return None
    files = loads(r["files_json"], {})
    cur = loads(_version_row()["files_json"], {})
    ch = loads(r["changed_json"], {})
    sections, idx = _index(files)
    listed = {f["path"] for f in idx}
    idx += [{"path": p, "title": "Manual catalog" if p == "index.json" else p, "section": None, "doc": p} for p in sorted(files) if p not in listed]
    for f in idx:
        f["status"] = "added" if f["path"] in ch.get("added", []) else "modified" if f["path"] in ch.get("modified", []) else "same"
        f["differs_from_current"] = cur.get(f["path"]) != files[f["path"]]
    return {**_version(r), "sections": sections, "files": idx, "removed": ch.get("removed", []),
            "current_date": _version_row()["date"]}


def diff(path, date, context=3):
    """Line diff of one file: the version on `date` -> the newest version. Runs of unchanged lines beyond `context` collapse
    into a 'skip' row."""
    if not available():
        return None
    old_r, new_r = _version_row(date), _version_row()
    if not old_r:
        return None
    of, nf = loads(old_r["files_json"], {}), loads(new_r["files_json"], {})
    if path not in of and path not in nf:
        return None
    a = (blob(of[path]) if path in of else "").split("\n")
    b = (blob(nf[path]) if path in nf else "").split("\n")
    ops, added, removed = [], 0, 0
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            seg = a[i1:i2]
            if len(seg) > 2 * context + 1:
                head = seg[:context] if ops else []
                tail = seg[-context:] if i2 < len(a) else []
                ops += [{"op": "same", "text": t} for t in head]
                ops.append({"op": "skip", "n": len(seg) - len(head) - len(tail)})
                ops += [{"op": "same", "text": t} for t in tail]
            else:
                ops += [{"op": "same", "text": t} for t in seg]
        else:
            ops += [{"op": "del", "text": t} for t in a[i1:i2]]
            ops += [{"op": "add", "text": t} for t in b[j1:j2]]
            removed += i2 - i1; added += j2 - j1
    return {"path": path, "from": old_r["date"], "to": new_r["date"], "added": added, "removed": removed,
            "identical": of.get(path) == nf.get(path), "ops": ops}


def attribution(s):
    """Dated personal tags "(Name, 2026-12-14)" -> "(2026-12-14)": the tools' manual.attribution, which their leak check
    applies to the same text, so the live metrics page shows what was checked."""
    s = re.sub(r" ?\(([A-Z][a-z]+), (\d{4}-\d\d-\d\d)\)", r" (\2)", s or "")
    return re.sub(r"\b[A-Z][a-z]+, (\d{4}-\d\d-\d\d)\b", r"\1", s)


def metrics():
    """Every metric definition, live from the snapshot's metric_defs (the registry the pages read), grouped. Falls back to the
    newest manual version's metrics.json for a snapshot without metric_defs."""
    have = rows("select 1 as x from sqlite_master where type='table' and name='metric_defs'")
    order = []
    if available():
        h = loads(_version_row()["files_json"], {}).get("metrics.json")
        mj = loads(blob(h), {}) if h else {}
        order = mj.get("groups", [])
    else:
        mj = {}
    if have:
        ms = [{"key": r["key"], "label": r["label"], "group": r["grp"], "kind": r["kind"], "num": r["num"], "den": r["den"], "num2": r.get("num2"), "den2": r.get("den2"), "min_n": r.get("min_n"),
               "per": r["per"], "better": r["better"], "meaning": attribution(r["meaning"]), "since": r["since"],
               "aliases": [a for a in (r["aliases"] or "").split(",") if a]}
              for r in rows("select * from metric_defs")]
        source = "metric_defs"
    else:
        ms, source = mj.get("metrics", []), "manual"
    for m in ms:
        m["scaling"] = (f"per {m['per']}" if m["kind"] == "count" and m.get("per") else KIND.get(m["kind"], m["kind"]))
    groups = order + [g for g in dict.fromkeys(m["group"] for m in ms) if g not in order]
    return {"source": source, "n": len(ms), "groups": [{"group": g, "metrics": [m for m in ms if m["group"] == g]} for g in groups
                                                        if any(m["group"] == g for m in ms)]}


def history():
    """Every manual version and every CHANGELOG entry, grouped by date, newest first."""
    if not available():
        return {"available": False, "days": []}
    days = {}
    for r in rows("select * from manual_versions order by date desc"):
        v = _version(r)
        _, idx = _index(loads(r["files_json"], {}))
        titles = {f["path"]: f["title"] for f in idx}
        v["pages"] = [{"path": p, "title": titles.get(p, p), "how": k} for k in ("added", "modified", "removed")
                      for p in v["changed"].get(k, [])]
        days.setdefault(r["date"], {"date": r["date"], "version": None, "entries": []})["version"] = v
    for e in rows("select date, repo, version, title, body from manual_timeline order by date desc, repo, rowid"):
        days.setdefault(e["date"], {"date": e["date"], "version": None, "entries": []})["entries"].append(e)
    return {"available": True, "current": _version_row()["date"], "days": [days[d] for d in sorted(days, reverse=True)]}
