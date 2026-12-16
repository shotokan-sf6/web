"""Who may ask, where: one server, its allowed channels (and threads under them), members with an allowed role."""


def check_access(cfg, *, guild_id, channel_id, parent_id=None, role_ids=()):
    """None when allowed, else a short reason for the log ('guild', 'channel', 'role').

    channel_id is where the message was sent; parent_id is the thread's parent channel when it was sent in a thread."""
    if guild_id != cfg.guild_id:
        return "guild"
    if channel_id not in cfg.channel_ids and parent_id not in cfg.channel_ids:
        return "channel"
    if cfg.role_ids and not cfg.role_ids.intersection(role_ids or ()):
        return "role"
    return None


def is_admin(cfg, user_id, guild_admin=False):
    """ADMIN_USER_IDS, or a member with the server's Administrator permission."""
    return user_id in cfg.admin_ids or bool(guild_admin)


def check_limits(cfg, state, user_id, admin=False):
    """None when the user may ask now, else the message to show them."""
    if cfg.monthly_budget_usd > 0 and state.spend("month")["cost_usd"] >= cfg.monthly_budget_usd:
        return "The SHOTOKAN bot has used this month's budget. It will answer again next month."
    if not admin and cfg.daily_limit > 0 and state.used_today(user_id) >= cfg.daily_limit:
        return f"You've used your {cfg.daily_limit} questions for today (resets at 00:00 UTC)."
    return None
