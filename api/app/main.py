"""SHOTOKAN Web API. Mounts one router per section; serves the built frontend when SHOTOKAN_STATIC is set."""
import contextlib, logging, os
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.gzip import GZipMiddleware
from . import settings, db, cache
from .auth import SharedLogin
from .routers import meta, players, sets, head_to_head, matchups, analysis, reports, characters, rankings, manual

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")

# MCP server (docs/mcp.md): read-only tools at /mcp for invited users, bearer tokens only. Off unless SHOTOKAN_MCP_TOKENS is set.
_mcp_http = None
if settings.MCP_TOKENS:
    from .mcp_server import mcp, http_app
    from .mcp_auth import BearerAuth, TokenStore
    _mcp_http = http_app()


@contextlib.asynccontextmanager
async def lifespan(app):
    # warm the slow pages (MR bands, traits) for the current snapshot and again after each publish (app/cache.py, 2026-12-17)
    stop = cache.start_warmer()
    try:
        if _mcp_http is None:
            yield
        else:
            async with mcp.session_manager.run():
                yield
    finally:
        if stop is not None:
            stop.set()


app = FastAPI(title="SHOTOKAN Web", version="0.1.0", docs_url="/api/docs", openapi_url="/api/openapi.json", lifespan=lifespan)
if settings.AUTH:
    app.add_middleware(SharedLogin)
if _mcp_http is not None:
    app.add_middleware(BearerAuth, store=TokenStore(settings.MCP_TOKENS))   # outermost: /mcp never reaches the shared login

for r in (meta, players, sets, head_to_head, matchups, analysis, reports, characters, rankings, manual):
    app.include_router(r.router, prefix="/api/v1")
if _mcp_http is not None:
    app.router.routes.extend(_mcp_http.routes)   # POST /mcp, before the site's catch-all route


@app.exception_handler(db.SnapshotError)
def snapshot_error(request: Request, exc: db.SnapshotError):
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.middleware("http")
async def cache_headers(request: Request, call_next):
    resp = await call_next(request)
    path = request.url.path
    if path.startswith("/api/v1/") and resp.status_code == 200:
        resp.headers["Cache-Control"] = "private, max-age=60"
    elif path.startswith("/_app/immutable/") and resp.status_code == 200:
        # hashed file names: a new build gets new names, so these never change (audit 2026-12-13)
        resp.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    elif not path.startswith(("/api/", "/mcp", "/healthz")) and "Cache-Control" not in resp.headers:
        # the app shell (HTML) and /_app/version.json: revalidate every time (ETag keeps it cheap), so a deploy shows at once
        resp.headers["Cache-Control"] = "no-cache"
    return resp


class Compress:
    """gzip for the API's JSON, the app shell and its assets (T-236: the players list is 857 KB as plain JSON). /mcp streams
    its answers, so it passes through untouched."""
    def __init__(self, app):
        self.app, self.gzip = app, GZipMiddleware(app, minimum_size=1000, compresslevel=5)

    async def __call__(self, scope, receive, send):
        plain = scope["type"] != "http" or scope["path"].startswith("/mcp")
        await (self.app if plain else self.gzip)(scope, receive, send)


app.add_middleware(Compress)


@app.get("/healthz", include_in_schema=False)
def healthz():
    try:
        return {"ok": True, "snapshot": db.meta()}
    except db.SnapshotError as e:
        return JSONResponse(status_code=503, content={"ok": False, "detail": str(e)})


if settings.STATIC_DIR and os.path.isdir(settings.STATIC_DIR):
    static = settings.STATIC_DIR
    app.mount("/_app", StaticFiles(directory=os.path.join(static, "_app")), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        f = os.path.normpath(os.path.join(static, path))
        if path and f.startswith(os.path.abspath(static)) and os.path.isfile(f):
            return FileResponse(f)
        return FileResponse(os.path.join(static, "index.html"))
