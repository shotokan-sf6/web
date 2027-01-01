"""Build a SHOTOKAN Web snapshot from a local sf6.db, validate it, and install or upload it.

  python publish.py --source sf6.db --out ./data            build + validate + swap into ./data/current.db
  python publish.py --source sf6.db --target user@host:/srv/shotokan/data   ... + upload over SSH and swap remotely
  python publish.py --source sf6.db --dry-run               build + validate only
  options: --config publish.json  (merge local names into CFN players, observations dir, reports dir, manual dir, anonymize)

Nothing here holds credentials: uploads use your SSH key/agent.
"""
import argparse, gzip, datetime, hashlib, json, os, re, shutil, sqlite3, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import SCHEMA_VERSION, BANDS, NON_MASTER, UNKNOWN, WEIGHTS, JP_OFFSET, DROPPED, RENAMED  # noqa: E402
import derive  # noqa: E402
from derive import compact  # noqa: E402

# Columns that hold the SuperCombo wiki's or the FAT app's frame values (T-118: those stay on the tools' PC; the counts and
# verdicts built from them ship). Left out of the copy and refused by validate(). T-173 (2026-12-22): hits.starter_guard, the
# starter's guard type from FAT. T-179 (2026-12-22): the wiki's block advantage (wiki_adv) and startup (startup, read from the
# wiki's frames by shared_core_turns.startup) in the block-punish windows, pokes and strings; the strings' measured_adv,
# gap / kind / wake_active / meaty (derived) still ship. punish_windows' adv_used and check_note are scrubbed instead
# (scrub_wiki), since they mix our values with the wiki's.
INTERNAL = {
    "hits": ["starter_guard"],
    "punish_windows": ["wiki_adv"],
    "pokes": ["startup"],
    "oki_strings": ["startup", "wiki_adv"],
    "pressure_strings": ["startup", "wiki_adv"],
}

# source tables copied as-is, minus private columns (and minus INTERNAL, added in copy_source)
SOURCE = {
    "players": None, "player_names": None, "sets": ["dashboard", "ingested_at"], "games": ["capture_file"],
    "hits": None,
    "events": None, "resources": None, "parries": None, "timings": None, "set_stats": None, "game_stats": None,
    "reads": None, "spectra": None, "style_labels": None, "habits": None, "usage": None, "review_docs": None, "settings": None,
    "player_baseline": None,   # the configured player vs their own last 7 days (tools: player_baseline.py); optional
    "player_flags": None,      # notable / pro players (tools: shared_core_db.py flag); optional
    "lethal_chances": None,    # combos where a library route would have killed (tools: lethal_check.py); optional
    "character_combos": None,  # per-character combo sheets: efficient, side-switch and lethal routes (tools: character_combos.py); optional
    "player_archetypes": None, "player_archetype_override": None,   # player archetypes, 10+ sets per character (tools: player_archetype.py); optional
    # 2026-12-03, for the MCP server (docs/mcp.md); all optional. combo_routes and press_outcomes are summarised by
    # derive/extras.py and the raw rows dropped (they are the two big ones); the rest ship as they are.
    "jump_ins": None, "whiff_windows": None, "punish_windows": None, "corner_time": None,
    "combo_routes": None, "press_outcomes": None, "fireball_rushes": None,
    # 2026-12-13: pokes, oki and pressure strings (tools docs/situations.md), for the set page's Neutral and Offense tabs and the MCP. Optional.
    "pokes": None, "oki_strings": None, "pressure_strings": None,
    # 2026-12-10: the tools' registries (shotokan/store/layers.py, shotokan/metrics.py): every table's layer, and one
    # definition per metric (label, group, how it is computed and scaled) for the site and MCP. Optional.
    "schema_tables": None, "metric_defs": None,
}
KEEP_SETTINGS = ("me",)

# source tables copied with an allowlist of columns instead of a drop list (2026-12-15), so a column added upstream later
# stays out until it is reviewed here. capture_queue (tools shotokan/intake/wanted.py): the replays still to record, for the
# MCP tool capture_queue. Left out: note (the IDs file comment: opponents' names, not needed) and last_error (the recorder's
# log line: local screen names, could carry anything). validate() refuses any other column.
SOURCE_ONLY = {
    "capture_queue": ["replay_id", "list", "pos", "player", "uploaded_at", "battle_type", "priority", "status", "attempts",
                      "added_at", "updated_at"],
    # hit confirm windows per button (tools shotokan/confirm.py, T-313, 2026-12-31): the window used and whether it was measured or
    # calculated. Left out: measured_window and formula_window (the two numbers behind it), basis (quotes them) and block_adv.
    # confirm_obs (what the windows are measured from) and confirm_chances (every chance of every player) aren't copied at all.
    "confirm_windows": ["patch", "char", "button", "move_id", "kind", "follow_up", "confirm_window", "observation_window", "leniency",
                        "press_window", "source", "n", "confirmable", "why"],
}
# tables that must never be in a snapshot, whatever SOURCE says; validate() refuses them
NEVER = ("confirm_obs", "confirm_chances")
# capture_queue lists that stay off the snapshot: IDs files for local-only coaching material (CLAUDE.md: E.X. Dojo, Coosco and
# DoctaAfrikan sessions stay local). Case-insensitive substrings of the list (file) name; the config's capture_queue_private adds more.
QUEUE_PRIVATE_LISTS = ("exdojo", "ex_dojo", "ex-dojo", "ex.dojo", "coosco", "docta")


def copy_source(src, dst, cfg):
    s = sqlite3.connect(f"file:{src}?mode=ro", uri=True)
    for t, drop in [*SOURCE.items(), *((t, None) for t in SOURCE_ONLY)]:
        info = s.execute(f"pragma table_info({t})").fetchall()
        cols = [r[1] for r in info]
        if not cols:
            continue
        types = {r[1]: r[2] for r in info}   # T-236: keep the types; SQLite can't use an untyped column's index against a typed one
        drop = [*(drop or []), *INTERNAL.get(t, [])]
        keep = [c for c in cols if c in SOURCE_ONLY[t]] if t in SOURCE_ONLY else [c for c in cols if c not in drop]
        if t == "players" and "region" not in keep:
            keep_sql = ", ".join(keep) + ", NULL AS region"; cols_out = keep + ["region"]
        else:
            keep_sql = ", ".join(keep); cols_out = keep
        dst.execute(f"create table {t} ({', '.join(f'{c} {types.get(c) or str()}'.strip() for c in cols_out)})")
        rows = s.execute(f"select {keep_sql} from {t}").fetchall()
        if t == "settings":
            rows = [r for r in rows if r[0] in KEEP_SETTINGS]
        dst.executemany(f"insert into {t} values ({','.join('?' * len(cols_out))})", rows)
        copy_indexes(s, dst, t, cols_out)
    s.close()
    scrub_wiki(dst)
    drop_private_queue(dst, cfg)
    mark_queue_recorded(dst)
    drop_excluded(dst)
    backfill_spectra(dst)
    merge_players(dst, cfg.get("merge") or {})
    rename_players(dst, cfg.get("rename") or {})
    if cfg.get("anonymize"):
        anonymize(dst)


def copy_indexes(src, dst, t, cols):
    """Index the copied table like the source (2026-12-10): its primary key and its own indexes, where every column was
    kept. Without them every per-set lookup in derive/ and the API scanned the whole table (publish took ~10 minutes)."""
    pk = [r[1] for r in sorted(src.execute(f"pragma table_info({t})"), key=lambda r: r[5]) if r[5]]
    made = []
    if pk and all(c in cols for c in pk):
        dst.execute(f"create index if not exists ix_{t}__pk on {t} ({', '.join(pk)})"); made.append(pk)
    for (name,) in src.execute("select name from sqlite_master where type='index' and tbl_name=? and sql is not null", (t,)):
        ic = [r[2] for r in src.execute(f"pragma index_info({name})")]
        if ic and all(c in cols for c in ic) and ic not in made:
            dst.execute(f"create index if not exists ix_{t}__{'_'.join(ic)} on {t} ({', '.join(ic)})"); made.append(ic)


_WIKI_NOTE = re.compile(r"^(?:(.*?) \(wiki [+-]?\d+\)|wiki [+-]?\d+)$")


def scrub_note(note):
    """A punish window's check_note without the wiki's block advantage (T-179): 'ok (wiki -5)' -> 'ok', 'wiki disagrees
    (wiki -2)' -> 'wiki disagrees', 'later hit blocked (wiki -30)' -> 'later hit blocked', 'wiki -40' (the recovery wasn't
    seen, only the wiki had a value) -> 'recovery not seen'; 'unverified' (no wiki value) and NULL stay. The words the API's
    counting rule reads ('wiki disagrees' leaves a window out) are kept."""
    m = _WIKI_NOTE.match(note) if note else None
    if not m:
        return note
    return m.group(1) if m.group(1) is not None else "recovery not seen"


def scrub_wiki(con):
    """punish_windows mixes our values with the wiki's (T-179): adv_used is the measured adv, else the wiki's block advantage
    (the tools' punish.py), and check_note quotes the wiki's value. In the snapshot adv_used is the measured adv only (NULL
    where the capture didn't give one; adv_band, its band, NULL with it) and check_note keeps its verdict word without the
    number. The starter verdict judged on the wiki's value (starter_verdict, best_*, damage_gap) ships, as the counts do."""
    cols = {r[1] for r in con.execute("pragma table_info(punish_windows)")}
    if not cols:
        return
    if {"adv_used", "adv"} <= cols:
        n = con.execute("update punish_windows set adv_used = NULL where adv is null and adv_used is not null").rowcount
        if "adv_band" in cols:
            con.execute("update punish_windows set adv_band = NULL where adv is null and adv_band is not null")
        if n:
            print(f"  punish windows: {n} wiki block advantage(s) left out of adv_used")
    if "check_note" in cols:
        fix = [(scrub_note(note), rid) for rid, note in con.execute("select rowid, check_note from punish_windows where check_note like '%wiki%'")]
        con.executemany("update punish_windows set check_note=? where rowid=?", fix)


def wiki_leaks(con):
    """validate()'s T-118 check: the INTERNAL columns, a punish window whose adv_used isn't the measured adv (or whose band
    has no measured adv) and a check_note that still carries a wiki number."""
    errs = []
    have = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
    for t, internal in INTERNAL.items():
        cols = {r[1] for r in con.execute(f"pragma table_info({t})")}
        for c in internal:
            if c in cols:
                errs.append(f"internal column {t}.{c} present (wiki / FAT frame values, T-118)")
    if "punish_windows" in have:
        cols = {r[1] for r in con.execute("pragma table_info(punish_windows)")}
        if {"adv_used", "adv"} <= cols:
            n = con.execute("select count(*) from punish_windows where adv_used is not null and adv_used is not adv").fetchone()[0]
            if n:
                errs.append(f"{n} punish_windows rows have adv_used other than the measured adv (a wiki value, T-179)")
        if {"adv_band", "adv"} <= cols:
            n = con.execute("select count(*) from punish_windows where adv is null and adv_band is not null").fetchone()[0]
            if n:
                errs.append(f"{n} punish_windows rows have adv_band without a measured adv (a wiki value, T-179)")
        if "check_note" in cols:
            # the analyzer's words carry no number once scrubbed ('ok', 'wiki disagrees', ...): a digit is a frame value
            bad = [n for (n,) in con.execute("select distinct check_note from punish_windows where check_note is not null") if re.search(r"\d", n)]
            if bad:
                errs.append(f"punish_windows.check_note {bad[0]!r} carries a number (the wiki's block advantage, T-179)")
    return errs


def drop_private_queue(con, cfg):
    """Leave capture_queue lists for local-only material out of the snapshot (QUEUE_PRIVATE_LISTS + config capture_queue_private)."""
    if not con.execute("select 1 from sqlite_master where type='table' and name='capture_queue'").fetchone():
        return
    pats = [p.lower() for p in (*QUEUE_PRIVATE_LISTS, *(cfg.get("capture_queue_private") or []))]
    lists = [l for (l,) in con.execute("select distinct list from capture_queue where list is not null") if any(p in l.lower() for p in pats)]
    for l in lists:
        con.execute("delete from capture_queue where list=?", (l,))
    if lists:
        print(f"  left out {len(lists)} private capture-queue list(s)")


def mark_queue_recorded(con):
    """A queued replay that is already a game in sf6.db is recorded, whatever the queue says (2026-12-15). The tools' publish
    runs `wanted sync` first, but captures recorded on another PC come in through `inbox import` and nothing syncs the queue
    on the way, so this is the safety net: a replay that is on the site never shows as wanted. Runs before drop_excluded, so
    every game in sf6.db counts (an excluded set was still recorded)."""
    if not con.execute("select 1 from sqlite_master where type='table' and name='capture_queue'").fetchone():
        return
    n = con.execute("update capture_queue set status='recorded' where status <> 'recorded' "
                    "and replay_id in (select replay_id from games)").rowcount
    if n:
        print(f"  capture queue: {n} replay(s) already in sf6.db marked recorded (the queue was not synced)")


def drop_excluded(con):
    """Sets the tools mark `excluded` (e.g. '1v1me' betting matches that open with a warm-up) stay in sf6.db but are left
    out of the site: the set and every row with its set_key are removed from the snapshot."""
    if "excluded" not in {r[1] for r in con.execute("pragma table_info(sets)")}:
        return
    keys = [r[0] for r in con.execute("select set_key from sets where excluded is not null")]
    if not keys:
        return
    q = ",".join("?" * len(keys))
    for (t,) in con.execute("select name from sqlite_master where type='table'").fetchall():
        if "set_key" in {r[1] for r in con.execute(f"pragma table_info({t})")}:
            con.execute(f"delete from {t} where set_key in ({q})", keys)
    print(f"  left out {len(keys)} excluded set(s)")


def backfill_spectra(con):
    """Some reviews (Full / Tournament dashboards) keep a player's spectra only inside review_docs 'archetypes'.
    Add them to the spectra table where it has nothing for that set and player. Runs before merge_players,
    so names match the players as they were named in that review."""
    import json as _json
    ids = {r[1]: r[0] for r in con.execute("select player_id, name from players")}
    ids.update({r[1]: r[0] for r in con.execute("select player_id, name from player_names") if r[1] not in ids})
    have = {(r[0], r[1]) for r in con.execute("select distinct set_key, player_id from spectra")}
    added = 0
    for key, rows in con.execute("select set_key, rows from review_docs where dataset='archetypes'").fetchall():
        try:
            items = _json.loads(rows) or []
        except ValueError:
            continue
        for it in items:
            pid = ids.get(it.get("player"))
            sp = it.get("spectra")
            if isinstance(sp, str):
                try: sp = _json.loads(sp)
                except ValueError: sp = None
            if pid is None or not sp or (key, pid) in have:
                continue
            for x in sp:   # 2026-12-17: write-ups from before the T-71 changes carry dropped axes and old names
                if x.get("axis") in RENAMED: x = dict(x, axis=RENAMED[x["axis"]])
                if x.get("axis") and x["axis"] not in DROPPED:
                    con.execute("insert into spectra (set_key, player_id, axis, score, label, evidence) values (?,?,?,?,?,?)",
                                (key, pid, x["axis"], x.get("score"), x.get("label"), x.get("evidence")))
            have.add((key, pid)); added += 1
    if added:
        print(f"  spectra filled from review write-ups for {added} player-sets")


def merge_players(con, merge):
    """merge {"local name": "canonical name"}: repoint every reference from the local player to the canonical one."""
    ids = {r[1]: r[0] for r in con.execute("select player_id, name from players")}
    refs = [("sets", "focus_player_id"), ("sets", "opp_player_id"), ("sets", "winner_player_id"), ("games", "p1_player_id"),
            ("games", "p2_player_id"), ("games", "winner_player_id"), ("hits", "attacker_id"), ("hits", "victim_id"),
            ("lethal_chances", "attacker_id"), ("lethal_chances", "victim_id"), ("jump_ins", "jumper_id"), ("jump_ins", "defender_id"),
            ("whiff_windows", "whiffer_id"), ("whiff_windows", "punisher_id"), ("punish_windows", "defender_id"), ("punish_windows", "attacker_id"),
            ("combo_routes", "attacker_id"), ("pokes", "attacker_id"), ("pokes", "defender_id"), ("oki_strings", "attacker_id"),
            ("oki_strings", "defender_id"), ("pressure_strings", "attacker_id"), ("pressure_strings", "defender_id")]
    refs += [(t, "player_id") for t in ("events", "resources", "parries", "timings", "set_stats", "game_stats", "reads", "spectra", "style_labels", "habits", "usage", "player_names", "player_baseline", "player_flags",
                                    "corner_time", "press_outcomes", "fireball_rushes", "player_archetypes", "player_archetype_override")]
    have = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
    refs = [(t, c) for t, c in refs if t in have]   # game_stats only exists in newer source databases
    for local, canon in merge.items():
        a, b = ids.get(local), ids.get(canon)
        if a is None or b is None or a == b:
            print(f"  merge skipped: {local} -> {canon}"); continue
        for t, c in refs:
            con.execute(f"update {t} set {c}=? where {c}=?", (b, a))
        con.execute("delete from player_names where player_id=? and name=?", (b, local))
        con.execute("insert into player_names (player_id, name) values (?, ?)", (b, local))
        con.execute("delete from players where player_id=?", (a,))
        print(f"  merged {local} into {canon}")


def rename_players(con, rename):
    """rename {"CFN ID": "display name"}: show a player under the name they're known by. The ingest keeps each player's
    latest in-game name in sf6.db, so a rename has to happen here to stick; the in-game name stays as an "also played as" name."""
    for cfn, new in rename.items():
        row = con.execute("select player_id, name from players where cfn_id=?", (str(cfn),)).fetchone()
        if not row:
            print(f"  rename skipped: no player with CFN {cfn}"); continue
        pid, old = row
        if old == new: continue
        if not con.execute("select 1 from player_names where player_id=? and name=?", (pid, old)).fetchone():
            con.execute("insert into player_names (player_id, name) values (?, ?)", (pid, old))
        con.execute("update players set name=? where player_id=?", (new, pid))
        print(f"  renamed {old} -> {new}")


def anonymize(con):
    me = (con.execute("select value from settings where key='me'").fetchone() or [None])[0]
    for i, (pid, name) in enumerate(con.execute("select player_id, name from players order by player_id").fetchall(), 1):
        if name != me:
            con.execute("update players set name=?, cfn_id=NULL where player_id=?", (f"Player {i:03d}", pid))
    con.execute("delete from player_names")
    con.execute("update review_docs set rows='[]'")   # written reviews name players in free text
    if con.execute("select 1 from sqlite_master where type='table' and name='capture_queue'").fetchone():
        # list (file) names and the list's player are names or CFN IDs: number the lists, drop the player
        lists = [l for (l,) in con.execute("select distinct list from capture_queue order by list")]
        for i, l in enumerate(lists, 1):
            con.execute("update capture_queue set list=? where list is ?", (f"List {i:02d}", l))
        con.execute("update capture_queue set player=NULL")


def build(source, out_file, cfg):
    if os.path.exists(out_file):
        os.remove(out_file)
    con = sqlite3.connect(out_file); con.row_factory = sqlite3.Row
    copy_source(source, con, cfg)
    con.executescript(open(os.path.join(HERE, "schema.sql")).read())
    counts = {}
    for mod in derive.ORDER:
        counts[mod.__name__.split(".")[-1]] = mod.build(con, cfg)
    meta = dict(schema_version=SCHEMA_VERSION, built_at=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                snapshot_id=os.path.splitext(os.path.basename(out_file))[0], source_name=os.path.basename(source),
                bands=json.dumps([dict(id=b[0], label=b[1], lo=b[2], hi=b[3]) for b in BANDS] + [dict(id=NON_MASTER[0], label=NON_MASTER[1]), dict(id=UNKNOWN[0], label=UNKNOWN[1])]),
                weights=json.dumps(WEIGHTS), jp_offset=str(JP_OFFSET), jp_adjustment="deferred", anonymized=str(bool(cfg.get("anonymize"))),
                counts=json.dumps(counts),
                phases=json.dumps(cfg.get("phases") or []))   # ranked phase start dates from the config, for the MR chart's "Last phase"
    con.executemany("insert into snapshot_meta values (?,?)", meta.items())
    compact.build(con)   # last: derive/ and the merges above read and change the plain tables
    con.commit(); con.execute("vacuum"); con.close()
    return counts


def validate(path):
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    errs = []
    if con.execute("pragma integrity_check").fetchone()[0] != "ok":
        errs.append("integrity_check failed")
    v = dict(con.execute("select key, value from snapshot_meta")).get("schema_version")
    if v != SCHEMA_VERSION:
        errs.append(f"schema_version {v} != {SCHEMA_VERSION}")
    for t in ("players", "sets", "player_set", "set_summary", "player_profile"):
        if not con.execute(f"select count(*) from {t}").fetchone()[0]:
            errs.append(f"{t} is empty")
    orphans = con.execute("select count(*) from player_set where player_id not in (select player_id from players)").fetchone()[0]
    if orphans:
        errs.append(f"{orphans} player_set rows point to missing players")
    cols = [r[1] for r in con.execute("pragma table_info(games)")]
    if "capture_file" in cols:
        errs.append("private column games.capture_file present")
    errs += wiki_leaks(con)   # T-118: hits.starter_guard (T-173), the wiki's block advantage and startup (T-179)
    for t, allowed in SOURCE_ONLY.items():
        extra = [r[1] for r in con.execute(f"pragma table_info({t})") if r[1] not in allowed]
        if extra:
            errs.append(f"private column(s) {t}.{', '.join(extra)} present")
    for t in NEVER:
        if con.execute("select 1 from sqlite_master where name=?", (t,)).fetchone():
            errs.append(f"private table {t} present")
    if con.execute("select 1 from sqlite_master where type='table' and name='capture_queue'").fetchone():
        pats = QUEUE_PRIVATE_LISTS
        bad = [l for (l,) in con.execute("select distinct list from capture_queue where list is not null") if any(p in l.lower() for p in pats)]
        if bad:
            errs.append(f"private capture-queue list present: {bad[0]}")
    # recompute one profile number directly
    r = con.execute("select player_id, sets, sets_won from player_profile order by sets desc limit 1").fetchone()
    if r:
        n, w = con.execute("select count(*), sum(winner_player_id=?) from sets where focus_player_id=? or opp_player_id=?", (r[0], r[0], r[0])).fetchone()
        if (n, w) != (r[1], r[2]):
            errs.append(f"profile check failed for player {r[0]}: {(r[1], r[2])} vs {(n, w)}")
    errs += validate_manual(con)
    con.close()
    return errs


def validate_manual(con):
    """The manual tables (schema 1.9; empty without manual_dir): every version's files present, every body matching its
    hash, the newest version carrying index.json, and no CFN-like number or drive path in any text (the tools leak-check
    the manual before it gets here; this is the publisher's own guard)."""
    errs = []
    if not con.execute("select 1 from sqlite_master where name='manual_versions'").fetchone():
        return errs
    blobs = {}
    for h, body in con.execute("select sha, body from manual_blobs"):
        text = gzip.decompress(body)
        if hashlib.sha256(text).hexdigest() != h:
            errs.append(f"manual blob {h[:12]} does not match its hash")
        blobs[h] = text.decode("utf-8")
    versions = con.execute("select date, files_json from manual_versions order by date").fetchall()
    for date, files in versions:
        missing = [p for p, h in json.loads(files).items() if h not in blobs]
        if missing:
            errs.append(f"manual version {date}: {len(missing)} file(s) missing, e.g. {missing[0]}")
    if versions and "index.json" not in json.loads(versions[-1][1]):
        errs.append(f"manual version {versions[-1][0]} has no index.json")
    leak = re.compile(r"(?<!\d)\d{9,10}(?!\d)|\b[A-Za-z]:[\\/]")
    texts = list(blobs.items()) + [(f"timeline {d}", f"{t or ''}\n{b or ''}") for d, t, b in con.execute("select date, title, body from manual_timeline")]
    for name, text in texts:
        m = leak.search(text)
        if m:
            errs.append(f"manual: private-looking text ({m.group(0)!r}) in {name[:24]}")
    return errs


def install_local(snap, data_dir, keep=5):
    """Same steps as deploy/swap_snapshot.sh: move into snapshots/, repoint current.db, keep the last N."""
    sd = os.path.join(data_dir, "snapshots"); os.makedirs(sd, exist_ok=True)
    dst = os.path.join(sd, os.path.basename(snap)); shutil.move(snap, dst)
    cur = os.path.join(data_dir, "current.db"); tmp = cur + ".new"
    try:
        if os.path.lexists(tmp): os.remove(tmp)
        os.symlink(os.path.relpath(dst, data_dir), tmp); os.replace(tmp, cur)
    except (OSError, NotImplementedError):          # Windows without symlink rights: copy instead
        shutil.copyfile(dst, tmp); os.replace(tmp, cur)
    olds = sorted(f for f in os.listdir(sd) if f.endswith(".db"))
    for f in olds[:-keep]:
        os.remove(os.path.join(sd, f))
    return cur


def compress(snap):
    """gzip the snapshot for upload (SQLite files shrink a lot); swap_snapshot.sh unpacks .db.gz on the server."""
    gz = snap + ".gz"
    with open(snap, "rb") as src, gzip.open(gz, "wb", compresslevel=6) as dst:
        shutil.copyfileobj(src, dst, 1 << 20)
    return gz


# 2026-12-15: BatchMode so a locked ssh-agent (or a key that needs a passphrase) fails at once instead of waiting for a prompt
# nobody answers (the hourly publish runs unattended); keepalives end a stalled transfer; each step also has a hard timeout.
SSH_OPTS = ["-o", "BatchMode=yes", "-o", "ConnectTimeout=30", "-o", "ServerAliveInterval=15", "-o", "ServerAliveCountMax=4"]
SCP_TIMEOUT, SWAP_TIMEOUT = 1800, 1200   # swap 600 -> 1200 (T-216, 2026-12-24): the server checks a 2.7 GB snapshot in about 9 min


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 22), b""):
            h.update(block)
    return h.hexdigest()


def upload(snap, target, compressed=False):
    """Send a validated snapshot and swap it in. The snapshot's checksum goes along (T-236): swap_snapshot.sh compares it with
    the unpacked file instead of repeating the integrity check validate() already ran here (about 11 minutes on the server)."""
    host, path = target.split(":", 1)
    digest = sha256_file(snap)
    send = compress(snap) if compressed else snap
    if compressed:
        print(f"compressed {os.path.getsize(snap) / 1e6:.0f} MB -> {os.path.getsize(send) / 1e6:.0f} MB")
    try:
        subprocess.run(["scp", "-q", *SSH_OPTS, send, f"{host}:{path.rstrip('/')}/incoming/"], check=True, timeout=SCP_TIMEOUT)
        subprocess.run(["ssh", *SSH_OPTS, host, f"sudo -u shotokan /srv/shotokan/deploy/swap_snapshot.sh {path.rstrip('/')}/incoming/{os.path.basename(send)} {digest}"],
                       check=True, timeout=SWAP_TIMEOUT)
    finally:
        if send != snap and os.path.exists(send):
            os.remove(send)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", help="sf6.db to build from (not needed with --upload)")
    ap.add_argument("--out", help="data folder to install into (creates snapshots/ and current.db)")
    ap.add_argument("--target", help="user@host:/srv/shotokan/data to upload to")
    ap.add_argument("--config", help="JSON: {merge: {local: canonical}, rename: {cfn_id: name}, observations_dir, reports_dir, frame_data_dir, combo_library_dir, manual_dir, capture_queue_private: [list-name substrings], anonymize, compress_upload; upload_target, admin_host: read by the tools' publish auto}")
    ap.add_argument("--anonymize", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--upload", metavar="SNAPSHOT", help="upload (and/or install) a snapshot already built by a dry run, instead of building again")
    ap.add_argument("--no-compress", action="store_true", help="upload the .db uncompressed even if the config sets compress_upload")
    a = ap.parse_args(argv)
    if not a.source and not a.upload:
        ap.error("--source is required unless --upload is given")
    cfg = json.load(open(a.config)) if a.config else {}
    if a.anonymize: cfg["anonymize"] = True
    for k in ("observations_dir", "reports_dir", "frame_data_dir", "combo_library_dir", "manual_dir"):   # relative to the config file (absolute paths pass through)
        if cfg.get(k) and a.config:
            cfg[k] = os.path.join(os.path.dirname(os.path.abspath(a.config)), cfg[k])
    if a.upload:                                     # reuse a dry run's snapshot: validate it again (seconds), skip the build
        snap = a.upload
        if not os.path.exists(snap):
            print("no such snapshot:", snap); return 1
    else:
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        work = os.path.join(HERE, "out"); os.makedirs(work, exist_ok=True)
        snap = os.path.join(work, f"shotokan_web-{stamp}.db")
        counts = build(a.source, snap, cfg)
        print("built", snap, counts)
    errs = validate(snap)
    if errs:
        print("VALIDATION FAILED:\n  " + "\n  ".join(errs)); return 1
    print("validated")
    if a.dry_run:
        return 0
    if a.target:
        try:
            upload(snap, a.target, compressed=bool(cfg.get("compress_upload")) and not a.no_compress)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
            print(f"UPLOAD FAILED: {e} (ssh-agent locked or the server unreachable? scp / ssh run with BatchMode)"); return 1
        print("uploaded and swapped on", a.target)
    if a.out:
        print("installed", install_local(snap, a.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
