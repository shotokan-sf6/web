"""Settings from the environment (the server's /srv/shotokan/bot/bot.env, passed with `docker run --env-file`).

Secrets (DISCORD_TOKEN, ANTHROPIC_API_KEY, SHOTOKAN_MCP_TOKEN) are never logged or shown: they are kept out of repr(), and
the Anthropic key is not stored here at all (the SDK reads ANTHROPIC_API_KEY itself; we only check that it is set)."""
import os
from dataclasses import dataclass, field

DEFAULT_MCP_URL = "https://shotokan.hogberg.dev/mcp"
EFFORTS = ("low", "medium", "high", "xhigh", "max")


class ConfigError(ValueError):
    pass


def parse_ids(raw):
    """'1, 2,3' -> frozenset({1, 2, 3}); '' -> frozenset()."""
    out = set()
    for part in (raw or "").replace(" ", "").split(","):
        if not part:
            continue
        if not part.isdigit():
            raise ConfigError(f"not a Discord ID: {part!r}")
        out.add(int(part))
    return frozenset(out)


@dataclass(frozen=True)
class Config:
    discord_token: str = field(repr=False)
    mcp_token: str = field(repr=False)
    guild_id: int
    channel_ids: frozenset
    role_ids: frozenset = frozenset()          # empty: anyone in the allowed channels
    admin_ids: frozenset = frozenset()         # may run /shotokan usage and have no daily limit (guild admins may too)
    mcp_url: str = DEFAULT_MCP_URL
    model: str = "claude-opus-5-5"
    effort: str = "medium"
    max_tokens: int = 16000
    daily_limit: int = 20                      # questions per user per UTC day
    monthly_budget_usd: float = 0.0            # 0: no monthly cap
    max_thread_turns: int = 10                 # questions per thread before asking for a new one
    max_thread_input_tokens: int = 200_000     # a thread whose last request read more than this is closed to new questions
    max_concurrent: int = 2                    # Claude calls at once
    state_dir: str = "/data"
    application_id: int | None = None          # only used to log the invite link

    @classmethod
    def from_env(cls, env=None):
        env = os.environ if env is None else env
        get = lambda k, d="": (env.get(k) or d).strip()
        missing = [k for k in ("DISCORD_TOKEN", "ANTHROPIC_API_KEY", "SHOTOKAN_MCP_TOKEN", "ALLOWED_GUILD_ID", "ALLOWED_CHANNEL_IDS")
                   if not get(k)]
        if missing:
            raise ConfigError("missing settings: " + ", ".join(missing))
        guild = parse_ids(get("ALLOWED_GUILD_ID"))
        if len(guild) != 1:
            raise ConfigError("ALLOWED_GUILD_ID must be exactly one server ID")
        effort = get("EFFORT", "medium").lower()
        if effort not in EFFORTS:
            raise ConfigError(f"EFFORT must be one of {', '.join(EFFORTS)}")
        mcp_url = get("MCP_URL", DEFAULT_MCP_URL)
        if not mcp_url.startswith("https://"):
            raise ConfigError("MCP_URL must be an https:// URL (Anthropic's servers call it)")
        app_id = parse_ids(get("DISCORD_APPLICATION_ID"))
        try:
            return cls(
                discord_token=get("DISCORD_TOKEN"), mcp_token=get("SHOTOKAN_MCP_TOKEN"),
                guild_id=next(iter(guild)), channel_ids=parse_ids(get("ALLOWED_CHANNEL_IDS")),
                role_ids=parse_ids(get("ALLOWED_ROLE_IDS")), admin_ids=parse_ids(get("ADMIN_USER_IDS")),
                mcp_url=mcp_url, model=get("MODEL", "claude-opus-5-5"), effort=effort,
                max_tokens=int(get("MAX_TOKENS", "16000")), daily_limit=int(get("DAILY_LIMIT", "20")),
                monthly_budget_usd=float(get("MONTHLY_BUDGET_USD", "0")),
                max_thread_turns=int(get("MAX_THREAD_TURNS", "10")),
                max_thread_input_tokens=int(get("MAX_THREAD_INPUT_TOKENS", "200000")),
                max_concurrent=max(1, int(get("MAX_CONCURRENT", "2"))),
                state_dir=get("STATE_DIR", "/data"), application_id=next(iter(app_id), None),
            )
        except ValueError as e:
            if isinstance(e, ConfigError):
                raise
            raise ConfigError(f"a number setting is not a number: {e}") from None
