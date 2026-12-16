"""Conversation history per Discord thread, in memory (lost on restart).

Append-only: a question is appended as a user turn, the full response content (thinking, MCP tool calls and results,
text) as the assistant turn, and nothing earlier is ever edited or dropped. That keeps the prompt cache warm, and Claude
Opus 5.5 checks that the history before each thinking block is unchanged, so trimming old turns would break the thread.
A thread is capped instead: after MAX_THREAD_TURNS questions, or once a request reads MAX_THREAD_INPUT_TOKENS, it takes
no more questions and the user starts a new one. The only removal is rolling back the turn being asked when it failed
or was refused: that turn was never answered, so nothing later depends on it."""
import asyncio
from collections import OrderedDict


class Conversation:
    def __init__(self):
        self.messages = []
        self.turns = 0
        self.last_prompt_tokens = 0
        self.lock = asyncio.Lock()

    def full(self, cfg):
        """The message to show when this thread takes no more questions, else None."""
        if self.turns >= cfg.max_thread_turns:
            return f"This thread has reached {cfg.max_thread_turns} questions. Start a new one with `/shotokan ask`."
        if self.last_prompt_tokens >= cfg.max_thread_input_tokens:
            return "This thread has grown too long to continue. Start a new one with `/shotokan ask`."
        return None

    def mark(self):
        return len(self.messages)

    def add_user(self, content):
        self.messages.append({"role": "user", "content": content})

    def add_assistant(self, content):
        """content: the response's content blocks, passed back unchanged."""
        self.messages.append({"role": "assistant", "content": content})

    def rollback(self, mark):
        """Drop the unanswered turn started at `mark` (failed or refused)."""
        del self.messages[mark:]

    def reset(self):
        """Start the thread over with no history (when the API rejects the old one, e.g. after the MCP tool list
        changed with a site deploy). Not an edit: nothing from the old conversation is sent again."""
        self.messages, self.turns, self.last_prompt_tokens = [], 0, 0

    def commit_turn(self, prompt_tokens):
        self.turns += 1
        self.last_prompt_tokens = prompt_tokens


class ThreadStore:
    """Conversations by thread ID, at most `max_threads` (the least recently used thread is forgotten first)."""

    def __init__(self, max_threads=200):
        self.max_threads = max_threads
        self._convs = OrderedDict()

    def __contains__(self, thread_id):
        return thread_id in self._convs

    def __len__(self):
        return len(self._convs)

    def get(self, thread_id):
        conv = self._convs.get(thread_id)
        if conv is None:
            conv = self._convs[thread_id] = Conversation()
            while len(self._convs) > self.max_threads:
                self._convs.popitem(last=False)
        else:
            self._convs.move_to_end(thread_id)
        return conv
