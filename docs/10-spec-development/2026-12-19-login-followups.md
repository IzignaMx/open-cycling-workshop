# Login follow-ups · synthetic evidence receipt · 2026-12-19

## Status and scope

Partial development evidence from a Windows 11 development host for two follow-ups that the reviews of the [login anti-enumeration change](2026-12-17-login-anti-enumeration.md) (SEC-004, merged as `0fdc0b1`) left open, and for the wording corrections that the delta review of its fourth commit and merge proposed. It is not a security audit, a penetration test, release or pilot acceptance, and it uses no real workshop data. Base: `main` at `0fdc0b1`.

## Change

- Responses under `/api/v1/auth/` no longer carry `Server-Timing`. The header reported the server-side duration at 0.01 ms resolution, which removes network jitter for a caller who compares the causes of a failed login by time. Every other route keeps it, including the inventory routes, whose privacy test expects it. `X-Request-ID` is unchanged. The test is a path prefix in the middleware (`_NO_SERVER_TIMING_PREFIXES`), so an unknown route under that prefix omits the header too.
- A new password that UTF-8 cannot encode, such as a lone surrogate (valid JSON, and within the length bounds the request schema enforced), is now rejected by the `NewPassword` type with 422 and the project's validation response, which carries no `input` field. Before, creating a user, resetting a password or changing one answered 500 `internal server error` and logged an error, because `PasswordService.hash` raises on text it cannot encode. Nothing is created or changed. Accents and characters outside the Basic Multilingual Plane remain valid.
- The two login comparisons of SEC-004 (SQLite in `test_auth_api.py`, PostgreSQL in `test_login_postgres.py`) no longer exclude `Server-Timing`, so reintroducing the header under the prefix makes them fail instead of being ignored.
- The wording nits of the delta review are applied (see the last section). No migration, schema, OpenAPI or client change; the contract test passes unchanged.

## Callers of `PasswordService.hash`

- The three HTTP paths (create user, reset password, change password) take their new password through `NewPassword`, now covered.
- `create_first_owner` builds the same `CreateUserRequest` from a password file that it reads as UTF-8, and `bootstrap_admin` hashes a password read the same way. Strict UTF-8 decoding rejects an encoded surrogate (checked with Python on this host), so a password file cannot carry a lone surrogate to either of them.

## Evidence

All results are from a Windows 11 x86-64 host, Python 3.13 and `uv run`, on a worktree of `0fdc0b1` plus this change.

- RED before the changes: 4 failed and 1 passed in the two new test files. The successful login carried `server-timing`, and the create, reset and change cases answered 500 `{"detail":"internal server error"}` where 422 was expected. The test that passed checks that `/health/ready` keeps the header.
- The new tests. Nine kinds of response under `/api/v1/auth/` (successful login, wrong password, unknown username, unknown organization, an invalid body, `me`, a rejected password change, an unknown route and `logout-all`) carry `X-Request-ID` and no `Server-Timing`, while `/health/ready` keeps it. The unencodable new password is exercised on the three paths: status 422, the sentinel text absent from the body and the log, no `input` field, no log record at error level, no account created, and the administrator still signs in with the original password. A positive control creates a user whose password has accents and a character outside the Basic Multilingual Plane, and signs in with it; it passes on the previous source by design.
- Six temporary mutations, applied one at a time to a file that was restored afterwards, were each killed (the seven selected tests pass unchanged before and after): the header sent on every route; the header sent on no route; the wrong prefix omitted (`/api/v1/admin/`); the encodability check doing nothing; the check rejecting every password (killed only by the positive control); and the header sent on every route, run against the SEC-004 login comparison alone, which fails because that comparison no longer excludes the header.
- Suites on the tree of the third commit; the fourth commit changes only documentation and comments in two Python files (`router.py` and `test_auth_api.py`, whose syntax trees are unchanged). SQLite (`identity`, `db`, `ops`, `cli`, `test_inventory_http_privacy.py`, `test_openapi.py`, `test_health.py` and `test_model_registration.py`): 805 passed, 184 skipped, 0 failed. PostgreSQL 18.4 (disposable loopback container, database suffix `_e2e`; `identity`, `db`, `ops` and `cli`): 957 passed, 6 skipped, 0 failed. Every skip names a reason: on SQLite, 179 for the unconfigured PostgreSQL URL and 5 dialect-specific cases; on PostgreSQL, 6 dialect-specific cases.
- Static: `ruff check` and `ruff format --check` are clean on the seven touched Python files. `mypy services/platform/src` reports the same 16 errors in `blobs/filesystem.py`, `branding/assets.py` and `branding/images.py` (POSIX-only attributes missing on Windows) that the SEC-004 receipt lists, and none in the touched files. `prettier --check`, `git diff --check` and `scripts/ci/verify_repository.py` pass, as do 113 documentation and repository-contract tests.

## Wording corrections after the delta review

The fourth reviewer read `b5cc4ad` and the merge `96d293f` read-only and returned approve with nits and no blocking finding. Its wording nits are applied here, in the files that `main` now holds:

- "Uniform and cheaper, not an oracle" (receipt) and "equally fast for every cause" (CHANGELOG) were stronger than the 0.2 to 0.5 ms residual for an unknown organization that the same documents list. They now say that the four causes agree to within about 0.5 ms in process.
- The sentence "any such timing channel is now the only remaining one" presented an unmeasured hypothesis as fact. It now says that a lock-wait difference is a remaining candidate that the change neither measured nor equalized, in addition to the cheap-path residual.
- "Every attempt with an encodable password" is qualified with "that passes request validation": `LoginRequest` bounds the password to 1 to 1024 characters, so a longer one answers 422 before any hashing. The qualifier is in the receipt, the checklist and the comment in `router.py`.
- The receipt's review-state wording and a test comment in `test_auth_api.py` that implied the unencodable path would become "slower than the rest" under a fixed-password decoy step (it would charge every cause the same full verification) are corrected.
- The message of `b5cc4ad` says that the receipt records the limits it "measured": hashes with cheaper parameters, failures inside `verify` and the memory the decoy needs at start-up. Only the first was measured; the receipt itself says that the other two were reasoned from the code or read from the library. The published commit is not rewritten.

## Open boundaries

- Omitting `Server-Timing` removes one source of precision. It does not make the response time a caller can measure from outside equal across the causes: the cheap-path residual and the lock-wait candidate recorded in the SEC-004 receipt remain, and nothing here was measured across a network or under load.
- The omission is a path prefix. A future route that makes authentication decisions outside `/api/v1/auth/`, such as password recovery, would have to be added to the list.
- The 422 for an unencodable new password was checked for status, the absence of the input in the body and the log, and the absence of side effects; its body was not compared with other clients' expectations, and the OpenAPI document is unchanged.
- SQLite and PostgreSQL 18.4 on one Windows host with native processes. The hosted checks and an independent review of the exact head are recorded on the pull request, not here.
- The commits carry a DCO sign-off but no GPG signature, because the key's passphrase was not available to the session that created them.
