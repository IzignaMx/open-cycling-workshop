# Login anti-enumeration · synthetic evidence receipt · 2026-12-17

## Status and scope

Partial development evidence for the pull request that changes `POST /api/v1/auth/login` and `PasswordService.verify`, which the change-password operation also calls. It is not a security audit, a penetration test, release or pilot acceptance.

The committed OpenAPI contract lists three operations without an authorization parameter: the login, `/health/live` and `/health/ready`. The login is the only one that accepts an organization identifier, so it is the unauthenticated surface for SEC-004 ("Anti enumeration", Phase 1 functional requirements) and for the Phase 3 threat-model rule "Login/recovery sin enumeración de cuentas" (section 7). No password-recovery endpoint exists yet, so none is covered.

## Observed on `91effef`

- Unknown organization: HTTP 503 `compatibility_state_invalid`, an error envelope that carries a request identifier, answered in about 3.5 ms. It was first seen through the API of a disposable Windows Docker Desktop installation on 2026-12-16 with a random UUID, then reproduced in process and on PostgreSQL 18.4.
- Unknown username or inactive account: HTTP 401 `{"detail":"invalid credentials"}` in about 4 ms, because the Argon2id verification was skipped.
- Existing active account with a wrong password: the same 401 in about 47 ms.

A caller could therefore tell an absent organization from a present one by status and body, and an absent or inactive account from a present one by response time. The times are in-process medians of 40 requests per cause on SQLite through FastAPI's test client, interleaved after one warm-up request each. They show the size of the gap; they are not network measurements.

## Change

- `lock_organization_if_present` locks the organization row and returns `None` for an unknown identifier. `lock_compatibility` is now that function plus `validate_compatibility`, so every other caller behaves as before.
- The login validates compatibility only for an organization that exists, so a stored invalid compatibility state still fails closed with 503 before any password work.
- Requests that reach password verification with an encodable password perform one Argon2id verification. An existing account, including an inactive one, uses its stored hash; an absent account uses the per-process `PasswordService.decoy_hash()`. Ordinary credential failures here share the 401 `invalid credentials` response; this does not cover refusals before password verification or establish equal external timing. An unencodable password fails without hashing its input; the remaining in-process difference is recorded under open boundaries.
- `PasswordService.verify` treats a mismatch as the verification itself and every other failure as work not yet paid. A stored value that Argon2 cannot use (not an Argon2 hash, a recognised header with a malformed body, a non-ASCII value, an empty string: a legacy or corrupt row) is refused without hashing, and the same password is then verified against the decoy, so the answer is not faster than a real mismatch. A password that cannot be encoded raises before hashing in both steps and is a plain mismatch. The first independent review found the unencodable password and the not-a-hash value; the second found two corrupt shapes that still answered in about 4 ms (a non-ASCII value, which the unencodable-password clause swallowed, and a recognised header with a malformed body), and this commit closes them. `administration.change_password` also calls `verify`, so a lone-surrogate current password now answers 401 there instead of an unhandled error.
- The production entry point (`cycling_workshop.runtime`) creates the decoy hash when it is imported (about 46 ms once on the development host, measured in five fresh processes at 45 to 47 ms), so the first missing-account request after a restart is not slower than the rest. Building the application with `create_app` does not pay for it; importing `runtime` does, as `test_model_registration.py` does in a subprocess.
- No migration, schema, OpenAPI or client change (the contract test passes unchanged).

## Evidence

All results are from a Windows 11 x86-64 host, Python 3.13 and `uv run`, on a clean worktree of `91effef` plus this change.

- RED before the first commit, `services/platform/tests/identity/test_auth_api.py`: 3 failed and 5 passed. The unknown-organization case answered 503 with a different body, and the unknown-username case performed 0 password verifications instead of 1.
- RED before the review follow-up, against the first commit's source: 2 failed and 10 passed. A lone-surrogate password produced an unhandled error (a 500 and an error log line) and a stored non-Argon2 value triggered 1 underlying verification instead of 2. Two further tests close gaps the review found by mutation: the decoy being created once per process, and the login failing closed with 503 before any password work when compatibility validation refuses.
- RED before the second review follow-up, against the previous commit's source: 2 failed and 15 passed. The two failures are the stored non-ASCII value and the stored recognised header with a malformed body, which triggered 1 underlying verification instead of 2 (about 5 ms instead of about 58 ms in the probe below). The other tests added in that follow-up pass on the previous source and close mutation gaps: a lone-surrogate password against an unusable stored value, the decoy not depending on `PasswordService.hash`, and a count of the Argon2 verifications underneath the service on every path.
- Eight temporary mutations of the changed code, applied one at a time to a worktree file that was restored afterwards, each make the intended test fail while the file passes unchanged (17 passed): no cache on the decoy (2 tests fail), no compatibility validation in the login (1), no decoy work for an unusable stored value (4 parametrized cases), an unencodable password escaping `verify` (2), the decoy built through `PasswordService.hash` (1), an unencodable password escaping the decoy step (2), a malformed Argon2 body escaping `verify` (1) and a wrong password also paying the decoy (1).
- The fourth commit changes no behavior. It carries tests and wording that the third review proposed and checked in a scratch copy. Its two new tests pass on the previous source and were checked here against two further temporary mutations, each killed by the intended test alone: the decoy step verifying a fixed password instead of the caller's (the test that records every `PasswordHasher.verify` outcome for a lone-surrogate password across the four causes fails, expecting the same two refused calls for each), and the production entry point not creating the decoy (the fresh-process import test fails). Both mutants had passed every earlier test.
- The new tests compare status, headers and body of the failure causes, count one verification per path including the success path, and check that the decoy hash has the same algorithm, version and cost parameters as a real hash.
- PostgreSQL 18.4 (disposable loopback container, database suffix `_e2e`), `test_login_postgres.py`: compares the status, every header except `date`, request identifiers and `Server-Timing`, and the body of each failure cause against a wrong password, as the SQLite test does (the [follow-up](2026-12-19-login-followups.md) stops excluding `Server-Timing` from both comparisons). It passes with the change and fails on `91effef` with 503 against 401 for an unknown organization, observed again with this widened comparison.
- Static: `ruff check` and `ruff format --check` clean over `services/platform`, `git diff --check` clean. `mypy services/platform/src` reports 16 errors, all in `blobs/filesystem.py`, `branding/assets.py` and `branding/images.py` (`resource.setrlimit` and `os.O_NOFOLLOW` do not exist on Windows) and none in the identity files; the hosted Linux job runs the same command.
- SQLite, `identity`, `db`, `ops`, `cli`, `test_openapi.py`, `test_health.py` and `test_model_registration.py`: 783 passed, 184 skipped, 0 failed. Every skip names a PostgreSQL-only or SQLite-only reason, counted from the full list.
- PostgreSQL 18.4, `identity`, `db`, `ops` and `cli`: 951 passed, 6 skipped, 0 failed. The six skips are dialect-specific parametrizations (a case written for the other dialect is skipped), the same six as before the review follow-ups.
- Timing probe, medians in milliseconds, base then change: wrong password 47.2 then 54.4; unknown username 4.5 then 54.8; unknown organization 3.5 (status 503) then 54.1 (status 401); inactive account 3.8 then 54.4. The ratio of the slowest to the fastest median went from 13.42 to 1.01. An independent re-implementation of the probe gave 13.72 and 1.01. Its 150-request sample of the `Server-Timing` values gave medians between 57.1 and 57.8 ms for the four causes; the differences from a wrong password were +0.63 ms (95% bootstrap interval +0.03 to +1.49), -0.16 ms (-0.75 to +0.80) and +0.60 ms (-0.24 to +1.54), and the reviewer judged no residual difference demonstrable in process. The probe is in the appendix.
- Probe of unusable stored values (same method, 30 interleaved requests per row), previous source then this change: wrong password 58.4 then 58.3 ms; stored not-an-Argon2-hash 59.1 then 59.0; stored non-ASCII value 5.2 then 59.2; stored recognised header with a malformed body 4.5 then 59.1; stored empty string 58.3 then 59.0. A lone-surrogate password took 4.0 to 5.2 ms for each of the four causes in both runs. The probe script is not committed.
- Three independent read-only reviews returned approve with nits and no blocking finding: the first of `6bf9de5`, the second of the delta `80fbe5c` and the third of the delta `f52f69a`. Their demonstrated findings are fixed above or listed below. The third commit passed its 12 hosted checks. The fourth commit applies tests and wording that the third reviewer proposed; no reviewer other than the one who proposed them had read the published commit when this receipt was written, so it is reported as not independently reviewed. Hosted checks run on the head of the pull request, not on this commit alone, and are recorded there. A fourth read-only review of that commit and of the merge `96d293f` came later (approve with nits, no blocking finding) and is recorded on the pull request; the [follow-up](2026-12-19-login-followups.md) applies its wording corrections.

## Open boundaries

- Equal in-process medians do not establish indistinguishability across a network, under load or against a patient attacker, and Argon2id time varies with the host. The responses carried `Server-Timing: app;dur=`, which exposes the server-side duration at 0.01 ms resolution and so removes network jitter for a patient caller. It did not depend on the cause of a login failure to any extent the probes could resolve. The [follow-up](2026-12-19-login-followups.md) omits the middleware's header on matching `/api/v1/auth/` paths in the default deployment; it does not establish equal external response times.
- On the cheap path (an unencodable password) the four causes answered within about 0.5 ms of each other in two row orders of 200 requests each, with the unknown organization about 0.2 to 0.5 ms faster than the other three in both orders, which is consistent with one query fewer. That residual is not equalized. A first 30-request probe showed the existing account about 1 ms slower, and the 200-request check in two orders did not reproduce it, so that gap was noise.
- Requests that reach password verification with an encodable password still incur Argon2id work. The verification holds a database connection, and holds the organization row lock when an existing organization was locked. Bounding unauthenticated attempts, moving verification outside that lock, and qualifying concurrency under load remain open.
- Whether concurrent load on PostgreSQL could still reveal that an organization exists, because an unknown one takes no row lock while an existing one holds it during the verification, was not measured. The lock behavior is unchanged from the base, which answered 503 against 401 for an unknown organization. With status and body now equal, a lock-wait difference is a remaining candidate that this change neither measured nor equalized, in addition to the cheap-path residual above.
- The decoy hash is created at start-up only by the production entry point. A process that builds the application another way creates it on the first missing-account request, and concurrent first requests can each create one; this is harmless but not single-flight. Importing the entry point also builds the hasher once, which needs the Argon2 memory (64 MiB, four lanes), so a process that cannot allocate it now fails at start-up instead of failing every login later. That was reasoned from the code and not tested under a memory limit.
- A stored value hashed with different Argon2 parameters from the current defaults, if one ever exists, would still differ in cost from the decoy; no rehash check exists. The third review measured a well-formed hash with m=8, t=1, p=1 answering a login in about 7 to 9 ms, against about 70 to 105 ms for every other cause on its host, which ran about 1.3 times slower than the development host. No code path writes such a hash, since every writer goes through `PasswordService.hash`, so it would take a legacy or foreign row.
- Closed by the [follow-up](2026-12-19-login-followups.md): `PasswordService.hash` raised for a new password that contains a lone surrogate, because the request schema only bounded its length (12 to 1024), so creating a user or changing or resetting a password with such a value failed with an unhandled error. That was demonstrated at the `hash` call, and the third review observed it through `POST /api/v1/auth/change-password` on SQLite: a correct current password with a lone-surrogate new password answered 500 `internal server error` and logged an error. It was pre-existing, reachable only after authentication, and not changed by this change (only `verify` was made total); the new-password schema now answers 422.
- A failure inside `verify` other than a mismatch is answered as a wrong password and is neither logged nor counted, so an operator cannot tell a corrupt or legacy row, or a failure of the Argon2 library itself, from a mistyped password. The base swallowed `VerificationError` the same way. That the library reports its own allocation or thread failures this way was read from its source and not demonstrated.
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
