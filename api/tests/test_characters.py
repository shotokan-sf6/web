"""Characters: combo sheets are copied from the source's character_combos table and served per character."""
import json, os, sqlite3, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SHEET = {"char": "Ryu", "slug": "ryu", "starters": [{"starter": "2MK", "n": 40}], "combos": 40,
         "efficient": {"midscreen": {"clean": [{"after": "Hadoken (L)", "starters": [{"starter": "2MK", "route": "2MK > Hadoken (L)", "n": 5,
                                                "damage": 1200, "net": 1400, "carry": 1.5, "kd_adv": 20, "oki": 100, "side_switch": 0, "kd": 100}],
                                                "drive": 0, "super": 0, "requires": "natural", "standing_only": False, "low_starter": True}],
                                     "ch": [], "pcdr": []}, "corner": {"clean": [], "ch": [], "pcdr": []}},
         "utility": {"side_switch": []},
         "lethal": {"midscreen": [{"sup": 3, "sup_label": "SA3", "dcat": "drc2", "dcat_label": "2 DRCs (4+ Drive)",
                                   "entries": [{"route": "2MK > DRC > 5HP > SA3", "starter": "2MK", "n": 2, "kills": 1},
                                               {"route": "5MP > DRC > 5HP > SA3", "starter": "5MP", "n": 2, "kills": 0}]}],
                    "corner": []}}


def test_no_sheets_in_demo(client):
    assert client.get("/api/v1/characters").json()["data"] == []
    assert client.get("/api/v1/characters/ryu").status_code == 404


def test_character_sheet(tmp_path, monkeypatch):
    src = tmp_path / "demo_source.db"
    subprocess.run([sys.executable, os.path.join(ROOT, "publish", "demo", "make_demo.py"), str(src)], check=True)
    con = sqlite3.connect(src)
    con.execute("create table character_combos (char TEXT PRIMARY KEY, slug TEXT, built_at TEXT, combos INTEGER, data TEXT)")
    con.execute("insert into character_combos values ('Ryu', 'ryu', '2026-12-02T00:00:00+00:00', 40, ?)", (json.dumps(SHEET),))
    con.commit(); con.close()
    subprocess.run([sys.executable, os.path.join(ROOT, "publish", "publish.py"), "--source", str(src), "--out", str(tmp_path / "data")],
                   check=True, capture_output=True)
    snap = sqlite3.connect(tmp_path / "data" / "current.db")
    assert snap.execute("select count(*) from character_combos").fetchone()[0] == 1
    sys.path.insert(0, os.path.join(ROOT, "api"))
    from app import settings
    from app.queries import combos
    monkeypatch.setattr(settings, "DB_PATH", str(tmp_path / "data" / "current.db"))
    lst = combos.all_()
    assert lst[0]["slug"] == "ryu" and lst[0]["efficient_routes"] == 1 and lst[0]["starters"] == 1 and lst[0]["lethal_routes"] == 2
    # T-131: the Characters picker's set count: distinct sets with Ryu on either side (a mirror set once)
    want = snap.execute("select count(distinct set_key) from games where p1_char='Ryu' or p2_char='Ryu'").fetchone()[0]
    assert want > 0 and lst[0]["sets"] == want
    d = combos.get("ryu")
    assert d["char"] == "Ryu" and d["efficient"]["midscreen"]["clean"][0]["starters"][0]["damage"] == 1200
    assert combos.get("ken") is None
