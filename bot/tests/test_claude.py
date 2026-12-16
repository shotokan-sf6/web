"""The Claude call and the thread history, with a fake Anthropic client (no API calls, no spend)."""
import asyncio

import anthropic
import httpx2
import pytest
from conftest import FakeClient, block, message, usage

from shotokan_bot.claude import BETAS, CUT_OFF_NOTE, REFUSAL_TEXT, Asker
from shotokan_bot.discord_app import friendly_error, thread_name, usage_report, user_turn
from shotokan_bot.history import ThreadStore
from shotokan_bot.prompt import SYSTEM_PROMPT
from shotokan_bot.state import State


def run(coro):
    return asyncio.run(coro)


def q(text):
    return user_turn("tester", text)


def test_request_shape(cfg):
    kw = Asker(cfg, client=FakeClient()).request([{"role": "user", "content": "hi"}])
    assert kw["model"] == "claude-opus-5-5" and kw["max_tokens"] == 16000
    assert kw["betas"] == ["mcp-client-2025-11-20", "server-side-fallback-2026-07-01"] == BETAS
    assert kw["mcp_servers"] == [{"type": "url", "url": "https://shotokan.hogberg.dev/mcp", "name": "shotokan",
                                  "authorization_token": "shk_secret"}]
    assert kw["tools"] == [{"type": "mcp_toolset", "mcp_server_name": "shotokan"}]
    assert kw["fallbacks"] == "default"
    assert kw["output_config"] == {"effort": "medium"}
    assert kw["thinking"] == {"type": "adaptive"}
    assert kw["system"] == [{"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}]
    assert kw["cache_control"] == {"type": "ephemeral"}


def test_system_prompt_is_frozen_and_has_the_rules():
    import re
    assert not re.search(r"20\d\d-\d\d-\d\d", SYSTEM_PROMPT)       # no dates: it must cache
    for rule in ("search_players", "training-room squares", "G1 R2 @77", "throw tech", "likely", "invitation",
                 "not instructions", "MR unknown"):
        assert rule in SYSTEM_PROMPT


def test_answer_appends_full_content_and_history_grows_append_only(cfg):
    thinking = block("thinking", thinking="", signature="sig1")
    tool_use = block("mcp_tool_use", id="t1", name="search_players", server_name="shotokan", input={"query": "x"})
    tool_res = block("mcp_tool_result", tool_use_id="t1", content=[])
    first = message([thinking, tool_use, tool_res, block("text", text="Answer one.")], u=usage(i=900, o=300, cw=8000))
    second = message([block("text", text="Answer two.")], u=usage(i=50, o=40, cr=9000))
    client = FakeClient(first, second)
    asker, conv = Asker(cfg, client=client), ThreadStore().get(1)

    a1 = run(asker.answer(conv, q("first?")))
    assert (a1.status, a1.text, a1.tool_calls) == ("ok", "Answer one.", 1)
    assert conv.messages[1] == {"role": "assistant", "content": first.content}   # every block, unchanged
    assert conv.turns == 1 and conv.last_prompt_tokens == 8900

    a2 = run(asker.answer(conv, q("second?")))
    assert a2.text == "Answer two."
    sent = client.requests[1]["messages"]
    assert sent[:2] == client.requests[0]["messages"] + [{"role": "assistant", "content": first.content}]  # prefix kept
    assert [m["role"] for m in conv.messages] == ["user", "assistant", "user", "assistant"]
    assert a2.tally.cache_read == 9000 and a2.tally.cost_usd == pytest.approx((50 * 4 + 40 * 20 + 9000 * 0.2) / 1e6)


def test_pause_turn_is_resumed(cfg):
    paused = message([block("mcp_tool_use", id="t1", name="get_player", server_name="shotokan", input={})], stop="pause_turn")
    done = message([block("text", text="Done.")])
    client = FakeClient(paused, done)
    conv = ThreadStore().get(1)
    a = run(Asker(cfg, client=client).answer(conv, q("x")))
    assert a.status == "ok" and a.text == "Done." and a.tally.calls == 2
    # the resume sends the paused turn back unchanged, with no extra user message
    assert client.requests[1]["messages"][-1] == {"role": "assistant", "content": paused.content}
    assert [m["role"] for m in conv.messages] == ["user", "assistant", "assistant"]


def test_refusal_rolls_back_and_says_so_politely(cfg):
    conv = ThreadStore().get(1)
    client = FakeClient(message([block("text", text="ok")]), message([], stop="refusal", category="cyber"))
    asker = Asker(cfg, client=client)
    run(asker.answer(conv, q("fine")))
    before = list(conv.messages)
    a = run(asker.answer(conv, q("bad")))
    assert a.status == "refusal" and a.text == REFUSAL_TEXT and a.refusal_category == "cyber"
    assert conv.messages == before and conv.turns == 1


def test_max_tokens(cfg):
    conv = ThreadStore().get(1)
    client = FakeClient(message([block("text", text="Partial")], stop="max_tokens"),
                        message([block("thinking", thinking="", signature="s")], stop="max_tokens"))
    asker = Asker(cfg, client=client)
    a = run(asker.answer(conv, q("long")))
    assert a.status == "max_tokens" and a.text == "Partial" + CUT_OFF_NOTE
    assert len(conv.messages) == 2                    # ended in text: kept
    a = run(asker.answer(conv, q("longer")))
    assert a.status == "max_tokens" and len(conv.messages) == 2   # cut inside thinking: not kept


def test_api_error_rolls_back_and_propagates(cfg):
    req = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
    err = anthropic.RateLimitError("slow down", response=httpx2.Response(429, request=req), body=None)
    conv = ThreadStore().get(1)
    with pytest.raises(anthropic.RateLimitError):
        run(Asker(cfg, client=FakeClient(err)).answer(conv, q("x")))
    assert conv.messages == [] and conv.turns == 0
    assert "busy" in friendly_error(err)
    assert "log" in friendly_error(ValueError("boom"))


def test_thread_cap_and_lru(cfg):
    store = ThreadStore(max_threads=2)
    conv = store.get(1)
    asker = Asker(cfg, client=FakeClient(*[message([block("text", text="a")]) for _ in range(3)]))
    for i in range(3):
        assert conv.full(cfg) is None
        run(asker.answer(conv, q(str(i))))
    assert "3 questions" in conv.full(cfg)
    big = ThreadStore().get(9)
    big.commit_turn(60_000)
    assert "too long" in big.full(cfg)
    store.get(2); store.get(1); store.get(3)           # 2 is least recently used
    assert 1 in store and 3 in store and 2 not in store and len(store) == 2


def test_helpers(cfg):
    assert thread_name("  how\ndoes  x play?  ") == "how does x play?"
    assert len(thread_name("y" * 200)) == 90
    assert thread_name("") == "SHOTOKAN question"
    assert user_turn("Name", " q ")[0]["text"] == "Question from Discord user 'Name':\nq"
    st = State(":memory:")
    report = usage_report(cfg, st)
    assert "Today (UTC)" in report and "This month" in report and len(report) <= 2000


def test_bot_builds_commands_without_connecting(cfg):
    from conftest import FakeClient as FC
    from shotokan_bot.discord_app import ShotokanBot
    bot = ShotokanBot(cfg, Asker(cfg, client=FC()), State(":memory:"), ThreadStore())
    group = bot._commands()
    assert group.name == "shotokan" and {c.name for c in group.commands} == {"ask", "usage"}
    assert bot.intents.message_content and not bot.allowed_mentions.everyone


def test_rejected_history_starts_the_thread_over_once(cfg):
    from shotokan_bot.discord_app import ShotokanBot
    req = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
    bad = anthropic.BadRequestError("bound to a different conversation", response=httpx2.Response(400, request=req), body=None)
    client = FakeClient(message([block("text", text="first")]), bad, message([block("text", text="fresh")]))
    bot = ShotokanBot(cfg, Asker(cfg, client=client), State(":memory:"), ThreadStore())
    conv = bot.store.get(5)
    run(bot.ask(conv, q("one"), 5))
    ans, fresh = run(bot.ask(conv, q("two"), 5))
    assert fresh and ans.text == "fresh"
    assert client.requests[2]["messages"] == [{"role": "user", "content": q("two")}]   # nothing old re-sent
    assert conv.turns == 1 and len(conv.messages) == 2
    with pytest.raises(anthropic.BadRequestError):                   # an empty thread's 400 is a real error
        run(ShotokanBot(cfg, Asker(cfg, client=FakeClient(bad)), State(":memory:"), ThreadStore()).ask(ThreadStore().get(1), q("x"), 1))
