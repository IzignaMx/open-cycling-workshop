# Review follow-ups of the readiness and login changes · synthetic evidence receipt · 2026-12-20

## Status and scope

Partial development evidence from a Windows 11 development host for the follow-ups that the independent reviews of the [readiness schema revision](2026-12-19-readiness-schema-revision.md) (merged as `357770f`) and of the [login follow-ups](2026-12-19-login-followups.md) (merged as `83cb597`) left open. It is not a security audit, installation, recovery, release or pilot acceptance, and it uses no real workshop data. Base: `main` at `83cb597`.

## Change

- `/health/ready` logs a WARNING `readiness failed: <exception class>` when its checks cannot run: the database is unreachable or the version table cannot be read. Before, every such failure answered 503 with no record, and only a schema that the probe could classify was logged. The record carries the class name only. The message of a driver error can carry connection detail, so it is not logged, and no traceback is attached. The public answer (503 `{"status":"unavailable"}`), the OpenAPI document and `ocwpctl doctor` are unchanged; the doctor already reported `database: error:<exception class>` with the schema `unchecked`.
- Tests pin two boundaries that the review of the login follow-ups found open. The omission of `Server-Timing` follows the path prefix `/api/v1/auth/`, not the characters it starts with (`/api/v1/authority` keeps the header). A current password that UTF-8 cannot encode is a credential failure (401), because that field is verified and never hashed. The test that lists the authentication responses now also pins the status of each one.
- Wording from the review of the readiness change: the runbook says what the log holds when the probe cannot run, and the docstring of `schema_revision_problem` says that `None` means the policy accepts the schema, not that the build works on it.
- Ledgers: the items that waited for the hosted checks and the independent review of both pull requests are closed with the evidence recorded there (see the last section).
- No migration, schema, OpenAPI or client change.

## Evidence

Windows 11, Python 3.13 and `uv run`, on a worktree of `83cb597` plus this change.

- RED before the change. The three new SQLite cases of the failure log failed with `assert [] == ['readiness failed: ...']` (`OperationalError` twice, a test exception class once), and the new PostgreSQL 18.4 test failed with `assert [] == ['readiness failed: ProgrammingError']`. The other new tests pass on the previous source by design: they pin behavior that was already right, and the mutations below show what each guards.
- New tests. SQLite: a failure matrix (a version table without its column, a database file that cannot be opened, an arbitrary exception) that asserts 503, the unchanged body, exactly one WARNING from `cycling_workshop.app` whose text is `readiness failed: <class>`, no traceback and none of the driver's wording in the log; ready answers (no version table, at the minimum, newer) that log nothing at warning level; the refusal test now asserts that the refusal is the only record. PostgreSQL 18.4: renaming the version column gives 503, the single record `readiness failed: ProgrammingError`, and a doctor report with `database: error:ProgrammingError` and the schema `unchecked`.
- Twelve temporary mutations, applied one at a time to a file that was restored byte for byte, are each killed. For the failure log: not logged; logged at debug level; the exception message logged; a traceback attached; the refusal path also logging a failure; a ready answer logging a warning; another logger name; the message text changed; the answer turned into a server error; the public body naming the exception class. For the two boundaries: the omitted prefix without its trailing slash, and the current password validated like a new one. These last two survive when the new tests are deselected (42 passed in each run), so they close real gaps. Three of the failure-log mutations (not logged, message logged, traceback attached) were also run against PostgreSQL 18.4 and are killed there by the new test.
- Status pins. Two mutated probes (a wrong-password request that sends the right password, and an unknown-route request that reaches an existing route) leave the previous version of the test file green, because it checked headers only, and fail the pinned version.
- Suites on the final tree. SQLite (`identity`, `db`, `ops`, `cli`, `test_inventory_http_privacy.py`, `test_openapi.py`, `test_health.py` and `test_model_registration.py`): 843 passed, 187 skipped, 0 failed (182 skips for the unconfigured PostgreSQL URL and 5 dialect-specific cases). PostgreSQL 18.4 (disposable loopback container, database suffix `_e2e`; `identity`, `db`, `ops` and `cli`): 983 passed, 6 skipped, 0 failed; all 6 skips are dialect-specific and none is for a missing database, so the new PostgreSQL test ran.
- Static: `ruff check`, `ruff format --check` and `mypy` on the two changed source files pass, and `ruff` is clean on the four changed test files. `prettier --check` on the six touched documents, `git diff --check` and `scripts/ci/verify_repository.py` pass, as do 113 documentation and repository-contract tests.

## Open boundaries

- The record names the class, not the cause. A `ProgrammingError` can come from a renamed column or from a permission change; the operator still has to inspect the database.
- One WARNING is written per failed probe, so the volume follows the Compose health check interval. It was not measured. The existing refusal record has the same rate.
- An app created without a session factory (tests and tools) still answers 503 without a record. That is not a probe failure.
- The Compose health check on a restored older-schema database is still inferred from the Compose file and not exercised; its checklist item stays open.
- This is SQLite and PostgreSQL 18.4 on one Windows host with native processes. The hosted checks and an independent review of the exact head are recorded on the pull request, not here.

## Ledger corrections

- The readiness change: `6b8e942` passed 12 of 12 hosted checks and an independent delta review returned approve with nits and no blocking finding; it was merged as `357770f`.
- The login follow-ups: `9cf80fe` passed 12 of 12 hosted checks and an independent review returned approve with nits and no blocking finding; it was merged as `83cb597`. An earlier review of `efcd801` did not complete and is not counted.
- The workflows that the merge pushes started on `main` are separate evidence and are not cited here.
