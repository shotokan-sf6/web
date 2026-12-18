"""Frame data in the snapshot and the MCP: SHOTOKAN's own values only (T-118, 2026-12-17).

conftest publishes the demo snapshot with a frame_data folder holding a made-up character ("Tester") in the tools' local
layout: wiki / FAT fields (block_adv, frames, hit, stand, invuln, invuln_moves; every value 77 or -77) beside our own
(reach, reach_vs_move, cancel, poke_class, aliases) and startup_measured.json. Nothing of the first kind may reach the
snapshot or an MCP answer; missing values read "not measured yet"."""
import os, sqlite3

from conftest import FRAME_FULL
from test_mcp import call

NM = "not measured yet"


def _snapshot():
    return sqlite3.connect(os.environ["SHOTOKAN_DB"])


def test_snapshot_has_no_wiki_columns_or_values(client):
    con = _snapshot()
    cols = [r[1] for r in con.execute("pragma table_info(frame_data)")]
    assert not {"block_adv", "active", "recovery", "input"} & set(cols)
    rows = con.execute("select * from frame_data where character = 'Tester'").fetchall()
    assert rows, "the configured frame_data folder should give rows"
    flat = [v for r in rows for v in r]
    assert 77 not in flat and -77 not in flat                      # no wiki startup / block advantage / hit advantage
    assert not any(isinstance(v, str) and "wiki" in v.lower() for v in flat)
    assert sorted(r[0] for r in con.execute("select distinct character from frame_data")) == ["Tester"]   # boxes file skipped
    assert con.execute("select input from frame_data_alias where label = 'Test Fireball'").fetchone() == ("236?P",)


def test_mcp_frame_data_measured_fields(client):
    d = call(client, "get_frame_data", character="Tester", move="5MP")
    assert d["note"].startswith("Measured from SHOTOKAN")
    m = d["moves"][0]
    assert m["move"] == "5MP" and m["startup"] == 6 and m["startup_combos"] == 40
    assert m["reach_squares"] == {"p90": 0.75, "max": 1.0, "contacts": 30}          # capture units / 2
    assert m["reach_vs_move_squares"] == {"p90": 0.8, "max": 1.0, "contacts": 9}
    assert m["cancel"] == {"followed": 100, "cancelled": 90}
    assert m["block_adv"] == NM and m["active"] == NM and m["recovery"] == NM
    assert "77" not in str(d)


def test_mcp_frame_data_not_measured(client):
    m = call(client, "get_frame_data", character="Tester", move="2MK")["moves"][0]
    assert m["startup"] == NM and m["cancel"] == NM and m["poke_class"] == "poke"
    sp = call(client, "get_frame_data", character="Tester", move="Test Fireball (L)")["moves"]
    assert [x["move"] for x in sp] == ["Test Fireball (L)"] and sp[0]["startup"] == 12 and sp[0]["reach_squares"] == NM
    none = call(client, "get_frame_data", character="Tester", move="623LP")
    assert none["moves"] == [] and none["note"].startswith(NM)
    assert call(client, "get_frame_data", character="Nobody")["note"].startswith(NM)


def test_whole_table_carries_no_wiki_value(client):
    d = call(client, "get_frame_data", character="Tester")
    assert {x["move"] for x in d["moves"]} == {"5MP", "2MK", "Test Fireball (L)"}
    assert all(x["block_adv"] == NM for x in d["moves"])
    assert FRAME_FULL["block_adv"]["5MP"] == -77 and "-77" not in str(d)
