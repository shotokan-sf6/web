"""Cache headers (audit 2026-12-13): hashed assets cached for a year, the app shell and version.json revalidated."""


def test_hashed_assets_are_immutable(client):
    r = client.get("/_app/immutable/a.js")
    assert r.status_code == 200 and "immutable" in r.headers["cache-control"]


def test_app_shell_revalidates(client):
    for path in ("/", "/sets/X/neutral", "/_app/version.json"):
        r = client.get(path)
        assert r.status_code == 200 and r.headers["cache-control"] == "no-cache", path


def test_api_keeps_its_own_cache(client):
    r = client.get("/healthz")
    assert "cache-control" not in r.headers
