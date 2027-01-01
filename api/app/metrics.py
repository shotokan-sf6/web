"""Metric definitions, read from the snapshot (2026-12-10).

The tools keep one registry of every metric (tools repo: shotokan/metrics.py): label, group, how it is computed from the
stored set_stats counters (num / den) and how it is scaled. It reaches the snapshot as the table metric_defs, so pages
and MCP tools use the same definitions as the tools, reports and coaching skills. Older snapshots without the table fall
back to the labels a page passes in.

Scaling rules (the same as the tools):
  count  per round: sum(num) / sum(rounds), pooled over the sets in view
  rate   percentage: 100 * sum(num) / sum(den), pooled
  ratio  sum(num) / sum(den)
  gap    percentage points: 100 * sum(num) / sum(den) - 100 * sum(num2) / sum(den2), each side pooled
  share  stored 0-1 share, shown as a percentage
A metric with min_n has no value until its den, and its den2 when it names one, both reach it (T-313: hit confirms need 25 hits and
25 blocks, for a share of the hits too).
Rounds come from the stored 'rounds' counter; snapshots from before it existed count them from games.round_winners.

T-181 (2026-12-22): value() is the tools' metrics.compute (one rule for every page: pooled sums in, the metric out),
counters() the stored set_stats counters a metric reads, internal() the keys metric_defs flags internal (the snapshot's
metric_defs.internal, filled from the tools' metrics.INTERNAL; pages and MCP tools leave them out instead of keeping a copy).
"""
from .db import rows, engine, _state

_cache = {"key": None, "defs": {}}


def defs():
    """{key or alias: definition dict}; {} when the snapshot has no metric_defs."""
    engine()
    if _cache["key"] != _state["key"]:
        out = {}
        try:
            for r in rows("select * from metric_defs"):
                out[r["key"]] = r
                for a in (r.get("aliases") or "").split(","):
                    if a.strip():
                        out.setdefault(a.strip(), r)
        except Exception:   # older snapshot: no metric_defs table
            out = {}
        _cache.update(key=_state["key"], defs=out)
    return _cache["defs"]


def get(key):
    return defs().get(key)


def by_parts(num, den):
    """The registry metric computed as num / den (a rate or ratio), or None."""
    return next((d for d in defs().values() if d.get("num") == num and d.get("den") == den), None)


def rate_label(num, den, default=None):
    """The registry label of the num / den metric, without its '(%)' suffix (pages add the unit)."""
    d = by_parts(num, den)
    return d["label"].replace(" (%)", "") if d else default


def label(key, default=None):
    d = get(key)
    return d["label"] if d else default


def group(key, default=None):
    d = get(key)
    return d["grp"] if d else default


def round_counts(set_keys=None):
    """{set_key: rounds played}, from games.round_winners (used when a set has no stored 'rounds' counter)."""
    out = {}
    for x in rows("select set_key, round_winners from games"):
        if set_keys is not None and x["set_key"] not in set_keys:
            continue
        out[x["set_key"]] = out.get(x["set_key"], 0) + len([w for w in (x["round_winners"] or "").split(",") if w.strip()])
    return out


def counters(key):
    """The set_stats counters the metric reads (num, den, and num2 / den2 of a gap or a floor), or []."""
    d = get(key) or {}
    return [x for x in (d.get("num"), d.get("den"), d.get("num2"), d.get("den2")) if x]


def enough(d, totals):
    """Both sides of the metric reach its min_n (True for a metric without one)."""
    n = d.get("min_n")
    return not n or all((totals.get(k) or 0) >= n for k in (d.get("den"), d.get("den2")) if k)


def value(key_or_def, totals):
    """The metric's value from pooled counters (a dict of sums over player-sets; '_sets' = how many were pooled, 'rounds' /
    'games' the bases), as the tools' metrics.compute: count per round (or per its den, per game, per set), rate
    100 x sum(num) / sum(den), ratio sum(num) / sum(den), gap the difference of two rates in points, share 100 x sum / sets, base the
    sum. None when a base is 0 or under the metric's min_n, or the metric is unknown or a 'value' metric."""
    d = get(key_or_def) if isinstance(key_or_def, str) else key_or_def
    if not d:
        return None
    g = lambda k: totals.get(k) or 0
    kind, num, den = d["kind"], d.get("num"), d.get("den")
    if kind == "count":
        b = g(den) if den else {"round": g("rounds"), "game": g("games"), "set": totals.get("_sets", 1)}[d.get("per") or "round"]
        return g(num) / b if b else None
    if not enough(d, totals):
        return None
    if kind == "gap":
        return 100 * (g(num) / g(den) - g(d.get("num2")) / g(d.get("den2"))) if g(den) and g(d.get("den2")) else None
    if kind in ("rate", "ratio"):
        return (100 if kind == "rate" else 1) * g(num) / g(den) if g(den) else None
    if kind == "share":
        return 100 * g(num) / (totals.get("_sets") or 1)
    if kind == "base":
        return g(num)
    return None


def base_of(key_or_def):
    """The counter a player-set must store to enter the metric's pool: its den, else its num (counts per round also need
    'rounds'). A player-set without it is unknown for that metric, not zero."""
    d = get(key_or_def) if isinstance(key_or_def, str) else key_or_def
    return (d.get("den") or d.get("num")) if d else None


def internal():
    """The metric keys (and their aliases) flagged internal in the snapshot's metric_defs (T-181); empty for a snapshot
    from before the flag."""
    return {k for k, d in defs().items() if d.get("internal")}


def per_round(counters, num, rounds=None):
    """A count per round from one set's (or pooled) counters; rounds from the stored counter, else the given number."""
    n = counters.get("rounds") or rounds
    return (counters.get(num, 0) or 0) / n if n else None
