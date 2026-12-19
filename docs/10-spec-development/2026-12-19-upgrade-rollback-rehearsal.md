# Upgrade and rollback rehearsal, schema 0004 to 0014 · synthetic evidence receipt · 2026-12-19

## Status and scope

Partial development evidence from one rehearsal on a Windows 11 development host. It is not an installation, pilot, security or release acceptance, and it uses no real workshop data. Everything ran on loopback against synthetic data: a disposable PostgreSQL 18.4 container, two scratch worktrees and uvicorn processes started natively with each worktree's own locked Python 3.13.11 environment. The Compose images were not used. The Compose `migrate` service runs `alembic upgrade head` in one invocation; this rehearsal reached the same head one revision at a time and, separately, in a single invocation.

- Old tree: the V0.1 qualification tag `456c7bc`, Alembic revision 0004, which is the oldest tagged checkpoint with a schema that the repository publishes. It is not a supported installation, and no other starting point was tried.
- New tree: `main` at `91effef`, Alembic revision 0014.

## Method

1. Reset a database to 0004 with the tag's own `scripts/e2e/prepare_e2e_database.py`, then add a second organization and four accounts (limited, read-only, inactive and a second organization's administrator) through the old repository code.
2. Serve the old application and use it: 30 customers through REST, 8 sync mutations (6 creates, 1 valid update and 1 update with a stale base version), a `logout-all`, and logins for every account. The result was 66 rows: 36 customers, 7 sync changes, 7 receipts, 7 outbox events, 5 users, 2 organizations and 2 locations.
3. Take the pre-upgrade backup with the V0.1 library command (`pg_dump --format=custom`), run inside the container because this host has no PostgreSQL client tools: 23,311 bytes, 53 table-of-contents entries.
4. Stop the API, then apply 0005 to 0014 one revision at a time with the new checkout.
5. For every original table, compare the row count and an MD5 of the row text restricted to the columns that existed before the upgrade, so added columns do not mask a change.
6. Serve the new application on the migrated database, then repeat the old application, a `downgrade`, a restore of the backup and the cutover activation on separate database copies.

## Upgrade

- All ten revisions applied with exit code 0, each in 1.9 to 2.8 s of wall time including Python start-up (23.6 s in total). On 66 rows this says nothing about lock time or duration on a real dataset.
- A single `alembic upgrade head` from a database restored from the backup reached 0014 in 3.0 s with exit code 0 and left the same original-table hashes. Its schema dump differs from the stepwise result only in the `public` schema's own comment and `REVOKE` lines, because the stepwise database was created by the tag's reset script, which recreates that schema; every table, index and constraint definition is identical.
- All 8 original tables kept their row counts and original-column hashes unchanged. The migrations added 14 tables and the columns `organizations.minimum_write_protocol` and `dataset_incarnation`, `users.is_owner` and `version`, `sync_mutation_receipts.actor_id`, `command_digest` and `proof_version`, and `order_payload_raw_octets` on `sync_changes` and `outbox_events`.
- As the runbook for migration 0008 requires, `is_owner` is false and `version` is 1 for every account, the active flags and session versions are unchanged (the administrator stays at 2 after the `logout-all`) and every organization has `minimum_write_protocol` 0 and a dataset incarnation.
- On the new API with the cutover disabled: `/health/ready` 200, `ocwpctl doctor` and `status` ok, `cutover status` reports `cutover_enabled` false. All accounts that were tried log in with their old passwords (the administrator, the limited account and the second organization's administrator; the inactive account gets 401 and a wrong password 401), 5 of 5 sampled old customers read back, the sync change feed returns the same 7 items and a new customer is created (201).
- A bearer token issued by the old application before the upgrade was accepted by the new API (200 on `/me`, for the administrator and for the limited account), with the same signing secret and unchanged session versions.

## Application rollback: old API on the migrated schema

- The old application starts against revision 0014: `/health/ready` 200 and `ocwpctl doctor` ok. Login, read, REST create (201) and sync push (applied) all work, and the new API afterwards serves the rows the old one wrote (login 200, the new customer 200, 9 change-feed items).
- Rows written by the old application leave the new columns null: all 8 receipts have a null `proof_version` and all 9 change-feed rows a null `order_payload_raw_octets`.
- The only guard observed is in the old tooling: its Alembic cannot locate revision 0014 (`alembic current` and `upgrade head` both fail with "Can't locate revision identified by '0014'").

## Downgrade

`alembic downgrade -1`, `downgrade 0009` and `downgrade base` each fail on a copy of the migrated database with exit code 1 and "Product identity migration 0014 is forward-only; preserve evidence with a schema-compatible rollback or reviewed forward fix". The revision stays 0014, the schema dump hash (taken twice before the attempt to prove it stable, with the random `\restrict` lines of `pg_dump` 18 removed) and the original-table hashes are unchanged. The same refusal appears after the cutover is activated.

## Data rollback: restoring the pre-upgrade backup

- `pg_restore --exit-on-error --single-transaction` into an empty database returned 0 at revision 0004, and the 8 original tables are identical to their pre-upgrade hashes. Work done after the backup, such as the customer created through the new API, is not in the restored database.
- The old application on the restored database works completely: ready 200, login 200, a token issued before the backup 200, 5 of 5 customers, 7 change-feed items.
- The new application on the same restored 0004 database, without migrating: `/health/ready` answers 200 and `ocwpctl doctor` reports ok, while every login returns 503 `database_command_failed`, a token issued before the backup returns 401 and `ocwpctl cutover status` returns `cutover_schema_incompatible`.

## Cutover activation after the upgrade

On a copy of the migrated database, following [the cutover runbook](../07-operations/2026-10-14-server-cutover.md):

- `ocwpctl cutover activate` with `OCWP_CUTOVER_ENABLED` unset exits 1 with `cutover_composition_disabled`. With the flag it changes the organization's `minimum_write_protocol` from 0 to 1 and writes one audit row, and a second run reports `changed` false. The other organization stays at 0.
- On the new API with the flag: tokens issued before the upgrade return 401 (administrator and limited account), a fresh login and `/me` work, and a REST create without the protocol returns 409 `client_upgrade_required`, as the runbook describes.
- The old application started against the activated database still logs in (200), creates a customer (201) and has a sync push applied; both rows landed in the database.

## Findings

1. Readiness and diagnostics do not check the schema revision. `/health/ready` only runs `SELECT 1`, and `ocwpctl doctor` and `status` only report database connectivity and the signing secret. Restoring a pre-upgrade backup under the new binary therefore reports ready while every login fails with 503, and the Compose health check would stay healthy. A policy for "not ready" is a design decision (an expand-only newer schema should probably stay ready, an older one should not); it is listed in the checklist and not changed here.
2. Nothing in the database stops an old binary from writing after a migration or after the cutover is activated; only the old Alembic refuses to run. This is the limitation the cutover runbook already states (the header cannot stop an old server that ignores the contract), now observed: every old writer must be stopped before migrating and kept stopped.
3. Sessions survive the migration when the signing secret is unchanged and are invalidated by the activation, which the runbook only describes as "may receive 401".
4. A backup taken with the V0.1 library is a bare `pg_dump` file with no manifest. The current bundle tool (`scripts/database/backup_postgres.py`) refuses to restore a bundle whose recorded schema revisions differ from the code's Alembic heads, or whose application version differs, with "use its matching recovery release". That was read from the code, not exercised, because this host has no `pg_dump` or `pg_restore` for the tool to call.

## Not established

- Any real installation, dataset size, lock time, disk headroom, maintenance window or load rehearsal (Phase 7 section 35.2 asks for a `load` dataset).
- The Compose images, Linux or macOS hosts, the proxy or LAN edge, and `OCWP_ENVIRONMENT` settings other than `production` with a synthetic secret.
- The worker: it was not started, so the 7 unpublished outbox events were neither processed nor shown to be safe to process after the upgrade.
- Client behavior: IndexedDB migration, queued mutations and service-worker replacement (OPS-UPG-05 and section 36) were not exercised.
- Intermediate snapshots between 0004 and 0014, a `PITR` restore, and the new bundle tool on an older database.
- An `ocwpctl upgrade plan` workflow (section 32); no such command exists in this candidate.
- Anything about a different Argon2 parameter set or a different signing secret across the upgrade.

The harness and the JSON evidence stay outside the repository in the local scratch tree and contain only synthetic values; the disposable databases were left in the loopback container.
