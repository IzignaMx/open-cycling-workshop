# Readiness and the doctor check the schema revision · evidence receipt · 2026-12-19

## Status and scope

Partial development evidence from a Windows 11 development host. It changes `/health/ready`, `ocwpctl doctor` and `ocwpctl status`. It is not installation, recovery, pilot, security or release acceptance, and it uses no real workshop data. Base: `main` at `d6181fd`.

## Problem

The [upgrade and rollback rehearsal](2026-12-19-upgrade-rollback-rehearsal.md) restored a pre-upgrade backup (Alembic 0004) under the 0014 build. `/health/ready` answered 200 and `ocwpctl doctor` reported ok, while the administrator login, the only login tried, returned 503 `database_command_failed`. The endpoint only ran `SELECT 1`, and the doctor only checked connectivity and the signing secret, so neither noticed that the schema was older than the code. The Compose health check for the API reads the same endpoint (read from the Compose file, not exercised).

## Decision

- The build declares the oldest schema revision it can serve: `MINIMUM_SCHEMA_REVISION` in `services/platform/src/cycling_workshop/db/schema_revision.py`, `0014` today. A test fails when the migration head moves without raising it.
- A database whose recorded revisions are all at or above the minimum is accepted; one behind it is refused. Accepting a newer schema is a policy, not a measurement. Phase 7 section 32 expands migrations before starting the new build and contracts them later, and section 34.1 allows an application rollback while the schema stays inside the compatibility window. The repository has no machine-readable compatibility window, nothing here shows that an older build works on a newer schema, and the cutover runbook still forbids pre-B binaries.
- Revision ids must be four ASCII digits, so string order is revision order. A test asserts that every id in the migration chain has four digits and sorts in revision order, and another that the chain has a single head equal to the minimum. A stored id made of other Unicode digits is refused as unrecognized.
- Missing or malformed state is refused: no `alembic_version` table on PostgreSQL (never migrated), an empty table, or an id that is not four digits. A SQLite database without that table is accepted, because the unit tests and the SQLite surrogate build their schema from the models.
- `/health/ready` keeps its public contract: 200 `ready`, otherwise 503 `{"status":"unavailable"}`, and the OpenAPI document is unchanged. The reason goes to the log as a WARNING naming the code and the revisions found, for example `readiness refused: schema_behind (found 0004, this build needs at least 0014)`.
- `ocwpctl doctor` and `status` gain `checks.schema`: `ok`, `error:<code>` (`schema_behind`, `schema_not_migrated`, `schema_revision_missing` or `schema_revision_unrecognized`), or `unchecked` when the database check itself failed. They exit 1 unless every check is ok, as before.
- The local runtime runbook states the new behavior in its startup check.

## Evidence

All results are from the working tree that became this commit, on Windows 11 with Python 3.13 and `uv run`.

- RED before the change. A first run failed at collection because the module did not exist. With only the constant in place, 7 SQLite tests failed and 8 passed: four readiness cases answered 200 instead of 503, and three doctor tests failed (two for the missing `checks.schema`, one because the report was ok for a schema behind the build). On PostgreSQL 18.4 (disposable loopback container, database suffix `_e2e`) both new tests failed: readiness with `assert 200 == 503`, and the doctor with `KeyError: 'schema'`.
- GREEN: the new and extended SQLite files pass (27 tests), and the two PostgreSQL tests pass.
- A self-review before publication found that the first id pattern, `\d{4}`, also matches non-ASCII digits, which then compare as newer than any ASCII revision. A failing test for that case came first (1 failed, 10 passed), and the pattern is now `[0-9]{4}`.
- Twelve temporary mutations of the new code, applied one at a time to a file that was restored afterwards, were each killed by the intended test while the files pass unchanged: never flagging a schema that is behind; flagging the minimum itself; flagging a newer schema; accepting unrecognized ids; accepting a PostgreSQL schema without a version table (killed only by the PostgreSQL test); accepting an empty version table; readiness ignoring the problem; the doctor always reporting the schema ok; a stale minimum constant; the doctor claiming a schema when the database is unreachable; readiness logging nothing; and accepting non-ASCII digits as revision ids.
- Suites. SQLite (`identity`, `db`, `ops`, `cli`, `test_openapi.py`, `test_health.py` and `test_model_registration.py`): 790 passed, 185 skipped, 0 failed. PostgreSQL 18.4 (`identity`, `db`, `ops` and `cli`): 953 passed, 6 skipped, 0 failed. Every skip names a PostgreSQL-only, SQLite-only or unconfigured-database reason.
- An order-dependent failure was found and fixed. In the full SQLite run, four readiness-log tests failed because an earlier test that runs Alembic in process disables existing application loggers (`migrations/env.py` calls `fileConfig`). Those tests now re-enable the `cycling_workshop.app` logger, as four existing tests already do. The failure was reproduced with three tests in that order and no longer occurs.
- The rehearsal's scenario was repeated with this build, on native processes and on the databases the rehearsal left behind (the evidence stays outside the repository). On the restored 0004 database, `/health/ready` answered 503 `{"status":"unavailable"}`, `ocwpctl doctor` and `status` exited 1 with `schema: error:schema_behind`, and the server log carried the WARNING; the administrator login, still the only login tried, returned 503. On the migrated 0014 database, readiness answered 200, both commands exited 0 with `schema: ok`, and the administrator login returned 200.
- `ruff check`, `ruff format --check`, `mypy` on the three touched source files, `prettier --check`, `git diff --check`, `scripts/ci/verify_repository.py` and the 113 repository and documentation contract tests pass.

## Not established

- Only the SQLite surrogate and PostgreSQL 18.4 were used, on one Windows host with native processes. The Compose images and their health check were not run, so that an API container would stay unhealthy on an older schema is inferred from the Compose file.
- Only the restored 0004 database and the migrated 0014 database were repeated end to end. Other revisions were exercised by rewriting the version row in the guarded PostgreSQL test, which tests the policy and is not evidence of a restore or an upgrade.
- Only the administrator login was tried on the restored database. Other accounts were not measured.
- The probe adds two small catalog and version queries to every readiness request. They were not measured under load or at the Compose health check interval.
- Accepting a newer schema is a policy (see Decision). `ocwpctl cutover` keeps its own revision window (0010 to 0014) and the backup bundle tool keeps its own guards; neither was changed or aligned with this check.
- The four-digit, single-head assumption is asserted by tests. A branching or renumbered migration chain needs this check revisited.
- Hosted checks and an independent review of this candidate are pending when this receipt is written; they are recorded on the pull request.
