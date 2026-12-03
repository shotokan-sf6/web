#!/usr/bin/env python3
"""Manage SHOTOKAN MCP bearer tokens (docs/mcp.md). Standard library only; run on the server as the shotokan user.

  mcp_token.py add "LABEL" [--days 90]     create a token for one person; prints it ONCE (only its hash is stored)
  mcp_token.py list                        id, label, created, expires, revoked (never the tokens)
  mcp_token.py revoke ID_OR_LABEL          revoke a token (the API notices within a few seconds, no restart)
  --file PATH                              token file (default /srv/shotokan/mcp/tokens.json, or $SHOTOKAN_MCP_TOKENS_FILE)

The container reads the same file through a read-only mount (SHOTOKAN_MCP_TOKENS=/mcp-auth/tokens.json).
Send each token to its person privately (a DM, not a channel); anyone holding it can read the data."""
import argparse, datetime, hashlib, json, os, secrets, sys, tempfile

DEFAULT = os.environ.get("SHOTOKAN_MCP_TOKENS_FILE", "/srv/shotokan/mcp/tokens.json")


def load(path):
    try:
        return json.load(open(path, encoding="utf-8"))
    except FileNotFoundError:
        return {"tokens": []}


def save(path, data):
    d = os.path.dirname(os.path.abspath(path)); os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".tokens-")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    os.chmod(tmp, 0o644)   # hashes only; the container user must be able to read it
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["add", "list", "revoke"])
    ap.add_argument("arg", nargs="?")
    ap.add_argument("--days", type=int, default=90, help="expiry in days (0 = never); default 90")
    ap.add_argument("--file", default=DEFAULT)
    a = ap.parse_args()
    data = load(a.file); today = datetime.date.today()
    if a.cmd == "add":
        if not a.arg: sys.exit("add needs a label (who the token is for)")
        if any(t["label"] == a.arg and not t.get("revoked") for t in data["tokens"]):
            sys.exit(f"{a.arg} already has an active token; revoke it first or use another label")
        token = "shk_" + secrets.token_urlsafe(32)
        rec = {"id": "t" + secrets.token_hex(3), "label": a.arg, "sha256": hashlib.sha256(token.encode()).hexdigest(),
               "created": today.isoformat(), "expires": (today + datetime.timedelta(days=a.days)).isoformat() if a.days else None, "revoked": None}
        data["tokens"].append(rec); save(a.file, data)
        print(f"token for {a.arg} (id {rec['id']}, expires {rec['expires'] or 'never'}); shown once, send it privately:\n\n{token}\n")
    elif a.cmd == "list":
        for t in data["tokens"]:
            state = f"revoked {t['revoked']}" if t.get("revoked") else ("expired" if t.get("expires") and t["expires"] < today.isoformat() else "active")
            print(f"{t['id']:8} {t['label']:24} created {t['created']}  expires {t.get('expires') or 'never':10}  {state}")
        if not data["tokens"]: print("no tokens")
    else:
        hit = [t for t in data["tokens"] if a.arg in (t["id"], t["label"]) and not t.get("revoked")]
        if not hit: sys.exit(f"no active token with id or label {a.arg}")
        for t in hit: t["revoked"] = today.isoformat()
        save(a.file, data); print(f"revoked {', '.join(t['id'] + ' (' + t['label'] + ')' for t in hit)}")


if __name__ == "__main__":
    main()
