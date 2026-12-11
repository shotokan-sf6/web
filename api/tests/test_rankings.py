import json, os


def test_rankings(client):
    from app import settings
    from app.routers import rankings as R
    p = R.path()
    if os.path.exists(p):
        os.remove(p)
    assert client.get("/api/v1/rankings").status_code == 404          # no file yet: the page says the pull hasn't run

    known = client.get("/api/v1/players").json()["data"]
    cfn = next((x["cfn_id"] for x in known if x.get("cfn_id")), None)
    rows = [{"rank": 1, "cfn_id": cfn or "1", "name": "A", "character": "Ken", "character_id": "ken", "mr": 2300},
            {"rank": 2, "cfn_id": "999999999999", "name": "B", "character": "Luke", "character_id": "luke", "mr": 2290}]
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"pulled_at": "2026-12-09T17:00:00", "overall": rows,
                   "per_character": {"luke": [rows[1]], "ken": [rows[0]]}}, f)
    r = client.get("/api/v1/rankings")
    assert r.status_code == 200
    d = r.json()["data"]
    assert d["pulled_at"] == "2026-12-09T17:00:00"
    assert [c["id"] for c in d["characters"]] == ["ken", "luke"]           # sorted by character name
    assert d["overall"][1]["player_id"] is None                            # not on the site
    assert d["characters"][0]["rows"][0]["place"] == 1
    if cfn:
        assert d["overall"][0]["player_id"] is not None and d["on_site"] == 1
    os.remove(p)


def test_rankings_mcp(client):
    from app.routers import rankings as R
    from test_mcp import call
    p = R.path()
    if os.path.exists(p):
        os.remove(p)
    assert call(client, "buckler_rankings")["status"] == 404
    rows = [{"rank": 1, "cfn_id": "111", "name": "Alpha", "character": "M. Bison", "character_id": "mbison", "mr": 2300},
            {"rank": 2, "cfn_id": "222", "name": "Beta", "character": "Cammy", "character_id": "cammy", "mr": 2290, "na_rank": 1}]
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"pulled_at": "2026-12-10T07:07:00", "overall": rows, "per_character": {"mbison": [rows[0]], "cammy": [rows[1]]},
                   "na_overall": [rows[1]], "na_per_character": {"cammy": [rows[1]]}}, f)
    d = call(client, "buckler_rankings", limit=1)
    assert d["total"] == 2 and len(d["rows"]) == 1 and d["region"] == "Worldwide"
    assert call(client, "buckler_rankings", character="m bison")["rows"][0]["name"] == "Alpha"
    assert call(client, "buckler_rankings", character="Ryu")["error"]
    who = call(client, "buckler_rankings", player="222")
    assert who["overall"][0]["name"] == "Beta" and who["characters"][0]["character"] == "Cammy"
    assert call(client, "buckler_rankings", region="na")["rows"][0]["na_rank"] == 1
    os.remove(p)
