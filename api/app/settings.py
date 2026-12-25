"""Runtime settings, all from environment variables (no secrets in code or images)."""
import os

DB_PATH = os.environ.get("SHOTOKAN_DB", "/data/current.db")
STATIC_DIR = os.environ.get("SHOTOKAN_STATIC", "")            # built frontend; empty = API only (nginx serves it)
BASE_URL = os.environ.get("SHOTOKAN_BASE_URL", "/")
# optional shared login inside the app, for running without nginx: "user:sha256-hex-of-password"
AUTH = os.environ.get("SHOTOKAN_AUTH", "")
# MCP server at /mcp (2026-12-03): on when this points to a bearer-token file (deploy/mcp_token.py writes it; hashes only)
MCP_TOKENS = os.environ.get("SHOTOKAN_MCP_TOKENS", "")
# Buckler rankings file (2026-12-09): default rankings.json next to current.db, replaced hourly by the publishing machine
RANKINGS_PATH = os.environ.get("SHOTOKAN_RANKINGS", "")
SUPPORTED_MAJOR = "1"
MIN_MINOR = 15         # 1.15: the compact stats tables (queries/traits.py set_stats_for reads them directly)
