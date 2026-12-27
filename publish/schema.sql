-- SHOTOKAN Web snapshot schema. Source tables are copied from sf6.db (see copy_source in publish.py);
-- this file defines the derived tables. Version lives in snapshot_meta.schema_version.

CREATE TABLE snapshot_meta (key TEXT PRIMARY KEY, value TEXT);

CREATE TABLE player_set (            -- one row per player per set: the base for every player view
  set_key TEXT, player_id INTEGER, opp_id INTEGER, played_date TEXT, context TEXT, format TEXT, review TEXT,
  character TEXT, opp_character TEXT, games_won INTEGER, games_lost INTEGER, won INTEGER,
  mr INTEGER, league TEXT, band TEXT, band_label TEXT, weight REAL,
  archetype TEXT, lean TEXT, read_confidence TEXT, opp_archetype TEXT,
  lost_game1 INTEGER, is_deviation INTEGER,
  PRIMARY KEY (set_key, player_id));

CREATE TABLE player_profile (
  player_id INTEGER PRIMARY KEY, name TEXT, cfn_id TEXT, region TEXT, characters TEXT,
  sets INTEGER, sets_won INTEGER, games_won INTEGER, games_lost INTEGER, first_date TEXT, last_date TEXT,
  latest_mr INTEGER, latest_league TEXT, latest_band TEXT, latest_band_label TEXT,
  reviews_json TEXT,                -- {"Quick": n, "Full": n, "Tournament": n}
  archetype TEXT, archetype_n INTEGER, lean TEXT, confidence TEXT, deviation_rate REAL, deviation_n INTEGER,
  summary TEXT, strengths TEXT, leaks TEXT, patterns TEXT, how_to_beat TEXT,
  spectra_json TEXT, per_game_json TEXT, opp_did_json TEXT,
  habit_windows_json TEXT);         -- schema 1.3: strengths / leaks over recent10, last7 (days before the build) and all: {sets, won, lost, first, last, games, strengths, leaks}

CREATE TABLE player_character (       -- per player per character: record, per-game stats and spectra on that character
  player_id INTEGER, character TEXT, sets INTEGER, sets_won INTEGER, games INTEGER, games_won INTEGER, games_lost INTEGER,
  per_game_json TEXT, spectra_json TEXT, stats_source TEXT,  -- stats_source: 'games' (per-game stats) or 'sets' (older sets: whole-set stats)
  profile_line_json TEXT,               -- schema 1.10 (2026-12-17, T-75): common.profile_line() on this character: {traits, tell, labels, text, sets}; NULL under 10 sets
  PRIMARY KEY (player_id, character));

CREATE TABLE player_archetype (         -- player archetype per player per character, 5+ sets (2026-12-03; tools/player_archetype.py)
  player_id INTEGER, character TEXT, archetype TEXT, computed TEXT, secondary TEXT, score REAL, sets INTEGER, sets_won INTEGER,
  sets_decided INTEGER, evidence TEXT, override_reason TEXT, computed_at TEXT,   -- archetype = shown (reviewer's call if any), computed = the numbers
  PRIMARY KEY (player_id, character));

CREATE TABLE combo_route_summary (      -- per set, player, character and route (2026-12-03, derive/extras.py; raw combo_routes dropped)
  set_key TEXT, player_id INTEGER, character TEXT, route TEXT, n INTEGER, kills INTEGER, damage INTEGER,
  drive_before REAL, super_before REAL, carry REAL, side_switches INTEGER);
CREATE INDEX combo_route_summary_pk ON combo_route_summary (player_id, set_key);

CREATE TABLE press_summary (            -- decision presses per set, player, character, situation, move and outcome (2026-12-03, from press_outcomes)
  set_key TEXT, player_id INTEGER, character TEXT, ctx TEXT, move TEXT, outcome TEXT, n INTEGER, damage INTEGER);
CREATE INDEX press_summary_pk ON press_summary (player_id, set_key);

CREATE TABLE frame_data (               -- SHOTOKAN's own frame data from the tools' frame_data/ (derive/reference.py; schema 1.11, T-118:
                                        -- measured or hand-set values only, no wiki / FAT values)
  character TEXT, move TEXT,            -- move: the input for normals ('2MK'), the analyzer label for specials and supers ('Spiral Arrow (H)')
  startup INTEGER, startup_n INTEGER,   -- measured startup (startup_measured.json) and the combos it is from
  reach_p90 REAL, reach_max REAL, reach_n INTEGER,                       -- contact distance, capture units: 90th percentile, max, contacts
  reach_vs_move_p90 REAL, reach_vs_move_max REAL, reach_vs_move_n INTEGER,  -- the same, only hits on an opponent mid-move
  cancel_followed INTEGER, cancel_cancelled INTEGER,  -- times followed in a combo route / times by a Drive Rush cancel, special or super
  poke_class TEXT, source TEXT);        -- poke_class: hand mark (poke / other); source: where the row's values come from
CREATE TABLE frame_data_alias (character TEXT, label TEXT, input TEXT);   -- analyzer label -> input
CREATE TABLE move_list (                -- SHOTOKAN's move property reference (schema 1.12, T-114; derive/reference.py from the tools'
                                        -- frame_data/move_frames.json): one row per character and move id, the newest patch measured
  character TEXT, move_id INTEGER,      -- move_id: the game's action id of the move's root (the key; labels can be wrong)
  patch TEXT,                           -- the patch the row describes (the character's newest)
  input TEXT, label TEXT, kind TEXT,    -- input notation (5MP, 236LK, 623KK, LPLK; T-132: 236[HK] held, 236P > 2K follow-up, 4MP~4HK target combo; NULL when unknown); our label (a normal's: its common name); normal / throw / drive / unique / special / super / other
  strength TEXT,                        -- L / M / H / OD from the move id map, NULL when not pinned
  starts INTEGER, modern_share REAL,    -- times started on that patch; share on Modern controls
  variant_of INTEGER,                   -- another id with the same input and more starts (a hold, a later version), else NULL
  changed_in TEXT,                      -- the patch whose notes changed the move (hand-checked), else NULL
  ord INTEGER);                         -- display order: kinds (normals, throws, Drive, unique, specials, supers), then the tools' export order (T-132)
CREATE INDEX move_list_pk ON move_list (character, move_id);
CREATE TABLE move_frames (              -- one row per move and measured field (schema 1.12, T-114): each value once; a value carried from an
                                        -- older patch (under 3 agreeing samples on the newest) is stored once with carried_from set
  character TEXT, move_id INTEGER, field TEXT,   -- field: startup, active, total, total_whiff, len_whiff / len_hit / len_block (T-264: a normal's total by result), recovery, recovery_whiff, block_adv, hit_adv (1.13: the normal value), damage, drive_*, super_*, hitstop_*, kd_adv*, reach, cancels ...
  value,                                -- frames / damage / gauge units (10,000 = one Drive bar); reach in capture units (squares = units / 2); text for on_hit / cancels
  n INTEGER, agree REAL,                -- samples; share at the value
  lo INTEGER, hi INTEGER,               -- advantage: the range seen among samples that agree on the stun; knockdown: min / max; reach: hi = max
  few INTEGER,                          -- 1: few samples (constants n < 3 or under 80% agreement; distances n < 30)
  carried_from TEXT, changed_in TEXT,   -- the older patch the value comes from; the patch that changed the move (not re-measured)
  was, new_value, new_n INTEGER,        -- re-measured after a patch-notes change: the older value; carried: the newest patch's own samples so far
  varies TEXT);                         -- schema 1.13 (T-128): 'height' (an air normal: value = median, lo / hi = the range) or 'spacing'
                                        -- (a special: value = the typical (median), hi = the best case); NULL: one value (the normal value)
CREATE INDEX move_frames_pk ON move_frames (character, move_id);
CREATE TABLE move_frames_meta (k TEXT PRIMARY KEY, v TEXT);   -- JSON: built, patches, thresholds, fields, not_measured, gate, source
CREATE TABLE combo_library (            -- the tools' combos/<char>.json: the lethal check's route library
  character TEXT, route TEXT, starter TEXT, position TEXT, drive REAL, super REAL, stocks INTEGER, seen INTEGER, killed INTEGER,
  best INTEGER, damage_json TEXT, max_dist REAL, oki_json TEXT);

CREATE TABLE player_archetype_summary (  -- per player per archetype read
  player_id INTEGER, archetype TEXT, sets INTEGER, wins INTEGER, losses INTEGER, PRIMARY KEY (player_id, archetype));

CREATE TABLE player_spectra_by_result (  -- per player per axis: mean score in won vs lost sets
  player_id INTEGER, axis TEXT, mean_win REAL, n_win INTEGER, mean_loss REAL, n_loss INTEGER, mean_all REAL, sd_all REAL,
  PRIMARY KEY (player_id, axis));

CREATE TABLE player_deviation (          -- archetype moves away from the player's modal archetype, by context
  player_id INTEGER, from_archetype TEXT, to_archetype TEXT, context TEXT, n INTEGER,
  PRIMARY KEY (player_id, from_archetype, to_archetype, context));

CREATE TABLE set_summary (
  set_key TEXT PRIMARY KEY, played_date TEXT, context TEXT, format TEXT, review TEXT, note TEXT,
  p1_id INTEGER, p2_id INTEGER, p1_char TEXT, p2_char TEXT, p1_games INTEGER, p2_games INTEGER, winner_id INTEGER,
  game_scores TEXT, game_scores_p2 TEXT, progression TEXT, n_games INTEGER,
  p1_mr INTEGER, p2_mr INTEGER, p1_league TEXT, p2_league TEXT, p1_band_label TEXT, p2_band_label TEXT,
  p1_archetype TEXT, p2_archetype TEXT,
  has_prediction INTEGER, prediction_verdict TEXT, prediction_correct INTEGER);

-- T-236: the set lists look up each set's games; games' own index is by replay_id
CREATE INDEX IF NOT EXISTS ix_games__set_key ON games (set_key);

CREATE TABLE predictions (
  set_key TEXT, idx INTEGER, written_at TEXT, predicted TEXT, actual TEXT, verdict TEXT, correct INTEGER, body_json TEXT,
  PRIMARY KEY (set_key, idx));

CREATE TABLE observations (
  obs_id TEXT PRIMARY KEY, written_at TEXT, topic TEXT, title TEXT, body TEXT, evidence_json TEXT, supersedes TEXT);

-- 1.4: standalone HTML reports from the publish config's reports_dir (publish/derive/reports.py); empty without one
CREATE TABLE reports (
  report_id TEXT PRIMARY KEY, written_at TEXT, title TEXT, summary TEXT, players_json TEXT, html TEXT);

-- 1.9 (2026-12-15): the manual (/manual), from the publish config's manual_dir (publish/derive/manual.py); empty without one.
-- Content-addressed: a version lists file -> sha256; each body is stored once, gzipped, and shared by the versions that have it.
CREATE TABLE manual_versions (
  date TEXT PRIMARY KEY, note TEXT, milestone TEXT, files_json TEXT, changed_json TEXT, updated_at TEXT);
CREATE TABLE manual_blobs (sha TEXT PRIMARY KEY, body BLOB);           -- gzipped UTF-8 text
CREATE TABLE manual_timeline (date TEXT, repo TEXT, version TEXT, title TEXT, body TEXT);   -- the repos' CHANGELOG entries
CREATE INDEX manual_timeline_date ON manual_timeline (date);
