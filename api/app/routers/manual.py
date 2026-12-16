"""Manual (2026-12-15, schema 1.9): the /manual pages. Docs versioned by content at publish (publish/derive/manual.py), the
CHANGELOG timeline, and the live metric definitions. A snapshot without a manual answers available: false."""
from fastapi import APIRouter, Query
from ..util import wrap, not_found
from ..queries import manual as Q

router = APIRouter(prefix="/manual", tags=["manual"])
DATE = r"^\d{4}-\d\d-\d\d$"


@router.get("")
def overview():
    """The newest version's catalog (sections, files with titles) and every version's summary."""
    return wrap(Q.overview())


@router.get("/doc")
def doc(path: str = Query(..., max_length=200), date: str | None = Query(None, pattern=DATE)):
    """One manual file (markdown or JSON text) as of a version; the newest version by default."""
    r = Q.doc(path, date)
    if r is None:
        not_found("manual file")
    return wrap(r)


@router.get("/metrics")
def metrics():
    """Every metric definition (label, group, meaning, scaling) from the snapshot's metric_defs, grouped."""
    return wrap(Q.metrics())


@router.get("/history")
def history():
    """Versions and CHANGELOG entries by date, newest first."""
    return wrap(Q.history())


@router.get("/versions/{date}")
def version(date: str):
    r = Q.version(date) if len(date) == 10 else None
    if r is None:
        not_found("manual version")
    return wrap(r)


@router.get("/diff")
def diff(path: str = Query(..., max_length=200), date: str = Query(..., pattern=DATE)):
    """One file's line diff from the version on `date` to the newest version."""
    r = Q.diff(path, date)
    if r is None:
        not_found("manual file")
    return wrap(r)
