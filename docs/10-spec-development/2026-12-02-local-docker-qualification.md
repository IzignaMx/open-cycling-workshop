# Local Docker qualification of main `85d046d` · 2026-12-02

## Source and scope

This records local evidence produced on the owner's Windows laptop with
Docker Desktop for main
`85d046d383c91f0365f716b5bb6cfd7b47fe73c4` (tree
`7a85f233866989cd5661e40ceed65b630204f18e`), a clean checkout with no source
change. The remote agent lanes that produced the earlier receipts had no
virtualization: PostgreSQL cases skipped, the production-PWA browser suite
could not run against a real API and the Compose/Docker checks were blocked.
This qualification exercises those paths on a real Docker engine. It is local
evidence for that exact source; it does not change any release, hosted,
physical or deployment gate, and it does not replace exact-source hosted CI.

Host: Docker Desktop 29.9.2 (Linux engine, WSL 2, x86_64), Node 22.19.0,
pnpm 11.17.0, Python 3.13.11, Playwright 1.64.0 with Chromium headless shell 1248. PostgreSQL is the CI image `postgres:18.4-trixie`
(`sha256:a02db8cac496f15b094798a38254f14d6e00741f709360e5e00bb6668ea31636`).
The Linux worker image was built exactly as `ci.yml` does, from
`git archive HEAD` with the workflow's embedded Dockerfile, and carries the
label `ocwp.source-tree=7a85f233…`
(`sha256:2912d166f3ccc0ce2adfc107567f12ea3601db8a2ab4698152a566d38240eb40`).
The shard identity uses a local numeric run id (`2026120202`, attempt 1);
it is not a GitHub run.

## Results

| Check                                                                        | Result                                                                                                                                              |
| ---------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| Web core (`pnpm --filter @ocwp/web test`)                                    | 1872 passed, 0 failed, 0 skipped (equals the hosted count for this source)                                                                          |
| Full-Python shard A (`scripts.ci.quote_capacity_micro --full-python`)        | 4437 collected, 4426 passed, 11 expected skips, 0 failed/error/unexpected/unrun                                                                     |
| Full-Python shard B                                                          | 2448 collected, 2401 passed, 47 expected skips, 0 failed/error/unexpected/unrun                                                                     |
| Full-Python total                                                            | 6827 passed, 58 intentional skips (hosted reference 6814 + 58; the 13 additional passes are the inventory planning-contract tests of PR #130)       |
| Shard containment and cleanup                                                | canary passed, closed network, read-only source, 0 pressure events, worker exit 0; primary and independent cleanup `verified_absent` in both shards |
| Native Windows pytest against the real database                              | 5472 passed, 74 skipped, 271 failed, 330 errors in 1055.88 s — not a pass; see below                                                                |
| Browser E2E, production PWA + pinned legacy client + API + seeded PostgreSQL | 138 passed, 9 failed of 147 in 7.5 min (1 worker, 0 retries, 0 flaky, 0 skipped)                                                                    |
| Compose smoke (`scripts/ci/local_compose_smoke.py`, no `--browser`)          | `status: passed`, 10 of 10 checks                                                                                                                   |

The shards ran against a disposable PostgreSQL 18.4 per shard
(`server_version_num 180004`, psycopg 3.3.4). Each browser phase used the
seeder `scripts/e2e/prepare_e2e_database.py` (358 synthetic users) and the
pinned old App/SW `714342c` reproduced twice with
`build_legacy_client.mjs --verify-reproducible` under Node 22.16.0 and
pnpm 11.17.0 inside the worker image. The Compose smoke ran in a Linux
container with the Docker Desktop socket, host networking and the repository
mounted at the daemon's own path for the Windows drive; its checks were
resolved Compose private ports/migration/networks, LAN Caddy configuration,
fresh-volume secret-backed migration and readiness, non-root processes and
restricted database role, first-admin bootstrap guard/login/customer creation,
PWA static delivery with backend 404 isolation, 502 without SPA fallback,
pg18 backup/restore with non-empty-target refusal, down/up retaining database
and authentication, and credential-free container logs (Docker 29.9.2,
Compose 5.8.0, x86_64).

## Classification of the local failures

- Native Windows pytest: every failure and error is an absent POSIX API on
  Windows — `os.O_DIRECTORY`, `os.O_NOFOLLOW`, `os.geteuid`/`getuid`,
  `os.killpg`, `os.pidfd_open`, `os.mkfifo`, `signal.SIGKILL`, the `resource`
  module (ten modules could not collect), "secure blob storage requires POSIX
  descriptor support", backslash separators in the public-site allowlist,
  and the 32 767-character environment-variable limit. Zero skips named
  `OCWP_TEST_DATABASE_URL not configured`: the PostgreSQL cases ran. The same
  modules pass in the Linux shards above.
- Browser E2E: eight `branding.spec.ts` journeys received 503 on the branding
  PUT because blob storage requires POSIX descriptor support on this host;
  one `legacy-client-upgrade.spec.ts` failed because the spec joined
  `PYTHONPATH` with a POSIX `:`. Both are host or test-tooling limits, not
  product defects; the 21 branding journeys pass in hosted Linux.
- Shard orchestration: failed attempts are preserved, not hidden. The first
  shard B attempt refused `serial_predecessor` because the orchestrator was
  invoked with a fresh nonce; three attempts timed out at the identity stage
  because `git status --porcelain` over the Windows bind mount took 10.3 s
  against a 5 s client budget; one healthy run at 58 % was aborted by a
  database `resource_probe` timeout while an unrelated image build ran on the
  same host. The passing runs used a clone inside a Docker volume and nothing
  else heavy on the host.

## Retained limits

Not run: the Compose smoke browser phase (`--browser`), the branding browser
journeys in a Linux browser, physical Tier 1 Windows/Android and Raspberry
Pi records, ARM64/QEMU builds, and hosted exact-source CI for this receipt.
Portability corrections for the two test/build tooling defects above are
proposed separately in
[PR #131](https://github.com/IzignaMx/open-cycling-workshop/pull/131);
locally, the affected legacy-upgrade journey passed after that change.
Logs and receipts are retained by the operator outside the repository; this
document is the durable summary. `physical_T1_T8_R01_T035_and_G1_G6` remain
open and `deployment: not_performed`.

## Exact-main outcome · 2026-12-03

Both follow-ups were squash-merged with their DCO trailers and every hosted
check green on their branches: [PR #131](https://github.com/IzignaMx/open-cycling-workshop/pull/131)
as `d3f1b1a88fad1748f083bb9545dde652c482d55a` and this receipt's
[PR #132](https://github.com/IzignaMx/open-cycling-workshop/pull/132) as
`31f0fafc5e0facadd80bd89c389a891205ed0c50`. Fresh-main CI passed for each
push: `python-tests`, `verify`, Security, Local runtime and Quote containment
microfixture. Public presentation preview passed for `d3f1b1a`; it did not run
for `31f0faf`. Runs
[47044857787](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/47044857787),
[47044851615](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/47044851615),
[47044851832](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/47044851832),
[47044851692](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/47044851692),
[47044851583](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/47044851583)
for `d3f1b1a` and
[47044878244](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/47044878244),
[47044878235](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/47044878235),
[47044878469](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/47044878469),
[47044878107](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/47044878107)
for `31f0faf`. The hosted Linux runs of `d3f1b1a` executed the legacy-upgrade
journey with the host delimiter and the public-site builder with POSIX keys;
those hosted results, not the Windows counts above, qualify that source. No
release, physical or deployment gate changes.
