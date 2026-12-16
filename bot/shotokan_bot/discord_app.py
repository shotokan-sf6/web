"""The Discord side: `/shotokan ask`, @mentions, answers in threads, follow-ups, `/shotokan usage` for admins.

Where it answers: only in ALLOWED_GUILD_ID, in ALLOWED_CHANNEL_IDS and threads under them, to members with a role in
ALLOWED_ROLE_IDS (any member when that list is empty). A question starts a thread; any later message in a thread the bot
started is a follow-up with the thread's history (no mention needed; start a message with // to talk without the bot).
The bot never pings anyone (allowed_mentions none), so nothing Claude writes can mention @everyone or a user."""
import asyncio
import json
import logging
import os
import re
import time

import anthropic
import discord
from discord import app_commands

from .access import check_access, check_limits, is_admin
from .splitting import split_message

log = logging.getLogger("shotokan.bot")
PLACEHOLDER = "Looking that up in SHOTOKAN..."
RESTART_NOTE = "-# I don't have this thread's earlier messages any more (the bot restarted or the thread was reset), so this answer starts fresh.\n"
NOT_HERE = "The SHOTOKAN bot doesn't answer here."
HEARTBEAT_S = 30


def thread_name(question):
    name = " ".join((question or "").split())
    return (name[:87] + "...") if len(name) > 90 else (name or "SHOTOKAN question")


def user_turn(display_name, question):
    """The user turn sent to Claude. The name is Discord's (user-chosen), so it is labelled, not trusted."""
    return [{"type": "text", "text": f"Question from Discord user {display_name!r}:\n{question.strip()}"}]


def friendly_error(exc):
    if isinstance(exc, (anthropic.RateLimitError, anthropic.OverloadedError, anthropic.InternalServerError,
                        anthropic.APIConnectionError, anthropic.APITimeoutError)):
        return "Claude is busy or unreachable right now. Try again in a minute (this one didn't count toward your limit)."
    return "Something went wrong answering that (it didn't count toward your limit). An admin can check the bot's log."


def error_detail(exc):
    """For the log: the error class, status and the API's message (never request headers or tokens)."""
    d = {"error": type(exc).__name__}
    if isinstance(exc, anthropic.APIStatusError):
        d.update(status=exc.status_code, type=getattr(exc, "type", None), request_id=getattr(exc, "request_id", None),
                 message=str(getattr(exc, "message", ""))[:300])
    return d


class ShotokanBot(discord.Client):
    def __init__(self, cfg, asker, state, store):
        intents = discord.Intents.default()
        intents.message_content = True        # privileged: turn on "Message Content Intent" in the Developer Portal
        super().__init__(intents=intents, allowed_mentions=discord.AllowedMentions.none())
        self.cfg, self.asker, self.state, self.store = cfg, asker, state, store
        self.sem = asyncio.Semaphore(cfg.max_concurrent)
        self.tree = app_commands.CommandTree(self)
        self._heartbeat = None

    # ---- setup --------------------------------------------------------------------------------------------------
    async def setup_hook(self):
        guild = discord.Object(id=self.cfg.guild_id)
        self.tree.add_command(self._commands(), guild=guild)
        await self.tree.sync(guild=guild)      # guild commands appear at once (global ones take up to an hour)
        self._heartbeat = asyncio.create_task(self._beat())

    async def on_ready(self):
        log.info("connected as %s (id %s); guild %s, %d channel(s), %d role(s), model %s, effort %s",
                 self.user, self.user.id, self.cfg.guild_id, len(self.cfg.channel_ids), len(self.cfg.role_ids),
                 self.cfg.model, self.cfg.effort)

    async def _beat(self):
        """Touch STATE_DIR/heartbeat while connected (the image's HEALTHCHECK reads its age)."""
        path = os.path.join(self.cfg.state_dir, "heartbeat")
        while not self.is_closed():
            if self.is_ready():
                try:
                    with open(path, "w") as f:
                        f.write(str(int(time.time())))
                except OSError as e:
                    log.warning("heartbeat not written: %s", e)
            await asyncio.sleep(HEARTBEAT_S)

    def _commands(self):
        group = app_commands.Group(name="shotokan", description="Ask about SHOTOKAN's reviewed SF6 sets", guild_only=True)

        @group.command(name="ask", description="Ask a question about SHOTOKAN data (answers in a thread)")
        @app_commands.describe(question="For example: how does .shog play Cammy on oki?")
        async def ask(interaction: discord.Interaction, question: app_commands.Range[str, 1, 1500]):
            await self.on_ask(interaction, question)

        @group.command(name="usage", description="Admins: today's and this month's questions and estimated spend")
        async def usage(interaction: discord.Interaction):
            await self.on_usage(interaction)

        return group

    # ---- helpers ------------------------------------------------------------------------------------------------
    def _where(self, channel):
        """(channel_id, parent_id) for access checks."""
        if isinstance(channel, discord.Thread):
            return channel.id, channel.parent_id
        return getattr(channel, "id", None), None

    def _allowed(self, guild_id, channel, member):
        cid, parent = self._where(channel)
        return check_access(self.cfg, guild_id=guild_id, channel_id=cid, parent_id=parent,
                            role_ids=[r.id for r in getattr(member, "roles", [])])

    def _admin(self, member):
        perms = getattr(member, "guild_permissions", None)
        return is_admin(self.cfg, member.id, bool(perms and perms.administrator))

    # ---- /shotokan ask ------------------------------------------------------------------------------------------
    async def on_ask(self, interaction, question):
        user, channel = interaction.user, interaction.channel
        denied = self._allowed(interaction.guild_id, channel, user)
        if denied:
            log.info(json.dumps({"event": "denied", "via": "slash", "user_id": user.id, "reason": denied}))
            return await interaction.response.send_message(NOT_HERE, ephemeral=True)
        admin = self._admin(user)
        limited = check_limits(self.cfg, self.state, user.id, admin)
        if limited:
            return await interaction.response.send_message(limited, ephemeral=True)
        echo = f"**{user.display_name}** asked: {question}"[:2000]
        if isinstance(channel, discord.Thread):
            await interaction.response.send_message(echo)
            thread = channel
        else:
            await interaction.response.send_message(echo)
            starter = await interaction.original_response()
            try:
                thread = await starter.create_thread(name=thread_name(question), auto_archive_duration=1440)
            except discord.HTTPException as e:
                log.warning("thread not created: %s", e)
                return await interaction.followup.send("I couldn't start a thread here (I need Create Public Threads "
                                                       "and Send Messages in Threads).", ephemeral=True)
        await self.answer_in_thread(thread, user, question, admin)

    # ---- @mentions and follow-ups -------------------------------------------------------------------------------
    async def on_message(self, message):
        if message.author.bot or message.guild is None:
            return
        if message.type not in (discord.MessageType.default, discord.MessageType.reply):
            return
        channel = message.channel
        mentioned = self.user is not None and self.user in message.mentions
        in_thread = isinstance(channel, discord.Thread)
        ours = in_thread and (channel.id in self.store or channel.owner_id == self.user.id)
        if not (mentioned or ours):
            return
        text = re.sub(rf"<@!?{self.user.id}>", "", message.content or "").strip()
        if text.startswith("//"):
            return
        if self._allowed(message.guild.id, channel, message.author):
            return                                          # not here or not for this member: stay quiet
        if not text:
            return await message.reply("Ask me something about SHOTOKAN's reviewed sets, or use `/shotokan ask`.",
                                       mention_author=False)
        admin = self._admin(message.author)
        limited = check_limits(self.cfg, self.state, message.author.id, admin)
        if limited:
            return await message.reply(limited, mention_author=False)
        if in_thread:
            thread = channel
        else:
            try:
                thread = await message.create_thread(name=thread_name(text), auto_archive_duration=1440)
            except discord.HTTPException as e:
                log.warning("thread not created: %s", e)
                return await message.reply("I couldn't start a thread here (I need Create Public Threads and Send "
                                           "Messages in Threads).", mention_author=False)
        await self.answer_in_thread(thread, message.author, text, admin)

    # ---- the answer ---------------------------------------------------------------------------------------------
    async def answer_in_thread(self, thread, user, question, admin=False):
        restarted = thread.id not in self.store and thread.owner_id == getattr(self.user, "id", None) \
            and thread.message_count and thread.message_count > 2
        conv = self.store.get(thread.id)
        if (full := conv.full(self.cfg)):
            return await thread.send(full)
        async with conv.lock:                               # one question at a time per thread: history stays in order
            if (full := conv.full(self.cfg)):
                return await thread.send(full)
            row = self.state.start(user.id, channel_id=thread.parent_id, thread_id=thread.id, question=question)
            placeholder = await thread.send(PLACEHOLDER)
            t0 = time.monotonic()
            try:
                async with self.sem:
                    async with thread.typing():
                        ans, restarted_now = await self.ask(conv, user_turn(user.display_name, question), thread.id)
                        restarted = restarted or restarted_now
            except Exception as e:                          # API or network failure: doesn't count toward the limit
                latency = round(time.monotonic() - t0, 2)
                self.state.finish(row, "error", latency_s=latency, stop_reason=type(e).__name__)
                log.error(json.dumps({"event": "question", "status": "error", "user_id": user.id, "thread_id": thread.id,
                                      "latency_s": latency, **error_detail(e)}))
                return await placeholder.edit(content=friendly_error(e))
            self.state.finish(row, ans.status, ans.tally, round(ans.latency_s, 2), ans.stop_reason, ans.tool_calls)
            t = ans.tally
            log.info(json.dumps({"event": "question", "status": ans.status, "user_id": user.id, "thread_id": thread.id,
                                 "models": t.models, "calls": t.calls, "tool_calls": ans.tool_calls,
                                 "input_tokens": t.input_tokens, "output_tokens": t.output_tokens,
                                 "cache_read": t.cache_read, "cache_write": t.cache_write,
                                 "cost_usd": round(t.cost_usd, 4), "latency_s": round(ans.latency_s, 2),
                                 "stop_reason": ans.stop_reason, "refusal_category": ans.refusal_category}))
            body = (RESTART_NOTE if restarted else "") + ans.text
            if not admin and self.cfg.daily_limit > 0:
                left = max(0, self.cfg.daily_limit - self.state.used_today(user.id))
                body += f"\n-# {left} of {self.cfg.daily_limit} questions left today"
            chunks = split_message(body) or ["(no answer)"]
            await placeholder.edit(content=chunks[0])
            for chunk in chunks[1:]:
                await thread.send(chunk)

    async def ask(self, conv, turn, thread_id):
        """(answer, started_fresh). If the API rejects a thread's history (a 400, for example after a site deploy
        changed the MCP tool list), the thread starts over once with no history instead of failing every follow-up."""
        try:
            return await self.asker.answer(conv, turn), False
        except anthropic.BadRequestError as e:
            if not conv.messages:
                raise
            log.warning(json.dumps({"event": "history_reset", "thread_id": thread_id, **error_detail(e)}))
            conv.reset()
            return await self.asker.answer(conv, turn), True

    # ---- /shotokan usage ----------------------------------------------------------------------------------------
    async def on_usage(self, interaction):
        if interaction.guild_id != self.cfg.guild_id or not self._admin(interaction.user):
            return await interaction.response.send_message("Admins only.", ephemeral=True)
        await interaction.response.send_message(usage_report(self.cfg, self.state), ephemeral=True)


def usage_report(cfg, state):
    def line(s):
        return (f"**{s['period']}**: {s['n']} question(s) from {s['users']} user(s), **${s['cost_usd']:.2f}** estimated; "
                f"{s['input_tokens']:,} in / {s['output_tokens']:,} out / {s['cache_read']:,} cache read / "
                f"{s['cache_write']:,} cache write tokens; {s['errors'] or 0} error(s), {s['refusals'] or 0} refusal(s)"
                + (f"; avg {s['latency_s']:.0f} s" if s["latency_s"] else ""))
    day, month = state.spend("day"), state.spend("month")
    out = ["Today (UTC): " + line(day), "This month: " + line(month)]
    if cfg.monthly_budget_usd > 0:
        out.append(f"Monthly budget: ${cfg.monthly_budget_usd:.2f} ({100 * month['cost_usd'] / cfg.monthly_budget_usd:.0f}% used)")
    top = state.top_users("day")
    if top:
        out.append("Top today: " + ", ".join(f"<@{u['user_id']}> {u['n']} (${u['cost_usd']:.2f})" for u in top))
    out.append(f"-# Model {cfg.model}, effort {cfg.effort}, daily limit {cfg.daily_limit}. Estimates; the Console is the bill.")
    return "\n".join(out)[:2000]
