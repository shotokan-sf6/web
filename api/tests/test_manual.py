"""Manual (schema 1.9): publish copies a content-addressed manual store into the snapshot; the API serves versions, docs,
diffs, the timeline and the live metric definitions; validation refuses a manual with private-looking text."""
import gzip, hashlib, json, os, sqlite3, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def _store(d, versions, timeline=()):
    """versions: [(date, {path: text}, milestone)] -> versions.json + blobs/ in d, the way the tools write them."""
    (d / "blobs").mkdir(parents=True, exist_ok=True)
    out, prev = [], {}
    for date, files, ms in versions:
        hashes = {}
        for p, t in files.items():
            h = hashlib.sha256(t.encode()).hexdigest(); hashes[p] = h
            (d / "blobs" / f"{h}.gz").write_bytes(gzip.compress(t.encode(), mtime=0))
        ch = dict(added=sorted(set(hashes) - set(prev)), removed=sorted(set(prev) - set(hashes)),
                  modified=sorted(p for p in hashes if p in prev and prev[p] != hashes[p]))
        out.append(dict(date=date, note=None, milestone=ms, files=hashes, changed=ch, updated_at=date + "T12:00:00"))
        prev = hashes
    (d / "versions.json").write_text(json.dumps({"format": 1, "versions": out}), encoding="utf-8")
    (d / "timeline.json").write_text(json.dumps(list(timeline)), encoding="utf-8")


def _index(paths):
    return json.dumps({"sections": [{"id": "overview", "title": "Overview"}, {"id": "pages", "title": "Pages"}],
                       "files": [{"path": p, "section": p.split("/")[0].replace(".md", ""), "doc": os.path.basename(p)[:-3],
                                  "title": p, "source": "test"} for p in paths]})


def _publish(tmp_path, store):
    src = tmp_path / "demo_source.db"
    subprocess.run([sys.executable, os.path.join(ROOT, "publish", "demo", "make_demo.py"), str(src)], check=True)
    cfg = tmp_path / "publish.json"; cfg.write_text(json.dumps({"manual_dir": str(store)}), encoding="utf-8")
    return subprocess.run([sys.executable, os.path.join(ROOT, "publish", "publish.py"), "--source", str(src), "--config", str(cfg),
                           "--out", str(tmp_path / "data")], capture_output=True, text=True)


V1 = {"overview.md": "# Overview\n\nLine one.\nLine two.\n", "pages/a.md": "# Page A\n\nSame text.\n"}
V2 = {"overview.md": "# Overview\n\nLine one.\nLine 2, changed.\nLine three.\n", "pages/a.md": "# Page A\n\nSame text.\n"}


def test_manual_publish_and_api(tmp_path, client):
    store = tmp_path / "manual"
    _store(store, [("2026-12-14", {**V1, "index.json": _index(V1)}, "first"),
                   ("2026-12-15", {**V2, "index.json": _index(V2)}, None)],
           [{"date": "2026-12-15", "repo": "web", "version": None, "title": "manual", "body": "- added /manual"}])
    r = _publish(tmp_path, store)
    assert r.returncode == 0, r.stdout + r.stderr
    con = sqlite3.connect(tmp_path / "data" / "current.db")
    assert con.execute("select count(*) from manual_versions").fetchone()[0] == 2
    # page A and index.json are the same in both versions: one blob each; overview twice
    assert con.execute("select count(*) from manual_blobs").fetchone()[0] == 4
    con.close()

    # point the running API at this snapshot (db.engine() reopens on a new path)
    from app import settings, db
    old = settings.DB_PATH
    settings.DB_PATH = str(tmp_path / "data" / "current.db")
    try:
        o = client.get("/api/v1/manual").json()["data"]
        assert o["available"] and o["current"]["date"] == "2026-12-15" and len(o["versions"]) == 2
        assert {f["path"] for f in o["files"]} == {"overview.md", "pages/a.md"}
        d = client.get("/api/v1/manual/doc", params={"path": "overview.md", "date": "2026-12-14"}).json()["data"]
        assert "Line two." in d["body"] and d["changed_since"] is True
        assert client.get("/api/v1/manual/doc", params={"path": "nope.md"}).status_code == 404
        v = client.get("/api/v1/manual/versions/2026-12-15").json()["data"]
        st = {f["path"]: f["status"] for f in v["files"]}
        assert st == {"overview.md": "modified", "pages/a.md": "same", "index.json": "same"}
        df = client.get("/api/v1/manual/diff", params={"path": "overview.md", "date": "2026-12-14"}).json()["data"]
        assert df["added"] == 2 and df["removed"] == 1
        assert {"op": "del", "text": "Line two."} in df["ops"] and {"op": "add", "text": "Line three."} in df["ops"]
        h = client.get("/api/v1/manual/history").json()["data"]
        assert h["days"][0]["date"] == "2026-12-15" and h["days"][0]["entries"][0]["title"] == "manual"
        assert h["days"][1]["version"]["milestone"] == "first"
        m = client.get("/api/v1/manual/metrics").json()["data"]
        assert m["n"] > 0 and all(x["scaling"] for g in m["groups"] for x in g["metrics"])
        assert not any("Sean," in (x["meaning"] or "") for g in m["groups"] for x in g["metrics"])
    finally:
        settings.DB_PATH = old


def test_manual_absent(client):
    assert client.get("/api/v1/manual").json()["data"] == {"available": False}
    assert client.get("/api/v1/manual/history").json()["data"]["days"] == []
    assert client.get("/api/v1/manual/metrics").json()["data"]["n"] > 0     # the demo carries metric_defs


def test_manual_leak_refused(tmp_path):
    store = tmp_path / "manual"
    bad = {"overview.md": "# Overview\n\nCFN 1234567890 here.\n"}
    _store(store, [("2026-12-15", {**bad, "index.json": _index(bad)}, None)])
    r = _publish(tmp_path, store)
    built = [l.split()[1] for l in r.stdout.splitlines() if l.startswith("built ")]
    for b in built:   # a snapshot that fails validation stays in publish/out for inspection; this one is a test's
        if os.path.exists(b): os.remove(b)
    assert r.returncode == 1 and "private-looking text" in r.stdout
