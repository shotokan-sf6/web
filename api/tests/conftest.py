import os, subprocess, sys, pytest

MCP_TOKEN, MCP_REVOKED = "shk_test_token", "shk_revoked_token"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


@pytest.fixture(scope="session")
def client(tmp_path_factory):
    d = tmp_path_factory.mktemp("snap")
    src = d / "demo_source.db"
    subprocess.run([sys.executable, os.path.join(ROOT, "publish", "demo", "make_demo.py"), str(src)], check=True)
    subprocess.run([sys.executable, os.path.join(ROOT, "publish", "publish.py"), "--source", str(src), "--out", str(d / "data")], check=True)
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
    sys.path.insert(0, os.path.join(ROOT, "api"))
    from fastapi.testclient import TestClient
    from app.main import app
    with TestClient(app) as c:   # runs the lifespan (the MCP session manager)
        yield c
