# Discord bot (`bot/`)

Added 2026-12-15. A Discord bot that answers questions about SHOTOKAN data in shog's server ("how does X play Cammy on oki?", "what beat .shog in the last set against Y?"). It is a second container, `shotokan-bot`, next to `shotokan` on the EC2 box.

- **It holds no data and runs no queries.** Each question goes to Claude (Anthropic Messages API, shog's API credits) with the **MCP connector**: Anthropic's servers call the site's public MCP server (`https://shotokan.hogberg.dev/mcp`) with the bot's own bearer token, run the tool loop server-side and return the finished answer. Answers therefore always match the site and the MCP tools ([mcp.md](mcp.md)).
- **Invite-only data, invite-only server.** It answers only in one server, in the channels listed (and threads under them), to members with an allowed role. The system prompt tells Claude the data is shared by invitation and not to encourage reposting.
- **Model:** `claude-opus-5-5`, adaptive thinking (always on for this model), effort `medium` by default, server-side refusal fallback (`fallbacks: "default"`).

```
Discord member ─/shotokan ask or @bot─► shotokan-bot (EC2, Docker) ──Messages API + MCP connector──► Anthropic
                                          │  access check, daily limit,                         │ calls the tools
                                          │  thread history, usage log                          ▼
                                          ▼                                  https://shotokan.hogberg.dev/mcp
                                   /srv/shotokan/bot/state/bot.sqlite         (bearer token "discord-bot", read-only)
```

## Using it
- `/shotokan ask question:<text>` posts the question, opens a thread on it and answers there. Used inside a thread, it asks in that thread.
- `@SHOTOKAN <question>` in an allowed channel does the same (the thread starts from the message).
- **Follow-ups:** any later message in a thread the bot started is a follow-up, with the thread's history; no mention needed. Start a message with `//` to talk in the thread without the bot answering.
- Each thread takes up to `MAX_THREAD_TURNS` questions (10) or until it gets too long (`MAX_THREAD_INPUT_TOKENS`, 200,000 read in one request); then the bot asks for a new `/shotokan ask`. History lives in memory: after a restart the bot answers follow-ups in old threads fresh and says so.
- Each user gets `DAILY_LIMIT` questions (20) per UTC day (00:00 UTC is 17:00 in Arizona). Failed calls don't count; refusals do. Admins (`ADMIN_USER_IDS`, or members with the server's Administrator permission) have no daily limit.
- `/shotokan usage` (admins, only they see the reply): today's and this month's questions, users, tokens, cache reads and writes, estimated spend, errors and refusals, the top users today.
- Replies are split at 2,000 characters on paragraph breaks; a "Looking that up in SHOTOKAN..." placeholder and the typing indicator show while Claude works. The bot never pings anyone (allowed mentions are off).

## How it is built
| File | What |
|---|---|
| `bot/shotokan_bot/config.py` | settings from the environment (secrets kept out of `repr`) |
| `bot/shotokan_bot/access.py` | server / channel / role check, admin check, daily limit and monthly budget |
| `bot/shotokan_bot/claude.py` | the Messages API call (streamed, `get_final_message`), `pause_turn` resume, refusal and `max_tokens` handling |
| `bot/shotokan_bot/prompt.py` | the system prompt: what SHOTOKAN is, how to use the tools, the review wording rules, tone, Discord format |
| `bot/shotokan_bot/history.py` | per-thread history, append-only, capped, least-recently-used threads forgotten past 200 |
| `bot/shotokan_bot/state.py` | `bot.sqlite`: one row per question (limits, budget, usage log) |
| `bot/shotokan_bot/splitting.py` | 2,000-character message splitting (code blocks closed and reopened) |
| `bot/shotokan_bot/discord_app.py` | discord.py client: slash commands (synced to the one server), mentions, threads, heartbeat |
| `docker/bot.Dockerfile` | the image (Python 3.12 slim, non-root, healthcheck on the heartbeat file) |
| `bot/tests/` | unit tests with a fake Anthropic client and a mock HTTP transport: no API calls, no spend |

The request: `client.beta.messages.stream(...)` with betas `mcp-client-2025-11-20` and `server-side-fallback-2026-07-01`, `mcp_servers=[{"type": "url", "url": MCP_URL, "name": "shotokan", "authorization_token": ...}]`, `tools=[{"type": "mcp_toolset", "mcp_server_name": "shotokan"}]`, `fallbacks="default"`, `thinking={"type": "adaptive"}`, `output_config={"effort": EFFORT}`, `max_tokens=16000`.

- **Stop reasons.** `refusal`: a polite "can't help with that" and the turn is dropped from the thread. `max_tokens`: the answer is shown with a "cut off" note (kept in the thread only if it ended in text). `pause_turn` (the server-side tool loop hit its limit): the paused content is sent back unchanged, up to 4 times.
- **History is append-only.** Each question is a user turn; the assistant turn is the response's full content (thinking blocks, MCP tool calls and results, text), passed back unchanged. Nothing earlier is ever edited or trimmed: that keeps the prompt cache warm, and Claude Opus 5.5 checks that the history before each thinking block hasn't changed. That is why a thread is capped instead of trimmed. If the API still rejects a thread's history (for example after a site deploy changed the MCP tool list), the thread starts over once with no history.
- **Prompt caching.** The system prompt is frozen text (no dates or names) with a cache breakpoint; the MCP tool list renders before it, so both cache together across every user and thread. Top-level automatic caching covers the growing thread. Cache reads cost $0.20 per million tokens against $4 uncached.
- **Errors.** The SDK retries 429 / 5xx / 529 (3 retries). A call that still fails shows "busy or unreachable" or "something went wrong", doesn't count toward the limit and is logged with the error type, status and request ID.
- **Prompt injection.** Player names and set text come from Buckler and reviews, and Discord display names are user-chosen: the system prompt treats tool results and user messages as data, the user turn labels the display name, and the MCP tools are read-only.

## Discord application settings (Developer Portal)
The application exists and is in the server. Check these:
1. **Bot** page: **Message Content Intent** on (needed to read follow-ups in threads, which don't mention the bot). Server Members and Presence intents: off (not needed). **Public Bot**: off, so only shog can add it to servers.
2. **Installation / OAuth2**: scopes `bot` and `applications.commands`. Bot permissions: View Channels, Send Messages, Send Messages in Threads, Create Public Threads, Read Message History (permissions integer `309237713920`). If the bot was invited without `applications.commands` or these permissions, re-invite it with this link (it updates the existing install):
   `https://discord.com/oauth2/authorize?client_id=<application id>&scope=bot+applications.commands&permissions=309237713920`
3. In the server, give the bot's role access to the allowed channels (and "Create Public Threads" there if the channel overrides it).
4. IDs for `bot.env`: Discord settings, Advanced, **Developer Mode** on; then right-click the server, a channel, a role or a user and **Copy ID**. These are not secrets.

## Configuration (`/srv/shotokan/bot/bot.env`)
Template: [`bot/bot.env.example`](../bot/bot.env.example). The real file lives only on the server, owned by `shotokan`, mode 600; never in git (`*.env` is in `.gitignore`).

| Setting | Secret | Default | What |
|---|---|---|---|
| `DISCORD_TOKEN` | yes | | Bot token (Developer Portal, Bot, Reset Token) |
| `ANTHROPIC_API_KEY` | yes | | API key from the Claude Console (a key just for the bot, so it can be revoked alone) |
| `SHOTOKAN_MCP_TOKEN` | yes | | An `shk_` token made for the bot (`mcp_token.py add "discord-bot"`) |
| `ALLOWED_GUILD_ID` | no | | The one server it answers in |
| `ALLOWED_CHANNEL_IDS` | no | | Comma list of channels (threads under them are included) |
| `ALLOWED_ROLE_IDS` | no | empty | Comma list of roles allowed to ask; empty = anyone in the allowed channels |
| `ADMIN_USER_IDS` | no | empty | May run `/shotokan usage`; no daily limit |
| `DISCORD_APPLICATION_ID` | no | | Only used to print the invite link at startup |
| `MCP_URL` | no | `https://shotokan.hogberg.dev/mcp` | The site's MCP endpoint (exact path, no trailing slash; nginx matches `location = /mcp`) |
| `MODEL` | no | `claude-opus-5-5` | |
| `EFFORT` | no | `medium` | `low` / `medium` / `high` / `xhigh` / `max` (Opus 5.5's own default is medium; set explicitly) |
| `MAX_TOKENS` | no | `16000` | Per call, thinking included |
| `DAILY_LIMIT` | no | `20` | Questions per user per UTC day; 0 = none |
| `MONTHLY_BUDGET_USD` | no | `0` | Stop answering for the month once the estimated spend reaches this (admins too); 0 = no cap |
| `MAX_THREAD_TURNS` / `MAX_THREAD_INPUT_TOKENS` | no | `10` / `200000` | Thread caps |
| `MAX_CONCURRENT` | no | `2` | Claude calls at once |

A missing or malformed setting stops the bot at start with the setting's name (never its value).

## Deploy (EC2)
The code must be pushed to the web repo first; the server builds from its checkout at `/srv/shotokan/src`. Run as the admin user on the box.

**One time: folders, the bot's MCP token, the env file.**
```bash
sudo install -d -m 750 -o shotokan -g shotokan /srv/shotokan/bot
sudo install -d -m 700 -o shotokan -g shotokan /srv/shotokan/bot/state
# an MCP token for the bot (printed ONCE: paste it into bot.env as SHOTOKAN_MCP_TOKEN)
sudo -u shotokan python3 /srv/shotokan/src/deploy/mcp_token.py add "discord-bot" --days 365
# the env file: copy the template, lock it down, then fill it in with an editor (keeps secrets out of shell history)
sudo -u shotokan git -C /srv/shotokan/src pull --ff-only
sudo install -m 600 -o shotokan -g shotokan /srv/shotokan/src/bot/bot.env.example /srv/shotokan/bot/bot.env
sudo -u shotokan nano /srv/shotokan/bot/bot.env
```

**Build and run (also every update).**
```bash
sudo -u shotokan git -C /srv/shotokan/src pull --ff-only
cd /srv/shotokan/src && sudo docker build -q -f docker/bot.Dockerfile -t shotokan-bot:latest .
sudo docker rm -f shotokan-bot 2>/dev/null
sudo docker run -d --name shotokan-bot --restart unless-stopped \
  --env-file /srv/shotokan/bot/bot.env \
  --user "$(id -u shotokan):$(id -g shotokan)" \
  -v /srv/shotokan/bot/state:/data \
  --memory 512m \
  shotokan-bot:latest
sudo docker logs --tail 50 shotokan-bot        # expect "connected as ..." and no errors
sudo docker ps --filter name=shotokan-bot      # STATUS shows (healthy) after about a minute
```
- `--user` runs it as `shotokan`, so the state folder stays owned by `shotokan`. The bot needs outbound HTTPS only (Discord and the Anthropic API); it publishes no port.
- Changing `bot.env` needs a restart: `sudo docker restart shotokan-bot`. A site publish or a `shotokan` container rebuild needs nothing on the bot side.
- Stop it: `sudo docker stop shotokan-bot` (it stays stopped until started; `--restart unless-stopped`).

## What the MCP server needs
Anthropic's servers, not the EC2 box, call `/mcp`. Checked in the repo (2026-12-15):
- **Auth:** the connector sends `authorization_token` as `Authorization: Bearer <token>`, the format `api/app/mcp_auth.py` checks. Nothing to change; the bot just needs its own token in `tokens.json`.
- **nginx:** `location = /mcp` has `auth_basic off` and no IP allow/deny list in `deploy/nginx.conf.example`. If the live `/etc/nginx/nginx.conf` or the EC2 **security group** limits port 443 to certain addresses, Anthropic's servers can't reach it: 443 must be open to the internet (or to Anthropic's published outbound IP ranges, from the Claude docs). The URL must be exactly `/mcp`.
- **Transport:** Streamable HTTP, stateless, JSON responses, DNS-rebinding (Host) check off (`api/app/mcp_server.py`): fine for the connector.
- **Check from anywhere:** `curl -s -o /dev/null -w '%{http_code}\n' -X POST https://shotokan.hogberg.dev/mcp` should print `401`. After the first question, `sudo docker logs shotokan | grep discord-bot` shows the bot's tool calls (`user=discord-bot`).

## Logs and usage
- Every question is one JSON line in `docker logs shotokan-bot`: `user_id`, `thread_id`, status, models, calls, MCP tool calls, input / output tokens, cache read / write, estimated cost, latency, stop reason, refusal category. Errors add the error type, HTTP status and request ID. Tokens and keys are never logged.
- The same numbers, plus the question's first 500 characters, are rows in `/srv/shotokan/bot/state/bot.sqlite` (table `questions`), read by `/shotokan usage`. Query it on the server: `sudo sqlite3 /srv/shotokan/bot/state/bot.sqlite "select day, count(*), round(sum(cost_usd),2) from questions group by day order by day desc limit 14"`.
- `heartbeat` in the state folder is touched every 30 s while connected (the healthcheck).

## Cost
Prices for `claude-opus-5-5` per million tokens: $4 input, $20 output (thinking counts as output), $0.20 cache reads, $5 cache writes (5-minute TTL). The bot's estimate uses these; the Claude Console's usage page is the bill.
- The fixed part of every request is the MCP tool list (50 tools, roughly 7-10k tokens) plus the system prompt (about 1k). It is cached: the first question after 5 quiet minutes writes it (about $0.05), later ones read it (well under a cent).
- Then the tool results the answer needed, read as input (a few thousand tokens a tool), and the thinking and answer as output (typically 1-3k tokens at `medium`).
- Expect roughly **$0.05-0.25 a question**, more for questions that pull many sets or compare many players, and follow-ups in a long thread (the history is re-read, mostly from cache). 20 questions a user a day caps one user at a few dollars a day. Check `/shotokan usage` after the first day and set `MONTHLY_BUDGET_USD` (and a spend limit in the Claude Console) to taste.
- Lowering `EFFORT` to `low` cuts thinking (output) cost; `high` thinks more. Changing it resets the cache once.

## Revoking access
- **The bot's MCP token** (cuts its data access at once, no restart): `sudo -u shotokan python3 /srv/shotokan/src/deploy/mcp_token.py revoke discord-bot`. The bot keeps running, but its questions fail or come back saying the data can't be reached (unclear which until tried; both are logged). To renew (or when it expires after 365 days): `add "discord-bot-2" --days 365`, put the new token in `bot.env`, `sudo docker restart shotokan-bot`, then revoke the old one.
- **The Anthropic key:** delete it in the Claude Console (API keys); make a new one for `bot.env`.
- **The Discord token:** Developer Portal, Bot, Reset Token (the old one stops working), then update `bot.env` and restart.
- **Everything at once:** `sudo docker rm -f shotokan-bot`, then revoke the three above.

## Tests
```
pip install -r bot/requirements-dev.txt
python -m pytest -q bot/tests                      # splitting, settings, access, limits, costs, history, the API call
docker build -f docker/bot.Dockerfile -t shotokan-bot .
```
The tests never call the API or Discord: the Anthropic client is a fake, and one test runs the real SDK against a mock HTTP transport to check the request it sends (beta headers, MCP, fallback, effort, caching) and that a follow-up re-sends the first exchange unchanged. CI runs both (`.github/workflows/docker.yml`).
