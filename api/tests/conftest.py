import os, subprocess, sys, pytest

MCP_TOKEN, MCP_REVOKED = "shk_test_token", "shk_revoked_token"
# a made-up character in the tools' frame_data layout (test_frame_data.py): wiki / FAT fields with values that must not reach
# the snapshot (block_adv -77, frames 77, ...), and SHOTOKAN's own fields
FRAME_FULL = {
    "character": "Tester", "source": "a wiki page", "note": "block_adv: wiki Block Adv",
    "block_adv": {"5MP": -77, "236LP": -77}, "frames": {"5MP": [77, 77, 77]}, "hit": {"5MP": [77, 77, False, "Sp"]},
    "stand": {"whiffs_crouch": ["5MP"]}, "invuln": {"SA1": True}, "invuln_moves": {"623LP": {"name": "x", "full": [1, 7]}},
    "aliases": {"Test Fireball": "236?P"},
    "reach": {"5MP": [1.5, 2.0, 30], "2MK": [1.6, 2.2, 40]}, "reach_vs_move": {"5MP": [1.6, 2.0, 9]},
    "cancel": {"5MP": [100, 90]}, "poke_class": {"2MK": "poke"},
    "sweep": {"2HK": {"slide": False, "knockdown": True}}}
FRAME_STARTUP = {"note": "measured", "startup": {"Tester": {"5MP": [6, 40], "Test Fireball (L)": [12, 9]}}}
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


@pytest.fixture(scope="session")
def client(tmp_path_factory):
    d = tmp_path_factory.mktemp("snap")
    src = d / "demo_source.db"
    subprocess.run([sys.executable, os.path.join(ROOT, "publish", "demo", "make_demo.py"), str(src)], check=True)
    # frame data in the tools' local layout, wiki / FAT fields included (T-118: the snapshot must keep only SHOTOKAN's own)
    import json as _json
    fdd = d / "frame_data"; fdd.mkdir()
    (fdd / "tester.json").write_text(_json.dumps(FRAME_FULL)); (fdd / "startup_measured.json").write_text(_json.dumps(FRAME_STARTUP))
    (fdd / "tester_boxes.json").write_text(_json.dumps({"character": "Tester", "moves": {}}))
    (d / "publish.json").write_text(_json.dumps({"frame_data_dir": str(fdd)}))
    subprocess.run([sys.executable, os.path.join(ROOT, "publish", "publish.py"), "--source", str(src), "--out", str(d / "data"),
                    "--config", str(d / "publish.json")], check=True)
    os.environ["SHOTOKAN_DB"] = str(d / "data" / "current.db")
    # MCP on, with one active and one revoked token (test_mcp.py)
    import hashlib, json
    h = lambda t: hashlib.sha256(t.encode()).hexdigest()
    (d / "tokens.json").write_text(json.dumps({"tokens": [
        {"id": "t1", "label": "tester", "sha256": h(MCP_TOKEN), "created": "2026-12-03", "expires": None, "revoked": None},
        {"id": "t2", "label": "gone", "sha256": h(MCP_REVOKED), "created": "2026-12-01", "expires": None, "revoked": "2026-12-02"}]}))
    os.environ["SHOTOKAN_MCP_TOKENS"] = str(d / "tokens.json")
    # a tiny built frontend, so the static routes and their cache headers are tested too
    st = d / "static"; (st / "_app" / "immutable").mkdir(parents=True)
    (st / "index.html").write_text("<!doctype html><title>t</title>"); (st / "_app" / "version.json").write_text('{"version":"1"}')
    (st / "_app" / "immutable" / "a.js").write_text("export{}")
    os.environ["SHOTOKAN_STATIC"] = str(st)
    os.environ.setdefault("SHOTOKAN_WARM_INTERVAL", "0.2")   # the background warmer (app/cache.py) checks the snapshot often in tests
    sys.path.insert(0, os.path.join(ROOT, "api"))
    from fastapi.testclient import TestClient
    from app.main import app
    with TestClient(app) as c:   # runs the lifespan (the MCP session manager)
        yield c
