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
