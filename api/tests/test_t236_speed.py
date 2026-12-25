"""T-236 (2026-12-25): the set lists' queries use their indexes, answers are compressed, and the server's swap script accepts a
matching checksum in place of its own integrity check and refuses a wrong one."""
import hashlib, os, shutil, sqlite3, subprocess
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _db():
    from app import settings   # not at the top: the client fixture sets the path before app is first imported
    return settings.DB_PATH


def _con():
    return sqlite3.connect(f"file:{_db()}?mode=ro", uri=True)


def test_copied_tables_keep_their_column_types(client):
    types = {r[1]: r[2] for r in _con().execute("pragma table_info(players)")}
    assert types["player_id"] == "INTEGER" and types["name"] == "TEXT"


def test_set_lists_search_by_index(client):
    plan = [r[3] for r in _con().execute("""explain query plan select ss.set_key, a.name, b.name,
        (select max(g.played_time) from games g where g.set_key = ss.set_key)
        from set_summary ss join players a on a.player_id=ss.p1_id join players b on b.player_id=ss.p2_id""")]
    assert not any(p in ("SCAN a", "SCAN b", "SCAN g") for p in plan), plan
    assert any("ix_games__set_key" in p for p in plan), plan


def test_api_answers_are_compressed(client):
    r = client.get("/api/v1/glossary", headers={"Accept-Encoding": "gzip"})
    assert r.status_code == 200 and r.headers.get("content-encoding") == "gzip" and r.json()["data"]
    plain = client.get("/api/v1/glossary", headers={"Accept-Encoding": "identity"})
    assert "content-encoding" not in plain.headers and plain.json() == r.json()


SH = shutil.which("sh") if os.name != "nt" else None


@pytest.mark.skipif(not SH, reason="runs the server's shell script (Linux)")
@pytest.mark.parametrize("good", (True, False))
def test_swap_checks_the_checksum(client, tmp_path, good):
    inc = tmp_path / "incoming"; inc.mkdir()
    snap = inc / "shotokan_web-20260101-000000.db"; shutil.copyfile(os.path.realpath(_db()), snap)
    digest = hashlib.sha256(snap.read_bytes()).hexdigest() if good else "0" * 64
    r = subprocess.run([SH, os.path.join(ROOT, "deploy", "swap_snapshot.sh"), str(snap), digest], capture_output=True, text=True,
                       env={**os.environ, "SHOTOKAN_DATA": str(tmp_path)})
    assert (r.returncode == 0) is good, r.stdout + r.stderr
    assert (tmp_path / "current.db").exists() is good
