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
- move_list / move_frames / move_frames_meta (schema 1.12, T-114, 2026-12-17): SHOTOKAN's move property reference, from the
  tools' frame_data/move_frames.json (built by `cli.py frames build` from the captures; ours, keyed by the game's action
  id). T-132 (2026-12-18): move_list.ord keeps the export's order within each kind (the tools set the frame data tab's order),
  the input in one notation (236[HK] held, 236P > 2K follow-up, 4MP~4HK target combo; NULL when unknown) and a normal's
  label is its common name (the tab shows it when the input is hovered). Per character only the newest patch: a value carried from an older patch is stored once with carried_from set, so
  no patch's values are duplicated. Fields the tools' publish gate withheld (the move's `withheld` list, a field the gate
  marks 'withheld') never reach the snapshot. Schema 1.13 (T-128, 2026-12-18): block_adv / hit_adv are the normal value (a
  clean hit on the move's first active frame); counter hit, punish counter and Drive Rush come by formula (move_frames_meta
  'formula'), so the measured state values, the hit effects and the best meaty values (INTERNAL) never reach the snapshot,
  even from an older export; `varies` marks a range (an air normal: 'height') or a typical + best case (a special:
  'spacing'). T-130 (2026-12-18): only the normal damage too: counter hit and punish counter damage come by formula
  (move_frames_meta 'damage_formula', 1.2 times), so damage_ch / damage_pc / drive_damage_pc are INTERNAL as well.
- combo_library: the route library the lethal check uses (the tools' combos/<char>.json, cfg['combo_library_dir']): route,
  starter, position, Drive / super / stocks it needs, how often it was seen and killed, best and median damage by starter
  type, the farthest distance it was landed from, and the oki it leaves.
Each part is skipped when its folder isn't configured or doesn't exist."""
import glob, json, os, re

OWN = ("reach", "reach_vs_move", "cancel", "poke_class", "aliases")   # the character-file keys read (T-118)
STARTUP_FILE = "startup_measured.json"
NOT_CHARACTER = re.compile(r"(_boxes\.json|^projectile_speeds\.json|^startup_measured\.json|^move_frames\.json|^action_ids\.json"
                           r"|^patch_moves_\d+\.json)$")
MOVE_FILE = "move_frames.json"
KIND_ORDER = ("normal", "throw", "drive", "unique", "special", "super", "other")
INTERNAL = {"whiff_id",   # T-264: the action id a normal whiffs on
            "ch_adv", "pc_adv", "block_adv_dr", "hit_adv_dr", "block_adv_burnout", "meaty_block_adv", "meaty_hit_adv",
            "effect_hit", "effect_ch", "effect_pc",   # T-128: the tools' internal fields, never published
            "damage_ch", "damage_pc", "drive_damage_pc"}   # T-130: per-state damage, by formula instead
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


def move_rows(d):
    """([move_list rows], [move_frames rows], {meta}) from frame_data/move_frames.json: each character's newest patch, withheld
    fields dropped, each value once (carried values marked, not copied from the older patch's rows)."""
    try:
        ex = json.load(open(os.path.join(d, MOVE_FILE), encoding="utf-8"))
    except (OSError, ValueError):
        return [], [], {}
    gate = ex.get("gate") or {}
    ml, mf = [], []
    for ch, by in sorted((ex.get("characters") or {}).items()):
        if not by:
            continue
        patch = sorted(by)[-1]
        # T-132 (2026-12-18): the export's own order within each kind (the tools' moveframes.order_key: specials by motion
        # and button in numpad order, L / M / H / OD, follow-ups under their starter; supers SA1, SA2, SA3, CA; normals
        # standing, crouching, jumping, command, target combos), kinds in KIND_ORDER
        mvs = [m for _, m in sorted(enumerate(by[patch]), key=lambda im: (
            KIND_ORDER.index(im[1].get("kind")) if im[1].get("kind") in KIND_ORDER else 9, im[0]))]
        for i, m in enumerate(mvs):
            fields = {k: v for k, v in (m.get("fields") or {}).items()
                      if k not in set(m.get("withheld") or ()) and gate.get(k) != "withheld" and k not in INTERNAL}
            if not fields:
                continue
            st = "OD" if m.get("od") else m.get("strength")
            ml.append((ch, m.get("id"), patch, m.get("input"), m.get("label"), m.get("kind"), st, m.get("starts"),
                       m.get("modern_share"), m.get("variant_of"), m.get("changed_in"), i))
            for k, v in fields.items():
                val = v.get("value")
                new = v.get("new") or {}
                mf.append((ch, m.get("id"), k, val if not isinstance(val, (list, dict)) else json.dumps(val), v.get("n"), v.get("agree"),
                           v.get("lo"), v.get("hi"), int(bool(v.get("few"))), v.get("carried"), v.get("changed"), v.get("was"),
                           new.get("value"), new.get("n"), v.get("varies")))
    meta = {k: ex.get(k) for k in ("built", "patches", "thresholds", "fields", "not_measured", "gate", "source", "formula",
                                   "damage_formula")}
    # T-130: an older export's field and gate lists still name the internal fields
    meta["fields"] = {k: v for k, v in (meta.get("fields") or {}).items() if k not in INTERNAL} if isinstance(meta.get("fields"), dict) else meta.get("fields")
    meta["gate"] = {k: v for k, v in gate.items() if k not in INTERNAL}
    return ml, mf, meta


def build(con, cfg):
    n = 0
    d = cfg.get("frame_data_dir")
    if d and os.path.isdir(d):
        rows, aliases = frame_rows(d)
        con.executemany("insert into frame_data values (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)
        con.executemany("insert into frame_data_alias values (?,?,?)", aliases)
        n += len(rows)
        ml, mf, meta = move_rows(d)
        con.executemany("insert into move_list values (?,?,?,?,?,?,?,?,?,?,?,?)", ml)
        con.executemany("insert into move_frames values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", mf)
        con.executemany("insert into move_frames_meta values (?,?)", [(k, json.dumps(v)) for k, v in meta.items()])
        n += len(mf)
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
