"""Derived-table builders, run in this order by publish.py. Each module has build(con, cfg)."""
from . import player_set, set_summary, player_profile, player_character, player_archetype, extras, reference, observations, reports, manual

ORDER = [player_set, set_summary, player_profile, player_character, player_archetype, extras, reference, observations, reports, manual]
