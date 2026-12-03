"""Run the SHOTOKAN MCP server over stdio (2026-12-03): for using it with your OWN data on your own machine.

    docker run -i --rm -v shotokan-local:/data:ro ghcr.io/shotokan-sf6/web mcp-stdio

Same tools as the site's /mcp, reading the snapshot at SHOTOKAN_DB (default /data/current.db). No token: stdio is only
reachable by the client that started it. Logs go to stderr (stdout carries the protocol). See docs/mcp-guide.md."""
import logging, sys
import anyio

logging.basicConfig(stream=sys.stderr, level=logging.WARNING, format="%(asctime)s %(name)s %(levelname)s %(message)s")
from .mcp_server import mcp   # noqa: E402

if __name__ == "__main__":
    anyio.run(mcp.run_stdio_async)
