"""Tests for the Discord bot. No network: the Anthropic client is a fake, Discord isn't touched.
Run from the repo root:  python -m pytest -q bot/tests"""
import os
import sys
from types import SimpleNamespace

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shotokan_bot.config import Config  # noqa: E402

GUILD, CHAN, CHAN2, ROLE, ADMIN = 111, 222, 223, 333, 444


@pytest.fixture
def cfg():
    return Config(discord_token="discord-secret", mcp_token="shk_secret", guild_id=GUILD,
                  channel_ids=frozenset({CHAN, CHAN2}), role_ids=frozenset({ROLE}), admin_ids=frozenset({ADMIN}),
                  daily_limit=3, max_thread_turns=3, max_thread_input_tokens=50_000, state_dir=":memory:")


def q_text(text):
    return [{"type": "text", "text": text}]


def usage(i=100, o=50, cr=0, cw=0):
    return SimpleNamespace(input_tokens=i, output_tokens=o, cache_read_input_tokens=cr, cache_creation_input_tokens=cw)


def block(kind, **kw):
    return SimpleNamespace(type=kind, **kw)


def message(content, stop="end_turn", u=None, model="claude-opus-5-5", category=None):
    return SimpleNamespace(content=content, stop_reason=stop, usage=u or usage(), model=model,
                           stop_details=SimpleNamespace(category=category) if category else None)


class FakeStream:
    def __init__(self, msg):
        self.msg = msg

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def get_final_message(self):
        if isinstance(self.msg, BaseException):
            raise self.msg
        return self.msg


class FakeClient:
    """client.beta.messages.stream(**kw) -> the next scripted message (or exception); records each request."""

    def __init__(self, *msgs):
        self.script = list(msgs)
        self.requests = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(stream=self._stream))

    def _stream(self, **kw):
        self.requests.append({**kw, "messages": [dict(m) for m in kw["messages"]]})
        return FakeStream(self.script.pop(0))
