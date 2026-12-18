"""reference (2026-12-03, for the MCP server): the tools' reference data shipped with the snapshot.

- frame_data (schema 1.11, T-118, 2026-12-17): SHOTOKAN's own frame data only, per character and move, from the tools'
  frame_data/ (cfg['frame_data_dir']): the measured startup (startup_measured.json: the 10th percentile of the first-hit
  frame of the combos a move opened, 3+ combos), reach and reach_vs_move (contact distances measured from the captures,
  capture units: [90th percentile, max, contacts]), cancel (how often the button was followed in a combo route, and by a
  Drive Rush cancel, special or super) and poke_class (hand marks). The tools' files also hold the SuperCombo wiki's
  values (block advantage, startup / active / recovery, hit advantage, stand notes) and FAT's invincibility notes; those
  stay internal (no content licence on the wiki; we respect people's work) and are never read here. Only the keys in
  OWN are read, so a new field stays out until it is added.
- frame_data_alias maps the analyzer's special-move labels to inputs ("?" takes L/M/H from the label, OD doubles the
  button): SHOTOKAN's own name mapping.
- combo_library: the route library the lethal check uses (the tools' combos/<char>.json, cfg['combo_library_dir']): route,
  starter, position, Drive / super / stocks it needs, how often it was seen and killed, best and median damage by starter
  type, the farthest distance it was landed from, and the oki it leaves.
Each part is skipped when its folder isn't configured or doesn't exist."""
import glob, json, os, re

OWN = ("reach", "reach_vs_move", "cancel", "poke_class", "aliases")   # the character-file keys read (T-118)
STARTUP_FILE = "startup_measured.json"
NOT_CHARACTER = re.compile(r"(_boxes\.json|^projectile_speeds\.json|^startup_measured\.json)$")
SOURCE = ("SHOTOKAN captures: startup measured from the first hit of combos (3+), reach from contact distances, cancel from "
          "combo routes; poke_class set by hand")


def _norm(name):
    return re.sub(r"[^a-z0-9]", "", (name or "").lower())


def _triple(v):
    v = list(v) if isinstance(v, (list, tuple)) else []
    return (v + [None, None, None])[:3]


def frame_rows(d):
    """[(character, move, startup, startup_n, reach p90 / max / n, reach_vs_move p90 / max / n, cancel followed / cancelled,
    poke_class, source)] and [(character, label, input)] from a frame_data folder: our own fields only."""
    try:
        startups = json.load(open(os.path.join(d, STARTUP_FILE), encoding="utf-8")).get("startup") or {}
    except (OSError, ValueError):
        startups = {}
    startups = {_norm(k): v for k, v in startups.items()}
    rows, aliases = [], []
    for p in sorted(glob.glob(os.path.join(d, "*.json"))):
        if NOT_CHARACTER.search(os.path.basename(p)):
            continue
        try:
            j = json.load(open(p, encoding="utf-8"))
        except ValueError:
            continue
        ch = j.get("character") or os.path.splitext(os.path.basename(p))[0]
        own = {k: (j.get(k) or {}) for k in OWN}
        su = startups.get(_norm(ch)) or startups.get(_norm(os.path.splitext(os.path.basename(p))[0])) or {}
        for mv in sorted(set(su) | set(own["reach"]) | set(own["reach_vs_move"]) | set(own["cancel"]) | set(own["poke_class"])):
            s = _triple(su.get(mv))
            c = _triple(own["cancel"].get(mv))
            rows.append((ch, mv, s[0], s[1], *_triple(own["reach"].get(mv)), *_triple(own["reach_vs_move"].get(mv)),
                         c[0], c[1], own["poke_class"].get(mv), SOURCE))
        for label, inp in own["aliases"].items():
            aliases.append((ch, label, inp))
    return rows, aliases


def build(con, cfg):
    n = 0
    d = cfg.get("frame_data_dir")
    if d and os.path.isdir(d):
        rows, aliases = frame_rows(d)
        con.executemany("insert into frame_data values (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)
        con.executemany("insert into frame_data_alias values (?,?,?)", aliases)
        n += len(rows)
    d = cfg.get("combo_library_dir")
    if d and os.path.isdir(d):
        for p in sorted(glob.glob(os.path.join(d, "*.json"))):
            try:
                j = json.load(open(p, encoding="utf-8"))
            except ValueError:
                continue
            ch = j.get("character") or os.path.splitext(os.path.basename(p))[0]
            for r in (j.get("seen") or []) + (j.get("hand") or []):
                con.execute("insert into combo_library values (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                            (ch, r.get("route"), r.get("starter"), r.get("position"), r.get("drive"), r.get("super"), r.get("stocks"),
                             r.get("seen"), r.get("killed"), r.get("best"), json.dumps(r.get("damage") or {}), r.get("max_dist"), json.dumps(r.get("oki") or {})))
                n += 1
    return n
