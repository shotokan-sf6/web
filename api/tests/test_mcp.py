"""The MCP server at /mcp: bearer tokens, tool list, a few tool calls on the demo snapshot."""
import json
from conftest import MCP_TOKEN, MCP_REVOKED

H = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}


def rpc(client, method, params=None, token=MCP_TOKEN, i=1):
    h = dict(H, **({"Authorization": f"Bearer {token}"} if token else {}))
    return client.post("/mcp", headers=h, json={"jsonrpc": "2.0", "id": i, "method": method, "params": params or {}})


def call(client, name, **args):
    r = rpc(client, "tools/call", {"name": name, "arguments": args})
    assert r.status_code == 200, r.text
    res = r.json()["result"]
    assert not res.get("isError"), res
    return res.get("structuredContent") or json.loads(res["content"][0]["text"])


def test_auth(client):
    assert rpc(client, "tools/list", token=None).status_code == 401
    assert rpc(client, "tools/list", token="shk_wrong").status_code == 401
    assert rpc(client, "tools/list", token=MCP_REVOKED).status_code == 401
    assert client.get("/api/v1/meta").status_code == 200   # the site's API is not affected


def test_initialize_and_tools(client):
    r = rpc(client, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}})
    assert r.status_code == 200 and r.json()["result"]["serverInfo"]["name"] == "SHOTOKAN"
    names = {t["name"] for t in rpc(client, "tools/list").json()["result"]["tools"]}
    assert {"search_players", "get_player", "get_set", "head_to_head", "archetypes", "observations", "list_players"} <= names


def test_tool_calls(client):
    s = call(client, "search_players", query="HotPoop")
    pid = s["data"][0]["player_id"]
    p = call(client, "get_player", player_id=pid)
    assert p["data"]["name"] == "HotPoop"
    lp = call(client, "list_players", archetype="Zoner")
    assert lp["total"] == 2
    sets = call(client, "get_player_sets", player_id=1)
    k = sets["data"][0]["set_key"]
    assert call(client, "get_set", set_key=k)["data"] == client.get(f"/api/v1/sets/{k}").json()["data"]   # same answer as the site
    assert call(client, "get_set", set_key="nope")["status"] == 404
    a = call(client, "archetypes", ranked_only=False)
    from app.queries.archetypes import PLAYER_ARCH   # one entry per player archetype (11 since v2 added Throw-heavy)
    assert [x["archetype"] for x in a["data"]["player_archetypes"]] == PLAYER_ARCH


def test_report_tools(client):
    s = call(client, "player_stats", player_id=1)
    assert s["sets"] > 0 and s["me"]["decision_presses"] is not None and "opponents_vs_me" in s
    last = call(client, "player_stats", player_id=1, last_n_sets=3)
    assert last["sets"] == 3
    c = call(client, "compare_players", player_a_id=1, player_b_id=2)
    assert c["rows"] and {"metric", "a", "b", "diff"} <= set(c["rows"][0])
    for base in ("own", "character", "notables"):
        b = call(client, "compare_to_baseline", player_id=1, recent_sets=5, baseline=base)
        assert b["rows"] and "flag" in b["rows"][0], (base, b)
    assert "error" in call(client, "compare_to_baseline", player_id=1, baseline="nope")
    w = call(client, "wins_vs_losses", player_id=1)
    assert w["won"]["sets"] + w["lost"]["sets"] > 0
    d = call(client, "damage_breakdown", player_id=1)
    assert d["dealt_total"] >= 0 and "taken_by_lens" in d
    for t in ("lethals", "anti_airs", "whiff_punishes", "block_punishes", "combo_routes", "decision_presses", "drive_economy", "defense_choices"):
        r = call(client, t, player_id=1)   # the demo has none of the newer tables: a note, not an error
        assert isinstance(r, dict)
    m = call(client, "move_usage", player_id=1, character="Cammy")
    for t in ("special_strengths", "round_openers"):   # 2026-12-09; the demo has no press summaries: a note or empty lists
        assert isinstance(call(client, t, player_id=1, character="Cammy"), dict)
    assert "moves" in m or "note" in m
    n = call(client, "notables_comparison", min_sets=1)
    assert "players" in n
    assert call(client, "player_stats", player_id=99999)["status"] == 404
    assert isinstance(call(client, "anti_airs", player_id=1, by_direction=True), dict)
    assert isinstance(call(client, "anti_airs", player_id=1, by_context=True), dict)
    for g in ("notables", "all"):   # group baselines need no player
        assert isinstance(call(client, "defense_choices", group=g), dict)
    assert "error" in call(client, "defense_choices", group="character")
    assert "error" in call(client, "defense_choices")


def test_prompts(client):
    names = {p["name"] for p in rpc(client, "prompts/list").json()["result"]["prompts"]}
    assert {"progress_report", "button_economy", "recent_form", "scouting_report"} <= names
    r = rpc(client, "prompts/get", {"name": "button_economy", "arguments": {"player_a": "Ryuko", "player_b": "Bluefox"}}).json()["result"]
    assert "Ryuko" in r["messages"][0]["content"]["text"]


def test_group_stats(client):
    g = call(client, "group_stats", group="character", character="Cammy")
    assert g["sets"] > 0 and g["rows"] and {"pooled", "per_set_sd", "per_set_median"} <= set(g["rows"][0])
    assert call(client, "group_stats", group="notables")["sets"] >= 0
    assert "error" in call(client, "group_stats", group="character")
    assert "error" in call(client, "group_stats", group="nope")


def test_second_batch(client):
    g = call(client, "glossary", topic="spectra")
    assert "Temperament" in g["text"]
    assert "error" in call(client, "glossary", topic="nope")
    res = rpc(client, "resources/list").json()["result"]["resources"]
    assert any(r["uri"] == "shotokan://glossary/archetypes" for r in res)
    r = rpc(client, "resources/read", {"uri": "shotokan://glossary/situations"}).json()["result"]
    assert "Walked in" in r["contents"][0]["text"]
    assert call(client, "search_observations", text="anything")["found"] >= 0
    sp = call(client, "similar_players", player_id=1)
    assert "similar" in sp or "note" in sp
    assert "buckets" in call(client, "spectra_trend", player_id=1)
    assert "buckets" in call(client, "spectra_trend", player_id=1, bucket="sets", sets_per_bucket=5)
    p = call(client, "predict_set", player_a_id=1, player_b_id=2)
    assert "head_to_head" in p and p["a"]["name"] == "Ryuko"
    assert "results" in call(client, "habit_search", text="a")
    k = call(client, "get_player_sets", player_id=1)["data"][0]["set_key"]
    t = call(client, "round_timeline", set_key=k, game=1, round=1)
    assert "events" in t and t["set_key"] == k
    assert call(client, "round_timeline", set_key="nope")["status"] == 404
    m = call(client, "character_matchup", character_a="Cammy", character_b="Ryu")
    assert "sets" in m or "note" in m
    assert "note" in call(client, "get_frame_data", character="Cammy") or "moves" in call(client, "get_frame_data", character="Cammy")
    assert isinstance(call(client, "get_combo_library", character="Cammy"), dict)
    n1 = call(client, "notables_comparison", min_sets=1); n2 = call(client, "notables_comparison", min_sets=1)
    assert n1 == n2   # second call from the cache


def test_capture_queue(client):
    """2026-12-15: the recording queue from the snapshot's capture_queue (publish.py copies an allowlist of columns)."""
    q = call(client, "capture_queue")
    assert "built_at" in q["snapshot"]
    d = q["data"]
    names = [l["list"] for l in d["lists"]]
    assert names == ["ids_ryuko_2026-12-10.txt", "ids_bluefox_2026-12-12.txt"]   # priority order; the coosco list never reached the snapshot
    ry = d["lists"][0]
    assert (ry["player"], ry["player_id"], ry["priority"], ry["total"], ry["wanted"], ry["recorded"]) == ("Ryuko", 1, 1, 5, 3, 2)
    assert ry["oldest_wanted"] == "2026-12-09 19:47"
    bf = d["lists"][1]
    assert (bf["wanted"], bf["failed"], bf["expired"], bf["dropped"]) == (1, 1, 1, 1)
    assert d["totals"]["wanted"] == 4 and "not live" in d["note"]
    assert "replays" not in d
    # one list's IDs: record order, set_key once reviewed, never the private columns
    one = call(client, "capture_queue", status="all", list_name="ryuko")["data"]
    assert one["list"] == "ids_ryuko_2026-12-10.txt" and one["total"] == 5
    assert one["replays"][0]["set_key"] and one["replays"][2]["set_key"] is None
    assert [r["pos"] for r in one["replays"]] == [1, 2, 3, 4, 5]
    assert not {"note", "last_error"} & set(one["replays"][0])
    assert [r["replay_id"] for r in call(client, "capture_queue", list_name="bluefox")["data"]["replays"]] == ["QBLUE0001"]
    assert call(client, "capture_queue", status="open", list_name="bluefox")["data"]["total"] == 2
    many = call(client, "capture_queue", list_name="ids_")["data"]
    assert "replays" not in many and "2 lists match" in many["note"]
    assert [l["list"] for l in call(client, "capture_queue", player="blue")["data"]["lists"]] == ["ids_bluefox_2026-12-12.txt"]
    assert [l["list"] for l in call(client, "capture_queue", status="expired")["data"]["lists"]] == ["ids_bluefox_2026-12-12.txt"]
    assert "error" in call(client, "capture_queue", status="nope")


def test_capture_queue_live_replay_not_wanted(client):
    """A queued replay that is already a game on the site shows as recorded, even when sf6.db's queue still says wanted
    (recorded on another PC, queue never synced): publish.py marks it at build time."""
    k = call(client, "get_player_sets", player_id=1)["data"][0]["set_key"]
    live = {g["replay_id"] for g in client.get(f"/api/v1/sets/{k}").json()["data"]["games"]}
    wanted = call(client, "capture_queue", list_name="ryuko")["data"]["replays"]
    assert all(r["set_key"] is None for r in wanted) and len(wanted) == 3
    rec = call(client, "capture_queue", status="recorded", list_name="ryuko")["data"]["replays"]
    assert len(rec) == 2 and all(r["set_key"] for r in rec)
    assert not {r["replay_id"] for r in wanted} & live


def test_capture_queue_snapshot_columns(client):
    """The snapshot keeps only capture_queue's allowlisted columns and no local-only list."""
    import sqlite3, os
    con = sqlite3.connect(f"file:{os.environ['SHOTOKAN_DB']}?mode=ro", uri=True)
    cols = {r[1] for r in con.execute("pragma table_info(capture_queue)")}
    lists = {r[0] for r in con.execute("select distinct list from capture_queue")}
    con.close()
    assert cols == {"replay_id", "list", "pos", "player", "uploaded_at", "battle_type", "priority", "status", "attempts", "added_at", "updated_at"}
    assert not any("coosco" in l for l in lists)
