"""One answer from Claude through the Messages API MCP connector.

Anthropic's servers call the SHOTOKAN MCP server (MCP_URL, bearer SHOTOKAN_MCP_TOKEN) themselves, so the tool loop runs
server-side: one streamed request usually returns the finished answer. `pause_turn` (the server-side loop hit its
iteration limit) is resumed by sending the paused content back unchanged. `fallbacks: "default"` lets the API re-run a
request a safety classifier declined on Anthropic's recommended fallback model; a refusal that survives that is shown as
a polite message. Caching: one explicit breakpoint on the frozen system prompt (the MCP tool list renders before it, so
both cache together) plus top-level automatic caching for the growing thread."""
import time
from dataclasses import dataclass, field

import anthropic

from .costs import Tally
from .prompt import SYSTEM_PROMPT

BETAS = ["mcp-client-2025-11-20", "server-side-fallback-2026-07-01"]
MCP_NAME = "shotokan"
MAX_RESUMES = 4               # pause_turn continuations per question

REFUSAL_TEXT = ("I can't help with that one. Try asking about a player, a set, a matchup or a stat in SHOTOKAN.")
CUT_OFF_NOTE = "\n\n*(The answer was cut off. Ask a narrower question for the rest.)*"
EMPTY_TEXT = "I couldn't put an answer together from the data. Try rephrasing, or give a CFN ID instead of a name."


@dataclass
class Answer:
    text: str
    status: str                       # ok / refusal / max_tokens
    stop_reason: str | None
    tally: Tally
    latency_s: float
    tool_calls: int = 0
    refusal_category: str | None = None
    models: list = field(default_factory=list)


class Asker:
    def __init__(self, cfg, client=None):
        self.cfg = cfg
        # The SDK reads ANTHROPIC_API_KEY from the environment and retries 429 / 5xx / 529 itself.
        self.client = client or anthropic.AsyncAnthropic(max_retries=3)

    def request(self, messages):
        """The keyword arguments for client.beta.messages.stream (no secrets other than the MCP token)."""
        c = self.cfg
        return dict(
            model=c.model,
            max_tokens=c.max_tokens,
            betas=BETAS,
            system=[{"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}],
            messages=messages,
            mcp_servers=[{"type": "url", "url": c.mcp_url, "name": MCP_NAME, "authorization_token": c.mcp_token}],
            tools=[{"type": "mcp_toolset", "mcp_server_name": MCP_NAME}],
            fallbacks="default",
            thinking={"type": "adaptive"},          # Claude Opus 5.5 always thinks; depth is set by effort
            output_config={"effort": c.effort},
            cache_control={"type": "ephemeral"},    # automatic breakpoint on the newest turn
        )

    async def _call(self, messages):
        async with self.client.beta.messages.stream(**self.request(messages)) as stream:
            return await stream.get_final_message()

    async def answer(self, conv, user_content):
        """Ask one question in a conversation. Appends the turn to `conv` when it is answered; rolls it back when the
        call fails (the exception propagates) or the request is refused."""
        t0 = time.monotonic()
        tally = Tally(default_model=self.cfg.model)
        mark = conv.mark()
        conv.add_user(user_content)
        msgs = []
        try:
            for _ in range(MAX_RESUMES + 1):
                msg = await self._call(conv.messages)
                tally.add(msg.usage, getattr(msg, "model", None))
                msgs.append(msg)
                if msg.stop_reason != "pause_turn":
                    break
                conv.add_assistant(msg.content)          # resume: send the paused turn back unchanged
        except BaseException:
            conv.rollback(mark)
            raise
        final = msgs[-1]
        latency = time.monotonic() - t0
        tool_calls = sum(1 for m in msgs for b in m.content if getattr(b, "type", None) == "mcp_tool_use")
        text = "\n\n".join(b.text.strip() for m in msgs for b in m.content
                           if getattr(b, "type", None) == "text" and (b.text or "").strip())
        stop = final.stop_reason

        def done(status, shown):
            return Answer(shown, status, stop, tally, latency, tool_calls,
                          getattr(getattr(final, "stop_details", None), "category", None), tally.models)

        if stop == "refusal":
            conv.rollback(mark)
            return done("refusal", REFUSAL_TEXT)
        if stop == "pause_turn":                         # still paused after MAX_RESUMES: give what we have, keep no turn
            conv.rollback(mark)
            return done("max_tokens", (text or EMPTY_TEXT) + CUT_OFF_NOTE)
        if stop == "max_tokens":
            last = final.content[-1] if final.content else None
            if getattr(last, "type", None) == "text":    # a clean (if short) answer: keep it in the thread
                conv.add_assistant(final.content)
                conv.commit_turn(_last_prompt(final))
            else:                                        # cut inside thinking or a tool call: don't keep a broken turn
                conv.rollback(mark)
            return done("max_tokens", (text or EMPTY_TEXT) + CUT_OFF_NOTE)
        conv.add_assistant(final.content)
        conv.commit_turn(_last_prompt(final))
        return done("ok", text or EMPTY_TEXT)


def _last_prompt(msg):
    """Prompt size of the last call (uncached + cache reads + cache writes): how long the thread has grown."""
    u = msg.usage
    return sum(int(getattr(u, k, 0) or 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
