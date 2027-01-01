# Data sync: local PC → server

Data is produced on the local PC (captures, analyzer, reviews). The server only displays it. Sync is one command run locally after reviews: **build a snapshot, check it, upload it, swap it in.**

## The flow

```
1. review sets as today            → sf6.db (local, full)
2. python publish/publish.py       → builds snapshot  publish/out/shotokan_web-20261119-1145.db
                                    → validates it      (schema version, row counts, no private columns)
                                    → uploads it        scp/rsync to ec2:/srv/shotokan/data/incoming/
                                    → runs on server    deploy/swap_snapshot.sh
3. server: swap_snapshot.sh        → checksum against the one publish.py sends (without one: PRAGMA integrity_check), schema version
                                    → mv into data/snapshots/, repoint data/current.db symlink
                                    → signal the API to reopen (or it checks the link on each request)
                                    → keep the last 5 snapshots for rollback
```

## Why a whole-file snapshot instead of .sql files
- **Atomic:** the site never sees a half-imported state.
- **Simple:** no dump/restore and no dialect conversion. The file is the database.
- **Small enough:** a few MB today. Even at tens of MB, a full upload takes seconds; rsync only sends changed blocks.
- **Reproducible:** every snapshot records the tool versions and settings it was built with, so you can see what the model said at any point.

If the site ever moves to MariaDB, `publish.py` keeps the same "build → check → swap" shape. It would load the snapshot into a staging schema with the same Python loader, check it, then swap with `RENAME TABLE`. Still no hand-written SQL dumps.

## publish.py (planned)
```
python publish/publish.py \
  --source "<workspace>\history\sf6.db" \
  --target ec2-user@shotokan:/srv/shotokan/data \
  [--private]        # default: full names; --anonymize: aliases for opponents
  [--dry-run]        # build and validate only

# local target, no upload (also how the Docker image runs it):
python publish/publish.py --source sf6.db --out ./data
```
Steps:
1. Copy the source tables listed in [data-model.md](data-model.md), dropping private columns (`capture_queue` keeps only an allowlist of columns, leaves out local-only lists and marks queued replays that are already games as recorded; 2026-12-15).
2. Run each `publish/derive/*.py` module in dependency order (profiles → archetype history → summaries → band stats → trait success → archetype matchups).
3. Write `snapshot_meta` and the `observations`: the markdown files in the publish config's `observations_dir` (a path relative to the config file, or absolute). Without a config, or with no `observations_dir`, the snapshot has no observations. A config at `publish/publish.json` is gitignored. The config's `reports_dir` adds the `reports` table the same way: self-contained HTML files, checked for scripts and external resources, left out when anonymizing (`docs/pages/reports.md`).
4. Validate: schema version matches the API's, every derived table non-empty, foreign keys resolve, a sample of profile numbers matches a direct recomputation.
5. Upload over SSH (key auth; no passwords in the script or config).
6. Run `swap_snapshot.sh` remotely with the snapshot's SHA-256 and print the new snapshot ID. The server compares the unpacked file with it instead of repeating step 4's integrity check, which took about 11 minutes on a 2.7 GB snapshot (T-236).

## Indexes and shared definitions (2026-12-10)
- Copied tables keep their column types (T-236, 2026-12-25). SQLite can't use the index of an untyped column when it's compared with a typed one, so without them the set lists compared every pair of players. `games` is also indexed by `set_key`.
- Each copied source table gets its primary-key index and every source index whose columns were all kept (`copy_indexes`). Before this the snapshot had none and a full publish took about 10 minutes; now about 45 s.
- `metric_defs` and `schema_tables` are copied as they are (see [architecture.md](architecture.md), "Shared definitions with the tools").
- From the tools folder, `py tools/cli.py publish` runs this script as a dry run with the right `--config` and a `--source` that is a frozen copy of sf6.db (T-150, 2026-12-19: `VACUUM INTO` a temp folder outside the repos, deleted afterwards, so the build needs no writer lock). Before it, it syncs the capture queue (`wanted sync`, after a backup when anything is still open) and builds the manual (2026-12-15).

## Hourly publish (2026-12-15)
The tools' `py tools/cli.py publish auto` (scheduled hourly on the publishing PC) runs this script only when what a snapshot is built from changed since the last upload (a fingerprint of the copied sf6.db tables, the config's folders, the manual, `publish.json` and this folder's code), and not while the tools' code differs from the approved code (`py tools/cli.py code status`; it logs `deferred (code not approved: <files>)`). Since T-150 (2026-12-19) it builds from a frozen copy of sf6.db, so a recent write no longer delays it. It still skips the hour while a long job (a batch review, a re-analysis, a backfill) holds the writer lock, but not for a short hold; a held lock otherwise only skips its own writes (notables, metric_defs, the capture queue sync). It does a dry run (stops on `VALIDATION FAILED`), uploads that build with `--upload ... --target <publish.json upload_target>`, checks `/healthz` for the new snapshot id over the config's `admin_host` alias, and prunes `publish/out` (newest 3 builds plus the newest of each of the last 7 days). Data only: server code and the container are still updated by hand. Details: the tools' `docs/ARCHITECTURE.md`, "Hourly publish".
- `upload()` runs scp and ssh with `BatchMode=yes`, `ConnectTimeout=30` and keepalives, and each step has a hard timeout, so a locked ssh-agent or a dead connection fails with `UPLOAD FAILED` instead of waiting for a prompt nobody answers.
- Config keys read by the tools (ignored by this script): `upload_target` (`user@host:/srv/shotokan/data`), `admin_host` (an SSH alias that may run `curl` on the server).

## Credentials
- SSH key only, stored in the normal SSH agent or config. The publish config holds the host and path, never a password.
- Upload goes to a dedicated `shotokan` user that can write only to `/srv/shotokan/data/incoming`.

## Schema versions
- `publish/schema.sql` carries a version number; the API refuses a snapshot whose major version it doesn't know, and keeps serving the previous one.
- Adding a table or a column is a minor version (1.0 → 1.1). An API that needs the new column sets its minimum minor version and asks for a re-publish if the snapshot is older. Renaming or removing a column is a major version, so deploy the API first. Removing a column that no API version reads (internal values that should never have shipped, e.g. the wiki's frame values in 1.14, T-179) is a minor version: no API can break on it.
- **1.16** (T-313, 2026-12-31): `confirm_windows`, and metrics of the kind `gap` or with a sample floor (`metric_defs.num2`, `den2`, `min_n`). A minor version, but the server goes first: an older API ignores the table and the gaps, and would show a hit confirm share without its 25 + 25 floor in the MCP's pooled stats.
- **1.15** (T-237, 2026-12-25): `game_stats` and `set_stats` became views over compact tables (docs/data-model.md, "Compact stats"). Same names, columns and rows, so an older API still reads the snapshot; only its set page's game filter looks for a table by that name and stays empty. This API needs 1.15, so publish first, then rebuild the container.
- History: **1.1** added `set_summary.game_scores_p2` (game scores from the second player's side).
