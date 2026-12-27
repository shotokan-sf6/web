"""Frame data in the snapshot and the MCP: SHOTOKAN's own values only (T-118, 2026-12-17).

conftest publishes the demo snapshot with a frame_data folder holding a made-up character ("Tester") in the tools' local
layout: wiki / FAT fields (block_adv, frames, hit, stand, invuln, invuln_moves; every value 77 or -77) beside our own
(reach, reach_vs_move, cancel, poke_class, aliases) and startup_measured.json. Nothing of the first kind may reach the
snapshot or an MCP answer; missing values read "not measured yet".

Schema 1.12 (T-114): the move property reference (the tools' move_frames.json, conftest MOVE_FRAMES): the newest patch per
character only, a carried value stored once and marked, withheld fields dropped; MCP get_frame_data's `measured` and the
moves page route /characters/{slug}/moves.

Schema 1.13 (T-128): one normal value per move (no 'later active frames' range), counter hit / punish counter / Drive Rush
by formula (the measured values, the best meaty and the hit effects never reach the snapshot, even from an older export),
`varies` ('height' / 'spacing'), X(Y) notation for total and recovery, active and recovery in the older table's answer.

T-130: only the normal damage; counter hit / punish counter damage by `damage_formula` (1.2 times), the per-state damage
fields never reach the snapshot or an API answer."""
import os, sqlite3

from conftest import FRAME_FULL, MOVE_FRAMES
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
    assert m["block_adv"]["value"] == -1 and m["block_adv"]["carried_from"] == "20261013"   # from the move property reference (1.12)
    assert m["active"]["value"] == 4 and m["recovery"]["value"] == 13             # measured since 1.13 (T-128)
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
    assert all(x["block_adv"] == NM for x in d["moves"] if x["move"] != "5MP")
    assert FRAME_FULL["block_adv"]["5MP"] == -77 and "-77" not in str(d)


# ---- schema 1.12: the move property reference (T-114)

def test_snapshot_moves_newest_patch_carried_once_withheld_dropped(client):
    con = _snapshot()
    assert con.execute("select distinct patch from move_list").fetchall() == [("20261217",)]
    ml = con.execute("select move_id, input, label, strength, variant_of, changed_in from move_list where character='Tester' order by ord").fetchall()
    assert ml == [(600, "5MP", "5MP", None, None, "20261217"), (650, "j.MK", "j.MK", None, None, None),
                  (903, "236LK", "Test Arrow (L)", "L", None, None), (901, "236LP", "Test Fireball (L)", "L", None, None),
                  (902, "236LP", "Test Fireball (L)", "L", 901, None)]
    rows = con.execute("select move_id, field, value, carried_from, changed_in, new_value, new_n from move_frames where character='Tester'").fetchall()
    bf = [r for r in rows if r[1] == "block_adv" and r[0] == 600]
    assert bf == [(600, "block_adv", -1, "20261013", "20261217", 0, 1)]            # once, marked carried and changed
    fields = {(r[0], r[1]) for r in rows}
    assert (600, "pc_adv") not in fields and (901, "hit_adv") not in fields         # gate-withheld / move-withheld
    assert not fields & {(600, "ch_adv"), (600, "meaty_block_adv"), (600, "effect_pc")}   # T-128: internal, never published
    assert (901, "recovery") in fields
    assert len(rows) == sum(len(m["fields"]) for m in MOVE_FRAMES["characters"]["Tester"]["20261217"]) - 9   # T-130: 3 more; T-264: whiff_id


def test_mcp_frame_data_measured(client):
    d = call(client, "get_frame_data", character="Tester", move="Test Fireball")
    ms = d["measured"]
    assert [m["move_id"] for m in ms] == [901, 902] and ms[1]["variant_of"] == 901
    f = ms[0]["fields"]
    assert f["startup"] == {"value": 12, "n": 9, "agree": 1.0} and f["recovery"]["value"] == 34 and "hit_adv" not in f
    m5 = call(client, "get_frame_data", character="Tester", move="5MP")["measured"][0]["fields"]
    assert m5["block_adv"] == {"value": -1, "n": 12, "agree": 1.0, "carried_from": "20261013",
                               "changed_in": "20261217", "new": {"value": 0, "n": 1}}         # one normal value, no range
    assert m5["reach"] == {"value": 0.75, "n": 40, "max": 1.0}                     # capture units / 2 = squares
    assert "pc_adv" not in m5


def test_t128_normal_value_formula_varies_and_xy(client):
    d = call(client, "get_frame_data", character="Tester", move="5MP")
    f = d["measured"][0]["fields"]
    assert f["total"]["notation"] == "22(25)" and f["recovery"]["notation"] == "13(16)" and f["active"]["value"] == 4
    assert not {"ch_adv", "pc_adv", "meaty_block_adv", "effect_pc"} & set(f)
    assert "+2" in d["formula"] and "+4" in d["formula"]
    assert d["moves"][0]["active"]["value"] == 4 and d["moves"][0]["recovery"]["value"] == 13   # the older table's answer
    j = call(client, "get_frame_data", character="Tester", move="j.MK")["measured"][0]["fields"]["block_adv"]
    assert j["varies"] == "height" and j["range"] == [2, 6] and j["value"] == 4
    a = call(client, "get_frame_data", character="Tester", move="236LK")["measured"][0]["fields"]["block_adv"]
    assert a["varies"] == "spacing" and a["typical"] == -3 and a["best"] == -1


def test_t264_length_by_result(client):
    """A normal's total frames on whiff and block; a result without enough presses is absent, the whiff's action id stays internal."""
    m = next(m for m in client.get("/api/v1/characters/tester/moves").json()["data"]["moves"] if m["input"] == "5MP")
    f = m["fields"]
    assert (f["len_whiff"]["value"], f["len_whiff"]["n"], f["len_block"]["value"]) == (25, 14, 22)
    assert "len_hit" not in f and "whiff_id" not in f
    assert "len_whiff / len_hit / len_block" in call(client, "get_frame_data", character="Tester", move="5MP")["measured_note"]


def test_moves_page_route(client):
    r = client.get("/api/v1/characters/tester/moves")
    assert r.status_code == 200
    d = r.json()["data"]
    assert d["character"] == "Tester" and d["patch"] == "20261217" and d["patches"] == ["20261013", "20261217"]
    assert [m["input"] for m in d["moves"]] == ["5MP", "j.MK", "236LK", "236LP", "236LP"]
    assert "active" in d["not_measured"] and d["note"].startswith("Measured from SHOTOKAN")
    assert d["formula"] == "Other states come from the normal value by formula (test)."
    assert client.get("/api/v1/characters/nobody/moves").status_code == 404


# ---- T-130: damage by formula, the per-state damage never published

PER_STATE_DAMAGE = {"damage_ch", "damage_pc", "drive_damage_pc"}


def test_t130_snapshot_drops_per_state_damage(client):
    con = _snapshot()
    fields = {r[0] for r in con.execute("select field from move_frames where character='Tester' and move_id=600")}
    assert "damage" in fields and not fields & PER_STATE_DAMAGE
    import json
    meta = {k: json.loads(v) for k, v in con.execute("select k, v from move_frames_meta")}
    assert meta["damage_formula"].startswith("Counter hit and punish counter damage")
    assert "damage_ch" not in meta["fields"] and "damage_pc" not in meta["gate"]      # not even the names


def test_t130_api_damage_normal_only_and_the_note(client):
    d = call(client, "get_frame_data", character="Tester", move="5MP")
    f = d["measured"][0]["fields"]
    assert f["damage"]["value"] == 700 and not PER_STATE_DAMAGE & set(f)
    assert "1.2" in d["damage_formula"] and "+2" in d["formula"]                       # next to the advantage formula
    page = client.get("/api/v1/characters/tester/moves").json()["data"]
    assert page["damage_formula"] == "Counter hit and punish counter damage come from the normal damage by formula (test)."
    assert not PER_STATE_DAMAGE & set(page["moves"][0]["fields"])


def test_t130_api_drops_per_state_values_from_an_older_snapshot(monkeypatch):
    # a snapshot built before the drop (move_frames rows for damage_ch / ch_adv): the API leaves them out
    from app.queries import stats as ST
    base = dict(n=5, agree=1.0, lo=None, hi=None, few=0, carried_from=None, changed_in=None, was=None, new_value=None,
                new_n=None, varies=None)
    mf = [dict(base, move_id=600, field=k, value=v) for k, v in (("damage", 700), ("damage_ch", 840), ("damage_pc", 840),
                                                               ("drive_damage_pc", 5000), ("ch_adv", 3))]

    def fake(sql, **kw):
        if "sqlite_master" in sql: return [{"name": "move_list"}]
        if "distinct character" in sql: return [{"character": "Oldsnap"}]
        if "from move_list" in sql:
            return [dict(move_id=600, input="5MP", label="5MP", kind="normal", patch="20261013", starts=9, strength=None,
                         variant_of=None, changed_in=None, modern_share=None)]
        if "from move_frames" in sql: return mf
        return []
    monkeypatch.setattr(ST, "rows", fake)
    ch, mv = ST.measured_moves("Oldsnap")
    assert ch == "Oldsnap" and set(mv[0]["fields"]) == {"damage"}


# ---- T-132: the frame data tab's order comes from the tools' export

def test_t132_move_list_keeps_the_export_order_within_each_kind(tmp_path):
    # the tools write move_frames.json in the tab's order (specials by motion and button in numpad order, follow-ups under
    # their starter; supers SA1, SA2, SA3, CA); the snapshot keeps it within each kind, the kinds in their own order
    import json, sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "publish"))
    from derive import reference
    f = lambda: {"startup": {"value": 9, "n": 5, "agree": 1.0, "few": False}}
    mvs = [dict(id=i, input=inp, label=lab, kind=k, fields=f()) for i, (inp, lab, k) in enumerate([
        ("236P", "Test Combination", "special"), ("236P > 2K", "Test > Test Edge", "special"), ("236LK", "Test Arrow (L)", "special"),
        ("214MP", "Test Knuckle (M)", "special"), ("236236K", "SA1 Test", "super"), ("236236P", "SA3 Test", "super"),
        ("236236P", "Critical Art (Test)", "super"), ("5LP", "Stand LP", "normal"), ("5HP", "Stand HP", "normal"),
        ("4MP~4HK", "Test Lift Combination", "normal"), (None, "Mystery", "special")])]
    (tmp_path / "move_frames.json").write_text(json.dumps({"characters": {"Tester": {"20261217": mvs}}}), encoding="utf-8")
    ml, _mf, _meta = reference.move_rows(str(tmp_path))
    got = [(r[3], r[4]) for r in sorted(ml, key=lambda r: r[-1])]
    assert got == [("5LP", "Stand LP"), ("5HP", "Stand HP"), ("4MP~4HK", "Test Lift Combination"), ("236P", "Test Combination"),
                   ("236P > 2K", "Test > Test Edge"), ("236LK", "Test Arrow (L)"), ("214MP", "Test Knuckle (M)"),
                   (None, "Mystery"), ("236236K", "SA1 Test"), ("236236P", "SA3 Test"), ("236236P", "Critical Art (Test)")]
