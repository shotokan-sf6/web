"""Shared definitions for the publish step: schema version, MR bands, weights, spectra."""
import re

SCHEMA_VERSION = "1.9"          # major.minor: the API refuses an unknown major, or a minor older than it needs
# 1.1: set_summary.game_scores_p2 (game scores from the second player's side)
# 1.4: reports (standalone HTML reports from the config's reports_dir)
# 1.9: manual_versions / manual_blobs / manual_timeline (the /manual pages, from the config's manual_dir; 2026-12-15)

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
ENDS = {"Temperament (defense)": ("Impulsive", "Mindful"), "Temperament (offense)": ("Impulsive", "Mindful"),
        "Adaptability": ("Inelastic", "Elastic"), "Risk tolerance": ("Low", "High"), "Initiative": ("Reactive", "Proactive"),
        "Composure": ("Steady", "Tilts"), "Variety": ("Scripted", "Mixed"), "Resource use": ("Conservative", "Spendthrift"),
        "Space": ("Gives ground", "Takes ground"), "Cash-in": ("Speculative", "Cashes in"),
        # 2026-12-03 (tools/spectra.py): four style spectra, scored against the player's character like every axis but the set-only ones
        "Neutral": ("Grounded", "Airborne"), "Offense mix": ("Strikes", "Throws"), "Defense method": ("Blocks", "Parries"),
        "Button economy": ("Patient", "Busy"),
        # 2026-12-04 (tools/spectra.py): damage per decision press (feeds the Button economy combination label) and five
        # movement spectra from neutral frames (tools/shared_core_movement.py); all scored against the player's character
        "Press value": ("Low", "High"), "Footwork rhythm": ("Stutter-stepper", "Glider"), "Direction": ("Advancer", "Retreater"),
        "Neutral posture": ("Crouched", "Upright"), "Gap-closing": ("Walks in", "Dashes / rushes in"), "Escape": ("Holds ground", "Back-dasher")}
AXES = list(ENDS)
# Composure, Adaptability and Variety describe one set (5-7% of their variance is between players): shown on set pages, left out of
# profile and per-character averages (2026-12-03, work/proposals/archetypes-v2.md)
SET_ONLY = {"Composure", "Adaptability", "Variety"}
PROFILE_AXES = [a for a in AXES if a not in SET_ONLY]


LABELS = {"Space": ("Gives ground", "Leans to giving ground", "Even", "Leans to taking ground", "Takes ground"),
          "Cash-in": ("Speculative", "Leans speculative", "Mixed", "Leans to cashing in", "Cashes in"),
          "Offense mix": ("Strikes", "Leans to strikes", "Mixed", "Leans to throws", "Throws"),
          "Defense method": ("Blocks", "Leans to blocking", "Mixed", "Leans to parrying", "Parries"),
          "Press value": ("Very low", "Low", "Medium", "High", "Very high"),
          "Footwork rhythm": ("Stutter-stepper", "Leans to stutter-stepping", "Mixed", "Leans to gliding", "Glider"),
          "Direction": ("Advancer", "Leans to advancing", "Even", "Leans to retreating", "Retreater"),
          "Neutral posture": ("Crouched", "Leans crouched", "Mixed", "Leans upright", "Upright"),
          "Gap-closing": ("Walks in", "Leans to walking in", "Mixed", "Leans to dashing in", "Dashes / rushes in"),
          "Escape": ("Holds ground", "Leans to holding ground", "Mixed", "Leans to back-dashing", "Back-dasher")}


def split_chars(label):
    """A set's character label -> the characters in it. A set with a character swap is stored as "Cammy / Mai";
    it counts as a set on each character, so player pages never list the combination as a character of its own."""
    return [c.strip() for c in (label or "").split(" / ") if c.strip()]


def spectrum_label(axis, s):
    if axis in LABELS: return LABELS[axis][s - 1]
    l, r = ENDS[axis]
    return {1: f"Very {l.lower()}", 2: f"Leans {l.lower()}", 3: "Middle", 4: f"Leans {r.lower()}", 5: f"Very {r.lower()}"}[s]


def confidence_for(n):
    return "Low" if n < 3 else "Medium" if n < 10 else "High"
