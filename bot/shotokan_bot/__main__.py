"""python -m shotokan_bot: read the settings, open the state, connect to Discord."""
import logging
import sys

from .config import Config, ConfigError


def main():
    logging.basicConfig(level=logging.INFO, stream=sys.stdout, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpx2").setLevel(logging.WARNING)
    try:
        cfg = Config.from_env()
    except ConfigError as e:
        print(f"shotokan-bot: {e} (see bot/bot.env.example)", file=sys.stderr)
        return 2
    from .claude import Asker
    from .discord_app import ShotokanBot
    from .history import ThreadStore
    from .state import State

    state = State.in_dir(cfg.state_dir)
    bot = ShotokanBot(cfg, Asker(cfg), state, ThreadStore())
    if cfg.application_id:
        logging.getLogger("shotokan.bot").info(
            "invite: https://discord.com/oauth2/authorize?client_id=%s&scope=bot+applications.commands&permissions=309237713920",
            cfg.application_id)
    bot.run(cfg.discord_token, log_handler=None)   # logging is already set up above
    return 0


if __name__ == "__main__":
    sys.exit(main())
