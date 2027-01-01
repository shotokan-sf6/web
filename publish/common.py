"""Shared definitions for the publish step: schema version, MR bands, weights, spectra."""
import re

SCHEMA_VERSION = "1.16"         # major.minor: the API refuses an unknown major, or a minor older than it needs
# 1.1: set_summary.game_scores_p2 (game scores from the second player's side)
# 1.4: reports (standalone HTML reports from the config's reports_dir)
# 1.9: manual_versions / manual_blobs / manual_timeline (the /manual pages, from the config's manual_dir; 2026-12-15)
# 1.10: style_labels (per set, from the tools) and player_character.profile_line_json (the player page's trait line; 2026-12-17, T-75)
# 1.11: frame_data holds SHOTOKAN's own values only (measured startup, reach, reach_vs_move, cancel, poke_class; T-118, 2026-12-17)
# 1.12: move_list / move_frames / move_frames_meta: SHOTOKAN's move property reference measured from the captures (the tools'
#       frame_data/move_frames.json, the newest patch per character, carried values stored once and marked; T-114, 2026-12-17)
# 1.13: move_frames.varies ('height' / 'spacing'); block_adv / hit_adv are the normal value (a clean hit on the first active
#       frame), counter-hit / punish-counter / Drive Rush values come by formula and leave the snapshot; active, recovery and
#       the whiff totals join (T-128, 2026-12-18)
# 1.14: the wiki's frame values leave the copied tables (T-179, 2026-12-22): punish_windows.wiki_adv, pokes.startup,
#       oki_strings / pressure_strings startup and wiki_adv; punish_windows.adv_used is the measured adv only (adv_band NULL
#       without it) and check_note drops the wiki's number. No API reads the removed columns, so a minor version (docs/data-sync.md)
# 1.16: confirm_windows (the hit confirm windows per button and link, an allowlist of columns), and metrics of the kind 'gap' and with
#       a floor (metric_defs.num2, den2, min_n; T-313, 2026-12-31). An older API ignores the table and the gaps, but would show a
#       confirm share without its 25 + 25 floor: rebuild the server before the first 1.16 snapshot
# 1.15: game_stats and set_stats are views over compact tables with coded ids (stat_metrics, stat_games, stat_game_values, stat_sets,
#       stat_set_values; derive/compact.py, T-237, 2026-12-25). Same names, columns and rows for anything that reads them

# ---- MR bands (docs/analysis-methods.md) -------------------------------------
BANDS = [  # (id, label, lo, hi) on effective MR; Master only
    ("lt1400", "Below 1400", None, 1400),
    ("1400_1600", "1400-1599", 1400, 1600),
    ("1600_1700", "1600-1699", 1600, 1700),
    ("1700_1800", "1700-1799", 1700, 1800),
    ("1800_2000", "1800-1999", 1800, 2000),
    ("2000p", "2000+", 2000, None),
]
NON_MASTER = ("diamond_below", "Under Master")   # id kept from schema 1.0 (was "Diamond and below")
UNKNOWN = ("unknown", "MR unknown")
LEAGUES = ("rookie", "iron", "bronze", "silver", "gold", "platinum", "diamond")

# draft weights, pending review (docs/analysis-methods.md)
WEIGHTS = {"diamond_below": 0.5, "lt1600": 0.75, "1600_1800": 1.0, "1800_2000": 2.0, "2000_2100": 3.0, "2100p": 4.0, "unknown": 0.75}

JP_OFFSET = 200   # deferred: no region data yet, so never applied


def effective_mr(mr, region=None):
    if mr is None:
        return None
    return mr - JP_OFFSET if (region or "").upper() == "JP" else mr


def parse_rank(rank):
    """'1692 MR' -> (1692, None); 'Diamond' / 'Platinum 3' -> (None, 'Diamond'); else (None, None)."""
    if not rank:
        return None, None
    m = re.match(r"\s*(\d{3,4})\s*MR", str(rank))
    if m:
        return int(m.group(1)), None
    league = str(rank).split()[0].capitalize()
    return (None, league) if league.lower() in LEAGUES else (None, None)


def band_for(mr, league=None, region=None):
    """Band id and label for one player at one set."""
    if mr is None:
        return NON_MASTER if league else UNKNOWN
    e = effective_mr(mr, region)
    for bid, label, lo, hi in BANDS:
        if (lo is None or e >= lo) and (hi is None or e < hi):
            return bid, label
    return UNKNOWN


def weight_for(mr, league=None, region=None):
    if mr is None:
        return WEIGHTS["diamond_below"] if league else WEIGHTS["unknown"]
    e = effective_mr(mr, region)
    return (WEIGHTS["lt1600"] if e < 1600 else WEIGHTS["1600_1800"] if e < 1800 else WEIGHTS["1800_2000"] if e < 2000
            else WEIGHTS["2000_2100"] if e < 2100 else WEIGHTS["2100p"])


# ---- spectra -----------------------------------------------------------------
# tools/spectra.py AXES (2026-12-17, T-71 audit: approved T-73 / T-74 / T-76 / T-77, then settled the names; tools
# docs/GLOSSARY.md). Keep in step with the tools.
ENDS = {"Temperament (defense)": ("Reversal timing", "Delay timing"), "Temperament (offense)": ("Presses when minus", "Respects minus"),
        "Risk tolerance": ("Low", "High"), "Initiative": ("Reactive", "Proactive"),
        "Jumping": ("Grounded", "Airborne"), "Offense mix": ("Strikes", "Throws"), "Defense method": ("Blocks", "Parries"),
        "Button economy": ("Patient", "Busy"), "Poke volume": ("Few pokes", "Poke-heavy"),
        # 2026-12-04: five movement spectra from neutral frames (tools/shared_core_movement.py)
        "Footwork rhythm": ("Stutter-stepper", "Glider"), "Direction": ("Advancer", "Retreater"),
        "Neutral posture": ("Crouched", "Upright"), "Gap-closing": ("Walks in", "Dashes / rushes in"), "Escape": ("Holds ground", "Back-dasher"),
        # internal: set pages only
        "Space": ("Gives ground", "Takes ground"), "Drive spending": ("Saves", "Spends")}
AXES = list(ENDS)
# Internal spectra (2026-12-17): computed every set and shown on set pages, left out of profiles, per-character spectra,
# comparisons and the profile line: Space and Drive spending mostly track who won.
INTERNAL = {"Space", "Drive spending"}
SET_ONLY = INTERNAL   # old name (2026-12-03: Composure, Adaptability, Variety)
PROFILE_AXES = [a for a in AXES if a not in INTERNAL]
# axes that no longer exist (dropped or folded into a qualifier) and renamed ones, for review write-ups stored before 2026-12-17
DROPPED = {"Composure", "Adaptability", "Variety", "Press value", "Cash-in"}   # Variety dropped 2026-12-17 (tools migration 0018)
RENAMED = {"Neutral": "Jumping", "Resource use": "Drive spending"}


LABELS = {"Temperament (defense)": ("Reversal timing", "Leans to reversal timing", "Mixed", "Leans to delay timing", "Delay timing"),
          "Temperament (offense)": ("Presses when minus", "Leans to pressing when minus", "Mixed", "Leans to respecting minus", "Respects minus"),
          "Risk tolerance": ("Very low", "Low", "Medium", "High", "Very high"),
          "Space": ("Gives ground", "Leans to giving ground", "Even", "Leans to taking ground", "Takes ground"),
          "Drive spending": ("Saves", "Leans to saving", "Mixed", "Leans to spending", "Spends"),
          "Offense mix": ("Strikes", "Leans to strikes", "Mixed", "Leans to throws", "Throws"),
          "Defense method": ("Blocks", "Leans to blocking", "Mixed", "Leans to parrying", "Parries"),
          "Poke volume": ("Few pokes", "Leans to few pokes", "Mixed", "Leans poke-heavy", "Poke-heavy"),
          "Footwork rhythm": ("Stutter-stepper", "Leans to stutter-stepping", "Mixed", "Leans to gliding", "Glider"),
          "Direction": ("Advancer", "Leans to advancing", "Even", "Leans to retreating", "Retreater"),
          "Neutral posture": ("Crouched", "Leans crouched", "Mixed", "Leans upright", "Upright"),
          "Gap-closing": ("Walks in", "Leans to walking in", "Mixed", "Leans to dashing in", "Dashes / rushes in"),
          "Escape": ("Holds ground", "Leans to holding ground", "Mixed", "Leans to back-dashing", "Back-dasher")}

# ---- profile line (2026-12-17, T-75) -----------------------------------------
# The same rules as tools/spectra.py profile_line(): keep the two in step. The 2-3 kept-visible spectra furthest from 3
# (the mean over the player's sets on the character, at least 0.75 away), 10+ sets; "rarely crouches" when Neutral
# posture averages 4.5+; style labels (tools table style_labels) only when they held in more than half of the sets.
LINE_MIN_SETS, LINE_MIN_DIST, LINE_MAX = 10, 0.75, 3
LINE_WORDS = {"Temperament (defense)": ("Reversal timing on defense", "Delay timing on defense"),
              "Temperament (offense)": ("Presses when minus", "Respects minus"), "Risk tolerance": ("Low risk", "High risk"),
              "Jumping": ("Grounded", "Jumps a lot"), "Offense mix": ("Strike-heavy offense", "Throw-heavy offense"),
              "Escape": ("Holds ground", "Back-dashes"), "Neutral posture": ("Crouches a lot", "Upright")}


def profile_line(set_scores, set_labels=None, min_sets=LINE_MIN_SETS):
    """set_scores: [{axis: score}] one per set with spectra; set_labels: [[{label, pair, profile, tell}]] one per set with
    labels. None under min_sets, else {traits: [{axis, mean, end, word}], tell, labels: [{label, pair, n, of}], text, sets}."""
    n = len(set_scores)
    if n < min_sets:
        return None
    means = {}
    for a in PROFILE_AXES:
        v = [d[a] for d in set_scores if d.get(a) is not None]
        if len(v) >= min_sets:
            means[a] = sum(v) / len(v)
    cand = sorted(((abs(m - 3), a, m) for a, m in means.items() if abs(m - 3) >= LINE_MIN_DIST), reverse=True)[:LINE_MAX]
    traits = []
    for _, a, m in cand:
        side = 0 if m < 3 else 1
        traits.append(dict(axis=a, mean=round(m, 2), end=ENDS[a][side], word=(LINE_WORDS.get(a) or ENDS[a])[side]))
    tell = (means.get("Neutral posture") or 0) >= 4.5
    labels, of = [], len(set_labels or [])
    if set_labels:
        cnt, pair = {}, {}
        for L in set_labels:
            for l in {x["label"]: x for x in L if x.get("profile") and not x.get("tell")}.values():
                cnt[l["label"]] = cnt.get(l["label"], 0) + 1; pair[l["label"]] = l.get("pair")
        labels = [dict(label=l, pair=pair[l], n=c, of=of) for l, c in sorted(cnt.items(), key=lambda x: -x[1]) if c * 2 > of]
    words = [t["word"] for t in traits] + (["rarely crouches"] if tell and "Neutral posture" not in [t["axis"] for t in traits] else [])
    if words:
        text = ", ".join([words[0]] + [w[:1].lower() + w[1:] for w in words[1:]])
    else:
        lean = max(((abs(m - 3), a, m) for a, m in means.items()), default=None)
        r = round(lean[2]) if lean else 3
        text = f"Balanced, {ENDS[lean[1]][0 if r <= 2 else 1].lower()} lean" if lean and r != 3 else "Balanced"
    return dict(traits=traits, tell=tell, labels=labels, text=text, sets=n)


def split_chars(label):
    """A set's character label -> the characters in it. A set with a character swap is stored as "Cammy / Mai";
    it counts as a set on each character, so player pages never list the combination as a character of its own."""
    return [c.strip() for c in (label or "").split(" / ") if c.strip()]


def main_char(chars):
    """The most-played character in a played-order list, ties to the one played first (tools shotokan/chars.py, T-152 Q1)."""
    chars = [c for c in chars if c]
    if not chars:
        return None
    top = max(chars.count(c) for c in chars)
    return next(c for c in chars if chars.count(c) == top)


def set_chars(con):
    """{(set_key, player_id): [characters per game, in game order]} from games (T-152: a player can switch mid-set)."""
    out = {}
    for r in con.execute("select set_key, p1_player_id, p2_player_id, p1_char, p2_char from games order by set_key, game_no, replay_id"):
        for pid, ch in ((r[1], r[3]), (r[2], r[4])):
            if pid is not None:
                out.setdefault((r[0], pid), []).append(ch)
    return out


def chars_played(played, set_key, pid, label):
    """The characters a player played in a set, the set's (most-played) one first, then the others in the order first
    played (T-152 Q2: a set counts on every character played in it; set-level stats stay on the first). Falls back to the
    set's label (split_chars) when the set has no games with characters."""
    cs = [c for c in played.get((set_key, pid), []) if c]
    if not cs:
        return split_chars(label)
    first = split_chars(label)[:1] or [main_char(cs)]
    if first[0] not in cs:   # a hand-set label no game has: keep it alone
        return split_chars(label)
    return first + [c for c in dict.fromkeys(cs) if c != first[0]]


def spectrum_label(axis, s):
    if axis in LABELS: return LABELS[axis][s - 1]
    l, r = ENDS[axis]
    return {1: f"Very {l.lower()}", 2: f"Leans {l.lower()}", 3: "Middle", 4: f"Leans {r.lower()}", 5: f"Very {r.lower()}"}[s]


def confidence_for(n):
    return "Low" if n < 3 else "Medium" if n < 10 else "High"
