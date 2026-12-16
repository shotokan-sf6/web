"""The real anthropic SDK against a mock HTTP transport (no network, no spend): it accepts the request the bot builds,
sends the beta headers and the MCP / fallback / effort fields, and the response content passed back on a follow-up
serializes as the API expects (thinking signature and MCP blocks intact)."""
import asyncio
import json

import anthropic
import httpx2
from conftest import q_text

from shotokan_bot.claude import Asker
from shotokan_bot.history import ThreadStore


def sse(*events):
    return "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events).encode()


def reply(text, n):
    return sse(
        {"type": "message_start", "message": {"id": f"msg_{n}", "type": "message", "role": "assistant", "model": "claude-opus-5-5",
                                              "content": [], "stop_reason": None, "stop_sequence": None,
                                              "usage": {"input_tokens": 12, "output_tokens": 1,
                                                        "cache_read_input_tokens": 3000, "cache_creation_input_tokens": 0}}},
        {"type": "content_block_start", "index": 0, "content_block": {"type": "thinking", "thinking": "", "signature": ""}},
        {"type": "content_block_delta", "index": 0, "delta": {"type": "signature_delta", "signature": f"sig{n}"}},
        {"type": "content_block_stop", "index": 0},
        {"type": "content_block_start", "index": 1, "content_block": {"type": "mcp_tool_use", "id": f"mcptoolu_{n}",
                                                                      "name": "search_players", "server_name": "shotokan", "input": {}}},
        {"type": "content_block_delta", "index": 1, "delta": {"type": "input_json_delta", "partial_json": "{\"query\": \"shog\"}"}},
        {"type": "content_block_stop", "index": 1},
        {"type": "content_block_start", "index": 2, "content_block": {"type": "mcp_tool_result", "tool_use_id": f"mcptoolu_{n}",
                                                                      "is_error": False, "content": [{"type": "text", "text": "[]"}]}},
        {"type": "content_block_stop", "index": 2},
        {"type": "content_block_start", "index": 3, "content_block": {"type": "text", "text": ""}},
        {"type": "content_block_delta", "index": 3, "delta": {"type": "text_delta", "text": text}},
        {"type": "content_block_stop", "index": 3},
        {"type": "message_delta", "delta": {"stop_reason": "end_turn", "stop_sequence": None}, "usage": {"output_tokens": 40}},
        {"type": "message_stop"},
    )


def test_sdk_accepts_request_and_round_trips_history(cfg):
    seen = []

    def handler(request):
        seen.append((dict(request.headers), json.loads(request.content)))
        return httpx2.Response(200, headers={"content-type": "text/event-stream"}, content=reply(f"Answer {len(seen)}", len(seen)))

    client = anthropic.AsyncAnthropic(api_key="test-key", max_retries=0,
                                      http_client=anthropic.DefaultAsyncHttpxClient(transport=httpx2.MockTransport(handler)))
    asker, conv = Asker(cfg, client=client), ThreadStore().get(1)

    a1 = asyncio.run(asker.answer(conv, q_text("who is shog?")))
    a2 = asyncio.run(asker.answer(conv, q_text("and their main?")))
    assert (a1.text, a2.text, a1.tool_calls) == ("Answer 1", "Answer 2", 1)
    assert a1.tally.cache_read == 3000 and a1.tally.output_tokens == 40

    headers, body = seen[0]
    assert set(headers["anthropic-beta"].split(",")) == {"mcp-client-2025-11-20", "server-side-fallback-2026-07-01"}
    assert body["fallbacks"] == "default" and body["output_config"] == {"effort": "medium"}
    assert body["mcp_servers"][0]["authorization_token"] == "shk_secret" and body["stream"] is True
    assert body["tools"] == [{"type": "mcp_toolset", "mcp_server_name": "shotokan"}]
    assert body["system"][0]["cache_control"] == {"type": "ephemeral"} and body["cache_control"] == {"type": "ephemeral"}

    # the follow-up re-sends the first exchange byte for byte: thinking signature and MCP blocks intact
    _, body2 = seen[1]
    assert body2["messages"][0] == body["messages"][0]
    prev = body2["messages"][1]
    assert prev["role"] == "assistant"
    types = [b["type"] for b in prev["content"]]
    assert types == ["thinking", "mcp_tool_use", "mcp_tool_result", "text"]
    assert prev["content"][0]["signature"] == "sig1"
    assert prev["content"][1]["input"] == {"query": "shog"}
