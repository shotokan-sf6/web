"""Bearer-token access for /mcp (2026-12-03): one token per invited person.

The token file (SHOTOKAN_MCP_TOKENS, JSON, written by deploy/mcp_token.py) holds only SHA-256 hashes:
  {"tokens": [{"id": "t3f9a1", "label": "Juzzy", "sha256": "...", "created": "2026-12-03", "expires": "2027-03-03" | null,
               "revoked": null | "2026-12-10"}]}
A request to /mcp needs `Authorization: Bearer <token>`; the token's hash must be in the file, not revoked and not expired.
The file is re-read when it changes, so adding or revoking a token needs no restart. Every request is logged with the
token's label (never the token). Other paths pass through untouched (the site keeps its own login)."""
import contextvars, datetime, hashlib, hmac, json, logging, os, time

log = logging.getLogger("shotokan.mcp")
_label = contextvars.ContextVar("mcp_label", default=None)
current_label = lambda: _label.get()


class TokenStore:
    def __init__(self, path):
        self.path, self.mtime, self.tokens, self.checked = path, None, [], 0.0

    def _load(self):
        now = time.monotonic()
        if now - self.checked < 2: return
        self.checked = now
        try:
            m = os.stat(self.path).st_mtime_ns
        except OSError:
            self.tokens, self.mtime = [], None; return
        if m != self.mtime:
            try:
                self.tokens = json.load(open(self.path, encoding="utf-8")).get("tokens", [])
                self.mtime = m
            except (OSError, ValueError) as e:
                log.error("mcp token file unreadable: %s", e)   # keep the last good list

    def check(self, token):
        """The matching token's record, or None."""
        self._load()
        h = hashlib.sha256(token.encode()).hexdigest()
        today = datetime.date.today().isoformat()
        for t in self.tokens:
            if hmac.compare_digest(t.get("sha256", ""), h):
                if t.get("revoked") or (t.get("expires") and t["expires"] < today):
                    return None
                return t
        return None


class BearerAuth:
    """ASGI middleware: requests under `prefix` need a valid bearer token; everything else passes through."""

    def __init__(self, app, store, prefix="/mcp"):
        self.app, self.store, self.prefix = app, store, prefix

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not (scope["path"] == self.prefix or scope["path"].startswith(self.prefix + "/")):
            return await self.app(scope, receive, send)
        auth = dict(scope.get("headers") or []).get(b"authorization", b"").decode("latin-1")
        rec = self.store.check(auth[7:].strip()) if auth[:7].lower() == "bearer " and len(auth) > 7 else None
        if not rec:
            log.warning("mcp denied %s %s from %s", scope.get("method"), scope["path"], (scope.get("client") or ["?"])[0])
            body = b'{"error":"invalid_token","detail":"A valid SHOTOKAN MCP bearer token is required."}'
            await send({"type": "http.response.start", "status": 401, "headers": [
                (b"content-type", b"application/json"), (b"www-authenticate", b'Bearer realm="SHOTOKAN MCP"'), (b"content-length", str(len(body)).encode())]})
            await send({"type": "http.response.body", "body": body})
            return
        tok = _label.set(rec.get("label") or rec.get("id"))
        try:
            log.info("mcp %s %s user=%s", scope.get("method"), scope["path"], rec.get("label"))
            await self.app(scope, receive, send)
        finally:
            _label.reset(tok)
