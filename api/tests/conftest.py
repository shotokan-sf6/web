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
# the tools' move property reference (frame_data/move_frames.json, T-114) for "Tester": two patches; on the newest 5MP's block
# advantage is carried from the older one (stored once in the snapshot), a field the gate withheld and one the move lists as
# withheld must not reach the snapshot (test_frame_data.py)
_F = lambda v, n, **kw: dict(value=v, n=n, agree=1.0, few=n < 3, **kw)
MOVE_FRAMES = {
    "version": 1, "built": "2026-12-17", "patches": ["20261013", "20261217"], "thresholds": {"min_n": 3, "min_agree": 0.8, "min_n_dist": 30, "carry_n": 3, "publish_agree": 0.85},
    "fields": {"startup": "const", "damage_ch": "const"}, "not_measured": ["active", "recovery (strikes)", "invincibility", "armor", "hit / hurt boxes"],
    "gate": {"startup": "publish", "block_adv": "publish", "pc_adv": "withheld", "damage_pc": "no cross-check"},
    "source": "SHOTOKAN: measured from replay captures (T-114).",
    "formula": "Other states come from the normal value by formula (test).",
    "damage_formula": "Counter hit and punish counter damage come from the normal damage by formula (test).",
    "characters": {"Tester": {
        "20261013": [
            {"id": 600, "name": "ATK_5MP", "label": "5MP", "input": "5MP", "kind": "normal", "strength": None, "od": False, "starts": 40,
             "fields": {"startup": _F(6, 40), "block_adv": _F(-1, 12, lo=-1, hi=1), "reach": _F(1.5, 40, hi=2.0)}, "withheld": []},
        ],
        "20261217": [
            {"id": 600, "name": "ATK_5MP", "label": "5MP", "input": "5MP", "kind": "normal", "strength": None, "od": False, "starts": 5,
             "changed_in": "20261217",
             "fields": {"startup": _F(6, 5), "block_adv": dict(_F(-1, 12), carried="20261013", changed="20261217", new={"value": 0, "n": 1}),
                        "pc_adv": _F(9, 5), "reach": _F(1.5, 40, hi=2.0),
                        # T-128: X(Y) totals and recovery, active from the meaty spread; internal fields an older export could
                        # still carry (measured counter hit, best meaty, hit effect) must not reach the snapshot
                        "total": _F(22, 9), "total_whiff": _F(25, 6), "len_whiff": _F(25, 14), "len_block": _F(22, 12),   # T-264: too few hits
                        "whiff_id": _F(601, 14, lo=10), "active": dict(_F(4, 20), agree=None, cover=3),
                        "recovery": _F(13, 9), "recovery_whiff": _F(16, 6), "ch_adv": _F(1, 9), "meaty_block_adv": _F(2, 9),
                        "effect_pc": _F("crumple", 4),
                        # T-130: per-state damage an older export could still carry must not reach the snapshot
                        "damage": _F(700, 9), "damage_ch": _F(840, 6), "damage_pc": _F(840, 5), "drive_damage_pc": _F(5000, 5)},
             "withheld": []},
            {"id": 650, "name": "ATK_8MK", "label": "j.MK", "input": "j.MK", "kind": "normal", "strength": None, "od": False, "starts": 30,
             "fields": {"block_adv": dict(_F(4, 25), agree=None, lo=2, hi=6, varies="height")}, "withheld": []},
            {"id": 903, "name": "SPA_ARROW", "label": "Test Arrow (L)", "input": "236LK", "kind": "special", "strength": "L", "od": False,
             "starts": 40, "fields": {"block_adv": dict(_F(-3, 30), agree=None, lo=-12, hi=-1, best=-1, varies="spacing")}, "withheld": []},
            {"id": 901, "name": "SPA_FIREBALL", "label": "Test Fireball (L)", "input": "236LP", "kind": "special", "strength": "L", "od": False,
             "starts": 9, "fields": {"startup": dict(_F(12, 9), source_kind="projectile spawn"), "total": _F(46, 9), "recovery": _F(34, 9),
                                      "hit_adv": _F(3, 2)}, "withheld": ["hit_adv"]},
            {"id": 902, "name": "SPA_FIREBALL", "label": "Test Fireball (L)", "input": "236LP", "kind": "special", "strength": "L", "od": False,
             "starts": 2, "variant_of": 901, "fields": {"total": _F(50, 2)}, "withheld": []},
        ]}}}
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
    (fdd / "move_frames.json").write_text(_json.dumps(MOVE_FRAMES))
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
