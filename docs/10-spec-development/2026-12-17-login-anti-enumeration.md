# Login anti-enumeration · synthetic evidence receipt · 2026-12-17

## Status and scope

Partial development evidence for the pull request that changes `POST /api/v1/auth/login` only. It is not a security audit, a penetration test, release or pilot acceptance.

The committed OpenAPI contract lists the login and `/health/ready` as the only operations without an authorization parameter, and the login is the only one that accepts an organization identifier. It is therefore the unauthenticated surface for SEC-004 ("Anti enumeration", Phase 1 functional requirements) and for the Phase 3 threat-model rule "Login/recovery sin enumeración de cuentas" (section 7). No password-recovery endpoint exists yet, so none is covered.

## Observed on `91effef`

- Unknown organization: HTTP 503 `compatibility_state_invalid`, an error envelope that carries a request identifier, answered in about 3.5 ms. It was first seen through the API of a disposable Windows Docker Desktop installation on 2026-12-16 with a random UUID, then reproduced in process.
- Unknown username or inactive account: HTTP 401 `{"detail":"invalid credentials"}` in about 4 ms, because the Argon2id verification was skipped.
- Existing active account with a wrong password: the same 401 in about 47 ms.

A caller could therefore tell an absent organization from a present one by status and body, and an absent or inactive account from a present one by response time. The times are in-process medians of 40 requests per cause on SQLite through FastAPI's test client, interleaved after one warm-up request each. They show the size of the gap; they are not network measurements.

## Change

- `lock_organization` locks the organization row and returns `None` for an unknown identifier. `lock_compatibility` is now that function plus `validate_compatibility`, so every other caller behaves as before.
- The login validates compatibility only for an organization that exists, so a stored invalid compatibility state still fails closed with 503.
- Every attempt spends exactly one Argon2id verification: against the account's hash when the account exists, otherwise against `PasswordService.decoy_hash()`, a hash of a random throwaway password created once per process with the same defaults as enrolled hashes. All failures return the same 401 `invalid credentials`.
- No migration, no schema change, no OpenAPI change (the contract test passes unchanged) and no client change.

## Evidence

All results are from a Windows 11 x86-64 host, Python 3.13 and `uv run`, on a clean worktree of `91effef` plus this change.

- RED before the change, `services/platform/tests/identity/test_auth_api.py`: 3 failed and 5 passed. The unknown-organization case answered 503 with a different body, and the unknown-username case performed 0 password verifications instead of 1.
- GREEN after the change, same file: 8 passed. The new tests compare status, headers and body of the four failure causes, count one verification per path including the success path, and check that the decoy hash has the same algorithm, version and cost parameters as a real hash.
- Static: `ruff check` and `ruff format --check` clean over `services/platform` (291 files), `git diff --check` clean. `mypy services/platform/src` reports 16 errors, all in `blobs/filesystem.py`, `branding/assets.py` and `branding/images.py` (`resource.setrlimit` and `os.O_NOFOLLOW` do not exist on Windows) and none in the identity files; the hosted Linux job runs the same command.
- SQLite, `identity`, `db`, `ops`, `cli`, `test_openapi.py`, `test_health.py` and `test_model_registration.py`: 772 passed, 183 skipped, 0 failed. Every skip names a PostgreSQL-only or SQLite-only reason.
- PostgreSQL 18.4 (disposable loopback container, database suffix `_e2e`), `identity`, `db`, `ops` and `cli`: 940 passed, 6 skipped, 0 failed. The six skips are dialect-specific cases.
- Timing probe, medians in milliseconds, base then change: wrong password 47.2 then 54.4; unknown username 4.5 then 54.8; unknown organization 3.5 (status 503) then 54.1 (status 401); inactive account 3.8 then 54.4. The ratio of the slowest to the fastest median went from 13.42 to 1.01.

## Open boundaries

- Equal in-process medians do not establish indistinguishability across a network, under load or against a patient attacker, and Argon2id time varies with the host. The responses still carry `Server-Timing: app;dur=`; after this change that value no longer depends on the cause of a login failure.
- The decoy hash is created on the first missing-account request after a process starts, so that one request costs an extra hash. No warm-up was added because it would slow every application construction in the test suite.
- The login holds the organization row lock while it verifies, as it did before, so failing attempts for an existing organization queue behind one another. No rate limiting, lockout or credential-stuffing control exists; that requirement remains open.
- An organization whose stored compatibility state is invalid still gets 503. The current CHECK constraints prevent such a row, so this path stays covered by the existing monkeypatched guard tests rather than by a stored fixture.
- Exact-head hosted checks, independent review, browser journeys and PostgreSQL concurrency beyond the suites above are not claimed here. Manual accessibility, physical devices, installation, recovery, pilot and release gates remain separate.
