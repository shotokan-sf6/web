"""reference (2026-12-03, for the MCP server): the tools' reference data shipped with the snapshot.

- frame_data: per character and input, the wiki's block advantage and, for ground normals and throws, startup / active /
  recovery and the measured reach (from the tools' frame_data/<char>.json; cfg['frame_data_dir']). frame_data_alias maps
  the analyzer's special-move labels to inputs ("?" takes L/M/H from the label, OD doubles the button).
- combo_library: the route library the lethal check uses (the tools' combos/<char>.json, cfg['combo_library_dir']): route,
  starter, position, Drive / super / stocks it needs, how often it was seen and killed, best and median damage by starter
  type, the farthest distance it was landed from, and the oki it leaves.
Each part is skipped when its folder isn't configured or doesn't exist."""
import glob, json, os


def build(con, cfg):
    n = 0
    d = cfg.get("frame_data_dir")
    if d and os.path.isdir(d):
        for p in sorted(glob.glob(os.path.join(d, "*.json"))):
            try:
                j = json.load(open(p, encoding="utf-8"))
            except ValueError:
                continue
            ch = j.get("character") or os.path.splitext(os.path.basename(p))[0]
            src = j.get("source")
            ba, fr, rc = j.get("block_adv") or {}, j.get("frames") or {}, j.get("reach") or {}
            for inp in sorted(set(ba) | set(fr) | set(rc)):
                f = fr.get(inp) or [None, None, None]; r = rc.get(inp) or [None, None, None]
                con.execute("insert into frame_data values (?,?,?,?,?,?,?,?,?,?)",
                            (ch, inp, ba.get(inp), f[0], f[1] if len(f) > 1 else None, f[2] if len(f) > 2 else None,
                             r[0], r[1] if len(r) > 1 else None, r[2] if len(r) > 2 else None, src))
                n += 1
            for label, inp in (j.get("aliases") or {}).items():
                con.execute("insert into frame_data_alias values (?,?,?)", (ch, label, inp))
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
