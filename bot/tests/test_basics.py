"""Message splitting, settings, access control, rate limits, cost math."""
import datetime

import pytest
from conftest import ADMIN, CHAN, CHAN2, GUILD, ROLE, usage

from shotokan_bot.access import check_access, check_limits, is_admin
from shotokan_bot.config import Config, ConfigError, parse_ids
from shotokan_bot.costs import PRICES, Tally, call_cost
from shotokan_bot.splitting import split_message
from shotokan_bot.state import State


# ---- splitting ----------------------------------------------------------------------------------------------------
def test_short_text_is_one_chunk():
    assert split_message("hello") == ["hello"]
    assert split_message("   ") == []


def test_splits_on_paragraphs_and_respects_limit():
    paras = [("para %d " % i) * 30 for i in range(12)]
    text = "\n\n".join(paras)
    chunks = split_message(text, limit=500)
    assert all(len(c) <= 500 for c in chunks)
    assert len(chunks) > 1
    # every cut lands on a paragraph boundary: each chunk starts at a paragraph start
    assert all(c.startswith("para ") for c in chunks)
    assert " ".join(" ".join(chunks).split()) == " ".join(text.split())


def test_long_word_is_hard_cut():
    chunks = split_message("x" * 4500)
    assert [len(c) for c in chunks] == [1996, 1996, 508]


def test_code_block_reopened_across_chunks():
    text = "intro\n\n```py\n" + "\n".join(f"line_{i} = {i}" for i in range(300)) + "\n```\n\nafter"
    chunks = split_message(text, limit=600)
    assert all(len(c) <= 600 for c in chunks)
    for c in chunks:
        assert c.count("```") % 2 == 0, c[:80]
    assert chunks[1].startswith("```py\n")


def test_discord_default_limit():
    chunks = split_message(("word " * 1000).strip())
    assert all(len(c) <= 2000 for c in chunks) and len(chunks) == 3


# ---- settings -----------------------------------------------------------------------------------------------------
ENV = {"DISCORD_TOKEN": "d", "ANTHROPIC_API_KEY": "a", "SHOTOKAN_MCP_TOKEN": "m", "ALLOWED_GUILD_ID": "1",
       "ALLOWED_CHANNEL_IDS": "2, 3"}


def test_config_defaults_and_secrets_hidden():
    c = Config.from_env(ENV)
    assert (c.guild_id, c.channel_ids, c.role_ids) == (1, frozenset({2, 3}), frozenset())
    assert (c.model, c.effort, c.daily_limit, c.max_tokens) == ("claude-opus-5-5", "medium", 20, 16000)
    assert c.mcp_url == "https://shotokan.hogberg.dev/mcp"
    r = repr(c)
    assert "discord_token" not in r and "mcp_token" not in r


def test_config_missing_and_invalid():
    with pytest.raises(ConfigError, match="ANTHROPIC_API_KEY"):
        Config.from_env({k: v for k, v in ENV.items() if k != "ANTHROPIC_API_KEY"})
    with pytest.raises(ConfigError):
        Config.from_env({**ENV, "EFFORT": "turbo"})
    with pytest.raises(ConfigError):
        Config.from_env({**ENV, "MCP_URL": "http://insecure/mcp"})
    with pytest.raises(ConfigError):
        Config.from_env({**ENV, "ALLOWED_CHANNEL_IDS": "<channel id>"})
    with pytest.raises(ConfigError):
        Config.from_env({**ENV, "DAILY_LIMIT": "lots"})
    assert parse_ids("") == frozenset()


# ---- access -------------------------------------------------------------------------------------------------------
def test_access(cfg):
    ok = dict(guild_id=GUILD, channel_id=CHAN, role_ids=[ROLE])
    assert check_access(cfg, **ok) is None
    assert check_access(cfg, **{**ok, "guild_id": 999}) == "guild"
    assert check_access(cfg, **{**ok, "channel_id": 999}) == "channel"
    assert check_access(cfg, **{**ok, "role_ids": [1, 2]}) == "role"
    assert check_access(cfg, **{**ok, "role_ids": []}) == "role"
    # a thread under an allowed channel
    assert check_access(cfg, guild_id=GUILD, channel_id=5555, parent_id=CHAN2, role_ids=[ROLE]) is None
    assert check_access(cfg, guild_id=GUILD, channel_id=5555, parent_id=999, role_ids=[ROLE]) == "channel"


def test_empty_role_list_means_anyone(cfg):
    from dataclasses import replace
    open_cfg = replace(cfg, role_ids=frozenset())
    assert check_access(open_cfg, guild_id=GUILD, channel_id=CHAN, role_ids=[]) is None
    assert check_access(open_cfg, guild_id=GUILD, channel_id=999, role_ids=[]) == "channel"


def test_admin(cfg):
    assert is_admin(cfg, ADMIN) and is_admin(cfg, 1, guild_admin=True) and not is_admin(cfg, 1)


# ---- rate limit and state -----------------------------------------------------------------------------------------
class Clock:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


def test_daily_limit_counts_all_but_errors_and_resets(cfg):
    clock = Clock(datetime.datetime(2026, 12, 15, 23, 0, tzinfo=datetime.timezone.utc))
    st = State(":memory:", clock=clock)
    assert check_limits(cfg, st, 7) is None
    r1 = st.start(7, question="a")
    st.finish(r1, "ok", Tally(), 1.0)
    st.finish(st.start(7, question="b"), "error")          # failed: doesn't count
    st.start(7, question="c")                               # pending counts at once
    st.finish(st.start(7, question="d"), "refusal", Tally())
    assert st.used_today(7) == 3
    assert "3 questions" in check_limits(cfg, st, 7)
    assert check_limits(cfg, st, 7, admin=True) is None    # admins have no daily limit
    assert check_limits(cfg, st, 8) is None                 # per user
    clock.t += datetime.timedelta(hours=2)                  # next UTC day
    assert check_limits(cfg, st, 7) is None


def test_monthly_budget(cfg):
    from dataclasses import replace
    st = State(":memory:")
    t = Tally()
    t.add(usage(i=1_000_000, o=0))                          # $4
    st.finish(st.start(1), "ok", t, 2.0)
    assert check_limits(replace(cfg, monthly_budget_usd=5), st, 2) is None
    msg = check_limits(replace(cfg, monthly_budget_usd=4), st, 2, admin=True)
    assert msg and "budget" in msg                          # the budget stops admins too
    s = st.spend("month")
    assert s["n"] == 1 and s["cost_usd"] == pytest.approx(4.0)
    assert st.top_users("month")[0]["user_id"] == 1


# ---- cost math ----------------------------------------------------------------------------------------------------
def test_opus_55_prices():
    p = PRICES["claude-opus-5-5"]
    assert call_cost(usage(i=1_000_000, o=0), p) == pytest.approx(4.0)
    assert call_cost(usage(i=0, o=1_000_000), p) == pytest.approx(20.0)
    assert call_cost(usage(i=0, o=0, cr=1_000_000), p) == pytest.approx(0.20)
    assert call_cost(usage(i=0, o=0, cw=1_000_000), p) == pytest.approx(5.0)
    # a typical cached question: 2k new, 20k cache read, 1.5k out
    assert call_cost(usage(i=2000, o=1500, cr=20000), p) == pytest.approx(0.008 + 0.03 + 0.004)


def test_tally_sums_calls_and_prices_each_model():
    t = Tally(default_model="claude-opus-5-5")
    t.add(usage(i=1000, o=100, cr=5000, cw=200))
    t.add(usage(i=1000, o=100), model="claude-opus-5")     # a fallback call priced at its own rate
    t.add(usage(i=1000, o=0), model="some-unknown-model")  # unknown: priced as the configured model
    assert (t.calls, t.input_tokens, t.output_tokens, t.cache_read, t.cache_write) == (3, 3000, 200, 5000, 200)
    want = (1000 * 4 + 100 * 20 + 5000 * 0.2 + 200 * 5) / 1e6 + (1000 * 5 + 100 * 25) / 1e6 + 1000 * 4 / 1e6
    assert t.cost_usd == pytest.approx(want)
    assert t.models == ["claude-opus-5-5", "claude-opus-5", "some-unknown-model"]
