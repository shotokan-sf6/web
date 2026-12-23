"""T-179 (2026-12-22): the SuperCombo wiki's frame values stay out of the snapshot (T-118). publish.py leaves
punish_windows.wiki_adv, pokes.startup and the strings' startup / wiki_adv out of the copy, keeps punish_windows.adv_used
to the measured adv (adv_band NULL without it), strips the wiki's number from check_note, and validate() refuses a snapshot
that still has any of them. Synthetic rows on the demo source; no real data."""
import importlib.util, os, sqlite3, subprocess, sys
import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def _publish():
    spec = importlib.util.spec_from_file_location("publish_t179", os.path.join(ROOT, "publish", "publish.py"))
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


# the tools' columns (tools shotokan/store/schema.sql), the wiki's beside ours
PW_COLS = ("set_key, replay_id, round, round_timer, defender_id, attacker_id, move, adv, distance, range, result, action, wiki_adv, "
           "check_note, attacker_char, defender_char, adv_src, adv_used, adv_band, starter_verdict, verdict_note")
STR_COLS = "set_key, replay_id, round, round_timer, attacker_id, defender_id, string_no, idx, move, startup, wiki_adv, measured_adv, kind, gap, result"
POKE_COLS = "set_key, replay_id, round, round_timer, attacker_id, defender_id, move, startup, distance, result, reward, class"


def _add_tables(src):
    con = sqlite3.connect(src)
    k, rid = con.execute("select set_key, replay_id from games limit 1").fetchone()
    con.execute(f"create table punish_windows ({PW_COLS})")
    pw = [  # adv, wiki_adv, check_note, adv_src, adv_used, adv_band
        (-20, -18, "ok (wiki -18)", "recovery", -20, "11"),        # measured, the wiki agreed
        (-9, None, "unverified", "margin", -9, "710"),              # measured, no wiki value
        (None, -6, "wiki -6", None, -6, "46"),                      # not measured: adv_used / adv_band were the wiki's
        (-30, -2, "wiki disagrees (wiki -2)", "recovery", -30, "11"),
        (-12, -40, "later hit blocked (wiki -40)", "recovery", -12, "11"),
        (None, None, None, None, None, None)]
    con.executemany(f"insert into punish_windows ({PW_COLS}) values ({','.join('?' * 21)})",
                    [(k, rid, 1, 80 - i, 1, 2, "3HP", a, 2.0, "close", "held / walked", None, w, n, "Ryu", "Cammy", s, u, b, "optimal", "5MP reached")
                     for i, (a, w, n, s, u, b) in enumerate(pw)])
    for t in ("oki_strings", "pressure_strings"):
        con.execute(f"create table {t} ({STR_COLS})")
        con.execute(f"insert into {t} values (?,?,1,70,1,2,1,1,'2MK',7,-3,-2,'blockstring',1,'blocked')", (k, rid))
    con.execute(f"create table pokes ({POKE_COLS})")
    con.execute("insert into pokes values (?,?,1,60,1,2,'5MP',6,3.0,'whiff',0,'poke')", (k, rid))
    con.commit(); con.close()


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    d = tmp_path_factory.mktemp("t179")
    src = str(d / "src.db")
    subprocess.run([sys.executable, os.path.join(ROOT, "publish", "demo", "make_demo.py"), src], check=True)
    _add_tables(src)
    P = _publish()
    snap = str(d / "snap.db")
    P.build(src, snap, {})
    return P, snap


def test_scrub_note_keeps_the_word_drops_the_number():
    P = _publish()
    assert [P.scrub_note(n) for n in ("ok (wiki -5)", "wiki disagrees (wiki -2)", "later hit blocked (wiki -30)", "wiki -40",
                                      "wiki +2", "unverified", None)] == \
        ["ok", "wiki disagrees", "later hit blocked", "recovery not seen", "recovery not seen", "unverified", None]


def test_wiki_columns_left_out_and_validate_passes(built):
    P, snap = built
    assert P.validate(snap) == []
    con = sqlite3.connect(snap)
    cols = lambda t: {r[1] for r in con.execute(f"pragma table_info({t})")}
    assert "wiki_adv" not in cols("punish_windows")
    assert not {"startup", "wiki_adv"} & cols("oki_strings") and not {"startup", "wiki_adv"} & cols("pressure_strings")
    assert "startup" not in cols("pokes")
    assert {"measured_adv", "gap", "kind"} <= cols("oki_strings") and {"distance", "class"} <= cols("pokes")   # ours still ship
    assert "starter_guard" not in cols("hits")


def test_adv_used_is_the_measured_adv_only(built):
    _, snap = built
    con = sqlite3.connect(snap)
    rows = con.execute("select adv, adv_used, adv_band, check_note, starter_verdict from punish_windows order by round_timer desc").fetchall()
    assert rows == [(-20, -20, "11", "ok", "optimal"), (-9, -9, "710", "unverified", "optimal"),
                    (None, None, None, "recovery not seen", "optimal"),       # was adv_used -6 / band 46 from the wiki; the verdict ships
                    (-30, -30, "11", "wiki disagrees", "optimal"), (-12, -12, "11", "later hit blocked", "optimal"),
                    (None, None, None, None, "optimal")]


def test_validate_refuses_wiki_values(built, tmp_path):
    P, snap = built
    bad = str(tmp_path / "bad.db")
    src = sqlite3.connect(snap); dst = sqlite3.connect(bad); src.backup(dst); src.close()
    dst.execute("alter table pokes add column startup integer")
    dst.execute("alter table oki_strings add column wiki_adv integer")
    dst.execute("update punish_windows set adv_used = -6, adv_band = '46' where adv is null and check_note = 'recovery not seen'")
    dst.execute("update punish_windows set check_note = 'ok (wiki -18)' where check_note = 'ok'")
    dst.commit(); dst.close()
    errs = "\n".join(P.validate(bad))
    assert "pokes.startup" in errs and "oki_strings.wiki_adv" in errs
    assert "adv_used other than the measured adv" in errs and "adv_band without a measured adv" in errs
    assert "check_note 'ok (wiki -18)' carries a number" in errs


def test_block_punish_definitions_say_the_wiki_value_is_not_shipped(client):
    """The MCP block_punishes definitions: a window judged on the wiki's advantage counts in judged but has no band (T-179).
    Takes the session client so app is imported after the snapshot env is set (test_block_punish_windows.py)."""
    from app.queries import stats
    x = dict(starter_verdict="optimal", damage_gap=0, adv_band=None, adv_used=None, verdict_note=None, defender_char="Cammy",
             punish_starter="2MP", when="G1 R1 @80", set_key="S1", move="Ryu 3HP", punish_damage=1000, best_starter="2MP",
             best_route="2MP > 236HK", best_damage=1000, best_meterless_starter="2MP", best_meterless_damage=1000)
    out = stats._punish_starters([x])
    assert out["judged"] == 1 and all(b["judged"] == 0 for b in out["by_window"].values())
    assert "isn't shipped" in out["definitions"]
