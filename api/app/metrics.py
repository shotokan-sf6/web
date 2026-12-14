"""Metric definitions, read from the snapshot (2026-12-10).

The tools keep one registry of every metric (tools repo: shotokan/metrics.py): label, group, how it is computed from the
stored set_stats counters (num / den) and how it is scaled. It reaches the snapshot as the table metric_defs, so pages
and MCP tools use the same definitions as the tools, reports and coaching skills. Older snapshots without the table fall
back to the labels a page passes in.

Scaling rules (the same as the tools):
  count  per round: sum(num) / sum(rounds), pooled over the sets in view
  rate   percentage: 100 * sum(num) / sum(den), pooled
  ratio  sum(num) / sum(den)
  share  stored 0-1 share, shown as a percentage
Rounds come from the stored 'rounds' counter; snapshots from before it existed count them from games.round_winners.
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


def per_round(counters, num, rounds=None):
    """A count per round from one set's (or pooled) counters; rounds from the stored counter, else the given number."""
    n = counters.get("rounds") or rounds
    return (counters.get(num, 0) or 0) / n if n else None
