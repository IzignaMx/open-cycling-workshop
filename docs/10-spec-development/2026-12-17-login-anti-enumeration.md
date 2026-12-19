# Login anti-enumeration · synthetic evidence receipt · 2026-12-17

## Status and scope

Partial development evidence for the pull request that changes `POST /api/v1/auth/login` only. It is not a security audit, a penetration test, release or pilot acceptance.

The committed OpenAPI contract lists three operations without an authorization parameter: the login, `/health/live` and `/health/ready`. The login is the only one that accepts an organization identifier, so it is the unauthenticated surface for SEC-004 ("Anti enumeration", Phase 1 functional requirements) and for the Phase 3 threat-model rule "Login/recovery sin enumeración de cuentas" (section 7). No password-recovery endpoint exists yet, so none is covered.

## Observed on `91effef`

- Unknown organization: HTTP 503 `compatibility_state_invalid`, an error envelope that carries a request identifier, answered in about 3.5 ms. It was first seen through the API of a disposable Windows Docker Desktop installation on 2026-12-16 with a random UUID, then reproduced in process and on PostgreSQL 18.4.
- Unknown username or inactive account: HTTP 401 `{"detail":"invalid credentials"}` in about 4 ms, because the Argon2id verification was skipped.
- Existing active account with a wrong password: the same 401 in about 47 ms.

A caller could therefore tell an absent organization from a present one by status and body, and an absent or inactive account from a present one by response time. The times are in-process medians of 40 requests per cause on SQLite through FastAPI's test client, interleaved after one warm-up request each. They show the size of the gap; they are not network measurements.

## Change

- `lock_organization_if_present` locks the organization row and returns `None` for an unknown identifier. `lock_compatibility` is now that function plus `validate_compatibility`, so every other caller behaves as before.
- The login validates compatibility only for an organization that exists, so a stored invalid compatibility state still fails closed with 503 before any password work.
- Every attempt spends one Argon2id verification: against the account's hash when the account exists (an inactive account is verified against its own hash), otherwise against `PasswordService.decoy_hash()`, a hash of a random throwaway password created once per process by a hasher built the same way as the enrolled accounts' hasher. All failures return the same 401 `invalid credentials`.
- `PasswordService.verify` treats a password that cannot be encoded (a lone surrogate, valid JSON) as a plain mismatch instead of raising, and a stored value that is not an Argon2 hash (a legacy or corrupt row) now costs one decoy verification instead of answering immediately. Both were found by the independent review.
- The production entry point (`cycling_workshop.runtime`) creates the decoy hash at start-up, so the first missing-account request after a restart is not slower than the rest. Constructing the application in tests does not pay for it.
- No migration, schema, OpenAPI or client change (the contract test passes unchanged).

## Evidence

All results are from a Windows 11 x86-64 host, Python 3.13 and `uv run`, on a clean worktree of `91effef` plus this change.

- RED before the first commit, `services/platform/tests/identity/test_auth_api.py`: 3 failed and 5 passed. The unknown-organization case answered 503 with a different body, and the unknown-username case performed 0 password verifications instead of 1.
- RED before the review follow-up, against the first commit's source: 2 failed and 10 passed. A lone-surrogate password produced an unhandled error (a 500 and an error log line) and a stored non-Argon2 value triggered 1 underlying verification instead of 2. Two further tests close gaps the review found by mutation: the decoy being created once per process, and the login failing closed with 503 before any password work when compatibility validation refuses. Removing the cache, removing the compatibility check, removing the decoy cost for an unparsable stored hash, or letting the surrogate escape each makes exactly one test fail; the file passes unchanged (12 passed).
- The new tests compare status, headers and body of the failure causes, count one verification per path including the success path, and check that the decoy hash has the same algorithm, version and cost parameters as a real hash.
- PostgreSQL 18.4 (disposable loopback container, database suffix `_e2e`), `test_login_postgres.py`: passes with the change and fails on `91effef` with 503 against 401 for an unknown organization.
- Static: `ruff check` and `ruff format --check` clean over `services/platform`, `git diff --check` clean. `mypy services/platform/src` reports 16 errors, all in `blobs/filesystem.py`, `branding/assets.py` and `branding/images.py` (`resource.setrlimit` and `os.O_NOFOLLOW` do not exist on Windows) and none in the identity files; the hosted Linux job runs the same command.
- SQLite, `identity`, `db`, `ops`, `cli`, `test_openapi.py`, `test_health.py` and `test_model_registration.py`: 776 passed, 184 skipped, 0 failed. Every skip names a PostgreSQL-only or SQLite-only reason, counted from the full list.
- PostgreSQL 18.4, `identity`, `db`, `ops` and `cli`: 945 passed, 6 skipped, 0 failed. The six skips are dialect-specific parametrizations (a case written for the other dialect is skipped), and the same six appeared before the review follow-up.
- Timing probe, medians in milliseconds, base then change: wrong password 47.2 then 54.4; unknown username 4.5 then 54.8; unknown organization 3.5 (status 503) then 54.1 (status 401); inactive account 3.8 then 54.4. The ratio of the slowest to the fastest median went from 13.42 to 1.01. An independent re-implementation of the probe gave 13.72 and 1.01. Its 150-request sample of the `Server-Timing` values gave medians between 57.1 and 57.8 ms for the four causes; the differences from a wrong password were +0.63 ms (95% bootstrap interval +0.03 to +1.49), -0.16 ms (-0.75 to +0.80) and +0.60 ms (-0.24 to +1.54), and the reviewer judged no residual difference demonstrable in process. The probe is in the appendix.
- An independent read-only review of the first commit returned approve with nits and no blocking finding; the demonstrated nits are fixed above or listed below.

## Open boundaries

- Equal in-process medians do not establish indistinguishability across a network, under load or against a patient attacker, and Argon2id time varies with the host. The responses still carry `Server-Timing: app;dur=`; it no longer depends on the cause of a login failure, but removing it from the authentication paths is a possible follow-up.
- Every login attempt, including one for an unknown account, now pays one Argon2id verification (m=65536 KiB, t=3, p=4) while holding a database connection, and for an existing organization the organization row lock. Before, reaching that cost needed a valid username; now only an organization identifier is needed, and the login form takes that identifier from the user. No rate limiting or lockout exists, so an unauthenticated caller can raise the load of an existing organization's logins and queue behind them other writers that take the same lock. Verifying the password outside that lock, or bounding unauthenticated attempts, is open work and is not done here. How many verifications the default connection pool allows at once was not load-tested.
- Whether concurrent load on PostgreSQL could still reveal that an organization exists, because an unknown one takes no row lock while an existing one holds it during the verification, was not measured; it is unchanged from the base.
- The decoy hash is created at start-up only by the production entry point. A process that builds the application another way creates it on the first missing-account request, and concurrent first requests can each create one; this is harmless but not single-flight.
- A stored value hashed with different Argon2 parameters from the current defaults, if one ever exists, would still differ in cost from the decoy; no rehash check exists.
- An organization whose stored compatibility state is invalid cannot exist under the current CHECK constraints, so the fail-closed branch is exercised by a patched validator rather than by a stored row.
- Exact-head hosted checks, browser journeys and PostgreSQL concurrency beyond the suites above are not claimed here. Manual accessibility, physical devices, installation, recovery, pilot and release gates remain separate.

## Appendix · in-process timing probe

Save it as `probe.py` beside `test_auth_api.py` (without committing it) and run `uv run python probe.py` from that directory with the platform environment. It uses the synthetic fixture of `test_auth_api.py` and measures requests made through FastAPI's test client. On the changed source it printed medians of 55.0 to 55.7 ms for the four causes.

```python
import statistics
import time

from test_auth_api import build_client

active, inactive = build_client(), build_client(active=False)
body = {"organization_id": "org-1", "username": "admin", "password": "correct horse battery staple"}
cases = {
    "wrong password": (active, {"password": "definitely wrong password"}),
    "unknown username": (active, {"username": "nobody"}),
    "unknown organization": (active, {"organization_id": "org-missing"}),
    "inactive account": (inactive, {}),
}
samples = {name: [] for name in cases}
for client, overrides in cases.values():  # one warm-up request per cause
    client.post("/api/v1/auth/login", json={**body, **overrides})
for _ in range(40):  # interleaved, so drift affects every cause alike
    for name, (client, overrides) in cases.items():
        started = time.perf_counter()
        response = client.post("/api/v1/auth/login", json={**body, **overrides})
        samples[name].append((time.perf_counter() - started) * 1000)
        assert response.status_code in (401, 503)
for name, values in samples.items():
    print(f"{name:24} median {statistics.median(values):7.2f} ms")
```
