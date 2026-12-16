# SHOTOKAN Discord bot (docs/discord-bot.md): answers questions in Discord with Claude reading the site's MCP server.
# build:  docker build -f docker/bot.Dockerfile -t shotokan-bot .
# run:    docker run -d --name shotokan-bot --restart unless-stopped --env-file bot.env -v <state dir>:/data shotokan-bot

FROM python:3.12-slim
ARG VERSION=dev
LABEL org.opencontainers.image.title="SHOTOKAN Discord bot" \
      org.opencontainers.image.source="https://github.com/shotokan-sf6/web" \
      org.opencontainers.image.version="${VERSION}"
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 STATE_DIR=/data
WORKDIR /app
COPY bot/requirements.txt bot/requirements.txt
RUN pip install --no-cache-dir -r bot/requirements.txt
COPY bot/shotokan_bot shotokan_bot
RUN useradd --system --uid 10002 --home /app shotokanbot && mkdir -p /data && chown shotokanbot /data
USER shotokanbot
VOLUME /data
# Healthy while the bot touches $STATE_DIR/heartbeat (every 30 s when connected to Discord).
HEALTHCHECK --interval=60s --timeout=5s --start-period=60s \
  CMD python -c "import os,sys,time;p=os.path.join(os.environ.get('STATE_DIR','/data'),'heartbeat');sys.exit(0 if os.path.exists(p) and time.time()-os.path.getmtime(p)<180 else 1)"
CMD ["python", "-m", "shotokan_bot"]
