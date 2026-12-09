"""Reports: standalone HTML write-ups shipped in the snapshot (publish/derive/reports.py). Empty when the publish config has no reports_dir."""
from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse
from ..util import wrap
from ..queries import reports as R
from ..report_theme import apply as dojo

router = APIRouter(prefix="/reports", tags=["reports"])

# The report is shown in a sandboxed frame on the site. Belt and braces: no scripts, no network, only inline styles and
# data: images, and only this site may frame it.
# font-src 'self' lets the Dojo Board theme (report_theme.py) use the site's fonts from /fonts/.
CSP = "default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'self'"


@router.get("")
def reports(player: int | None = None):
    """All reports, newest first, without the HTML; player=ID keeps the ones that cover that player."""
    return wrap(R.all_(player))


@router.get("/{report_id}")
def report(report_id: str):
    r = R.get(report_id)
    if not r:
        raise HTTPException(404, "no such report")
    return wrap(r)


@router.get("/{report_id}/html", response_class=HTMLResponse)
def report_html(report_id: str):
    h = R.html(report_id)
    if h is None:
        raise HTTPException(404, "no such report")
    return HTMLResponse(dojo(h), headers={"Content-Security-Policy": CSP, "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer"})
