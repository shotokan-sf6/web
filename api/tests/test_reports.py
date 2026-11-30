"""Reports: the publish step loads safe HTML reports from reports_dir and skips unsafe ones."""
import json, os, sqlite3, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

GOOD = """<!doctype html><html><head><meta charset="utf-8"><title>Ryuko vs everyone</title>
<meta name="shotokan-date" content="2026-11-30">
<meta name="shotokan-players" content="Ryuko, Nobody Here">
<meta name="shotokan-summary" content="What Ryuko can learn.">
<style>body{color:#222}</style></head><body><h1>Report</h1></body></html>"""
BAD = {
    "script.html": "<html><head><title>x</title></head><body><script>alert(1)</script></body></html>",
    "handler.html": "<html><head><title>x</title></head><body><img src=data:, onerror=alert(1)></body></html>",
    "external.html": '<html><head><title>x</title><link rel="stylesheet" href="https://example.com/x.css"></head><body></body></html>',
}


def test_reports_publish(tmp_path):
    src = tmp_path / "demo_source.db"
    subprocess.run([sys.executable, os.path.join(ROOT, "publish", "demo", "make_demo.py"), str(src)], check=True)
    rep = tmp_path / "reports"; rep.mkdir()
    (rep / "ryuko-report.html").write_text(GOOD, encoding="utf-8")
    for name, body in BAD.items():
        (rep / name).write_text(body, encoding="utf-8")
    cfg = tmp_path / "publish.json"
    cfg.write_text(json.dumps({"reports_dir": "reports"}), encoding="utf-8")
    out = subprocess.run([sys.executable, os.path.join(ROOT, "publish", "publish.py"), "--source", str(src), "--config", str(cfg),
                          "--out", str(tmp_path / "data")], check=True, capture_output=True, text=True).stdout
    for name in BAD:
        assert f"skipped {name}" in out
    con = sqlite3.connect(tmp_path / "data" / "current.db")
    rows = con.execute("select report_id, written_at, title, summary, players_json from reports").fetchall()
    assert len(rows) == 1
    rid, date, title, summary, players = rows[0]
    assert (rid, date, title, summary) == ("ryuko-report", "2026-11-30", "Ryuko vs everyone", "What Ryuko can learn.")
    players = json.loads(players)
    assert players[0]["name"] == "Ryuko" and players[0]["player_id"]
    assert players[1] == {"name": "Nobody Here", "player_id": None}


def test_reports_skipped_when_anonymized(tmp_path):
    src = tmp_path / "demo_source.db"
    subprocess.run([sys.executable, os.path.join(ROOT, "publish", "demo", "make_demo.py"), str(src)], check=True)
    rep = tmp_path / "reports"; rep.mkdir()
    (rep / "ryuko-report.html").write_text(GOOD, encoding="utf-8")
    cfg = tmp_path / "publish.json"
    cfg.write_text(json.dumps({"reports_dir": "reports", "anonymize": True}), encoding="utf-8")
    subprocess.run([sys.executable, os.path.join(ROOT, "publish", "publish.py"), "--source", str(src), "--config", str(cfg),
                    "--out", str(tmp_path / "data")], check=True, capture_output=True)
    con = sqlite3.connect(tmp_path / "data" / "current.db")
    assert con.execute("select count(*) from reports").fetchone()[0] == 0
