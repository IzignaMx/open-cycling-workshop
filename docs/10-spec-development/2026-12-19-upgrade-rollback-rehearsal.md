# Upgrade and rollback rehearsal, schema 0004 to 0014 · synthetic evidence receipt · 2026-12-19

## Status and scope

Partial development evidence from one rehearsal on a Windows 11 development host. It is not installation, recovery, pilot, security or release acceptance, and it uses no real workshop data. Everything ran on loopback: a disposable PostgreSQL 18.4 container, two scratch worktrees and native uvicorn processes with each worktree's own Python 3.13.11 environment. The rehearsal used the container's PostgreSQL superuser for migrations, the API and restore, not the unprivileged database owner specified in the [backup and restore runbook](../07-operations/2026-10-14-backup-restore.md). The Compose images were not used. The Compose `migrate` service runs `alembic upgrade head` in one invocation; the rehearsal reached the same head one revision at a time and, separately, in a single invocation.

- Old tree: the historical V0.1 qualification tag `456c7bc`, Alembic revision 0004. This is the oldest tagged checkpoint with a schema, not the latest release tag or a supported installation. No other starting point was tried.
- New tree: `main` at `91effef`, Alembic revision 0014.

## Method

1. Reset a database to 0004 with the tag's own `scripts/e2e/prepare_e2e_database.py`, then add a second organization and four accounts (limited, read-only, inactive and a second organization's administrator) through the old repository code.
2. Serve the old application and use it: 30 customers through REST, 8 sync mutations (6 creates, 1 valid update and 1 update with a stale base version), a `logout-all`, and login attempts for all five accounts. The result was 66 rows: 36 customers, 7 sync changes, 7 receipts, 7 outbox events, 5 users, 2 organizations and 2 locations. Only one organization had customer data; `background_jobs` was empty.
3. Take the pre-upgrade backup with the V0.1 library command (`pg_dump --format=custom`), run inside the container because this host has no PostgreSQL client tools: 23,311 bytes, 53 table-of-contents entries.
4. Stop the API, then apply 0005 to 0014 one revision at a time with the new checkout.
5. For every original table, compare the row count and an MD5 of the row text restricted to the columns that existed before the upgrade, so added columns do not mask a change.
6. Serve the new application on the migrated database. The old-binary, downgrade and cutover scenarios used separate copies taken after the new API smoke added one customer, one change-feed row and one outbox event. The restore scenario instead started from the pre-upgrade backup.

## Upgrade

- All ten revisions applied with exit code 0, each in 1.9 to 2.8 s of wall time including Python start-up (23.6 s in total). On 66 rows this says nothing about lock time or duration on a real dataset.
- A single `alembic upgrade head` from a database restored from the backup reached 0014 in 3.0 s with exit code 0 and left the same original-table hashes. Its table, index and constraint definitions match the stepwise result. The schema dumps differ only in the `public` schema header and `REVOKE USAGE` line; the stepwise database's reset script recreates `public`, so it has different ownership and ACL metadata from the restored copy.
- All 8 original tables kept their row counts and original-column hashes unchanged, including the empty job table. The migrations added 14 tables and the columns `organizations.minimum_write_protocol` and `dataset_incarnation`, `users.is_owner` and `version`, `sync_mutation_receipts.actor_id`, `command_digest` and `proof_version`, and `order_payload_raw_octets` on `sync_changes` and `outbox_events`.
- As specified for migration 0008 in the [access administration design](../02-technical-architecture/2026-10-14-access-administration.md), `is_owner` is false and `version` is 1 for every account. The active flags and session versions are unchanged (the administrator stays at 2 after the `logout-all`). Every organization has `minimum_write_protocol` 0 and a dataset incarnation.
- On the new API with cutover disabled: `/health/ready` 200, `ocwpctl doctor` and `status` ok, `cutover status` reports `cutover_enabled` false. The administrator, limited account and second organization's administrator log in with their old passwords; the inactive account and a wrong password get 401. The API serves 5 of 5 sampled old customers and a 7-item change feed, and creates one customer (201). The feed count matches the seed; the original feed rows were also compared by database fingerprint, not item by item over HTTP.
- The new API accepted the administrator's and limited account's pre-upgrade bearer tokens on `/me` (200), with the same signing secret and unchanged session versions.

## Old API on the migrated schema (not a supported rollback)

- The old application starts against revision 0014: `/health/ready` 200 and `ocwpctl doctor` ok. Login, read, one customer REST create (201) and one customer sync push (applied) succeeded. The new API then served the customer created by the old REST call. The feed count was 9: 7 original items and one added by each API.
- The receipt and change-feed row written by that old sync push left the new `proof_version` and `order_payload_raw_octets` columns null, respectively. Rows already present on the copy are not evidence of new writes by the old API.
- The old Alembic failed on both `current` and `upgrade head` because it cannot locate revision 0014. The [cutover runbook](../07-operations/2026-10-14-server-cutover.md) permits only rollbacks to a binary compatible with the schema and the Phase B controls. Successful customer writes with the old binary do not qualify it as a rollback.

## Downgrade

`alembic downgrade -1`, `downgrade 0009` and `downgrade base` each fail on a copy of the migrated database with exit code 1 and "Product identity migration 0014 is forward-only; preserve evidence with a schema-compatible rollback or reviewed forward fix". The revision stays 0014, and the schema dump hash and original-table hashes are unchanged relative to the copy's own baseline. The same refusal appears after cutover activation.

The first run gave inconsistent comparison flags and was superseded. PostgreSQL 18's random `\restrict` and `\unrestrict` lines made the schema hash unstable; the repeat removed those lines and matched two reads before the attempt. The cause of the first run's separate data flag was not established. A read-only review later compared its copies with the post-smoke source and found the same schema and original-column row fingerprints.

## Data rollback: restoring the pre-upgrade backup

- `pg_restore --exit-on-error --single-transaction --no-owner --no-privileges` into an empty disposable database returned 0 at revision 0004, and all 8 original tables matched their pre-upgrade row counts and original-column hashes. This restore did not preserve owner or grant metadata. The customer created after the backup through the new API was absent.
- On the restored database the old application passed readiness and the administrator login (both 200), accepted a pre-backup token (200), served 5 of 5 sampled customers and returned a 7-item change feed. No customer write or sync push was tested on this restored copy.
- On the same restored 0004 database without migrating, the new application's `/health/ready` answered 200 and `ocwpctl doctor` reported ok, while the administrator login, the only one tried, returned 503 `database_command_failed`. A pre-backup token returned 401 and `ocwpctl cutover status` returned `cutover_schema_incompatible`. Other logins were not tested.

## Cutover activation after the upgrade

On a copy of the migrated database, exercising the activation steps in the cutover runbook:

- `ocwpctl cutover activate` with `OCWP_CUTOVER_ENABLED` unset exits 1 with `cutover_composition_disabled`. With the flag it changes the organization's `minimum_write_protocol` from 0 to 1 and writes one audit row, and a second run reports `changed` false. The other organization stays at 0.
- On the new API with the flag: tokens issued before the upgrade return 401 (administrator and limited account), a fresh login and `/me` work, and a REST create without the protocol returns 409 `client_upgrade_required`, as the runbook describes.
- The old application on the activated database passed its login (200), customer REST create (201) and customer sync push (applied); both customer rows landed in the database.

## Findings

1. On the tested build, `/health/ready` only runs `SELECT 1`, and `ocwpctl doctor` and `status` check connectivity and signing-secret configuration, not schema readiness. The restored 0004 database was reported ready although the administrator login returned 503. The Compose health check uses the same endpoint, but its behavior on the restored database was inferred, not exercised. The readiness policy is open in the checklist and is not changed here.
2. The tested old binary's customer REST create and sync push succeeded on the migrated and the activated copies. This reinforces the runbook's requirement to stop old writers before migrating and keep them stopped. It does not establish compatibility for other writes or authorize a rollback to that binary.
3. The two pre-upgrade sessions tested survived migration with the same signing secret, and were rejected by the new API after activation for their organization. The runbook notes that legacy tokens lacking `di` may receive 401 after activation.
4. The V0.1 library produced a bare `pg_dump` file. The current restore-bundle code rejects missing manifests and separately rejects mismatched schema revisions and application versions for bundles with a manifest. These are code observations, not restore runs with the current tool; its required PostgreSQL executables were not available on the host.

## Not established

- Real installation and recovery, disk headroom, the maintenance window or lock time and duration on a `load` dataset (Phase 7 section 35.2).
- The documented non-superuser database owner and privilege-sensitive behavior, or restoration of ACLs and ownership. The superuser used in this rehearsal is not a deployment recommendation. The 0004 to 0014 upgrade by the Compose `migrate` service as the non-superuser owner was exercised later (see the [Compose recovery exercise](2026-12-20-compose-recovery-exercise.md)); restoring ACLs and ownership is still not covered.
- The Compose images, Linux or macOS hosts, the proxy or LAN edge, and `OCWP_ENVIRONMENT` settings other than `production` with a synthetic secret. The Compose images were exercised later on one Windows Docker Desktop host only, without `edge` (same exercise).
- Populated upgrade paths for domains introduced by the 14 added tables, such as bicycles, service orders, inventory, quotes and branding. The new API did not receive a sync push, and no worker consumed the 7 unpublished outbox events.
- Client behavior: IndexedDB migration, queued mutations and service-worker replacement (OPS-UPG-05 and section 36) were not exercised.
- Other starting snapshots, PITR, the current bundle tool on an older database (exercised later; see the Compose recovery exercise), and `ocwpctl upgrade plan` (section 32), which does not exist in the tested build.
- Compatibility with different password-hashing parameters or a different signing secret across the upgrade.

The harness and sanitized stage evidence stay outside the repository. The disposable databases were left in the loopback container.
