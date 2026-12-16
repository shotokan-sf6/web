"""manual: the site manual (/manual) from cfg['manual_dir'], the tools' manual store (2026-12-15, schema 1.9).

The store is written by the tools (`py tools/cli.py manual build`, run by `cli.py publish`); this module only copies it:
  versions.json     {"versions": [{date, note, milestone, files: {path: sha256}, changed: {added, modified, removed}, updated_at}]}
  blobs/<sha>.gz    one gzipped UTF-8 file body per distinct content (shared by every version that has it)
  timeline.json     [{date, repo, version, title, body}]: the repos' CHANGELOG entries
The texts arrive anonymized and leak-checked by the tools; publish.validate() checks the hashes again and refuses a
snapshot whose manual holds a CFN-like number or a drive path. Every version and blob is copied, so the site can show
any version and diff it against the latest, and each snapshot is a full copy of the history. Empty without manual_dir.
"""
import gzip, hashlib, json, os


def build(con, cfg):
    d = cfg.get("manual_dir")
    if not d or not os.path.isfile(os.path.join(d, "versions.json")):
        return 0
    st = json.load(open(os.path.join(d, "versions.json"), encoding="utf-8"))
    used = set()
    for v in st.get("versions", []):
        con.execute("insert into manual_versions values (?,?,?,?,?,?)",
                    (v["date"], v.get("note"), v.get("milestone"), json.dumps(v["files"], sort_keys=True),
                     json.dumps(v.get("changed") or {}), v.get("updated_at")))
        used |= set(v["files"].values())
    for h in sorted(used):
        p = os.path.join(d, "blobs", h + ".gz")
        if not os.path.exists(p):
            raise RuntimeError(f"manual: blob {h} missing from {d}")
        body = open(p, "rb").read()
        if hashlib.sha256(gzip.decompress(body)).hexdigest() != h:
            raise RuntimeError(f"manual: blob {h} does not match its hash")
        con.execute("insert into manual_blobs values (?,?)", (h, body))
    tl = os.path.join(d, "timeline.json")
    if os.path.exists(tl):
        con.executemany("insert into manual_timeline values (?,?,?,?,?)",
                        [(e["date"], e["repo"], e.get("version"), e.get("title"), e.get("body"))
                         for e in json.load(open(tl, encoding="utf-8"))])
    return len(st.get("versions", []))
