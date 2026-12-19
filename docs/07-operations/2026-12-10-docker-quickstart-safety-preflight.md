# Docker quickstart: safety audit and read-only preflight

Status: **partial, experimental; not a distribution or installation procedure**.
The standalone draft evaluated at source `43e35976221335bad5dfa58018f2c6b9d0b7a2eb`
is unsafe to run unchanged. Do not use its `start.sh` or `stop.sh` on a shared
Docker daemon. In particular, do not use it to repair an earlier attempt.

## Findings

- Both scripts hardcode `ocwp-qs-43e3597`, so separate folders can operate on the
  same containers, networks and persistent volumes. A different HTTP port does not
  isolate them. The observed daemon already had a container and PostgreSQL volume
  with that identity. The draft also assigns shared image tags.
- The first-start decision checks only one secret file and one hardcoded volume;
  partial/mismatched credentials and data can pass or become unrecoverable. Never
  regenerate credentials against existing data or infer ownership from a name.
- The draft checks for an extracted directory rather than verifying its content on
  every run; its guide inconsistently identifies the source and overstates support.
  The checksum is not a signature or provenance evidence.
- Its guide incorrectly says all data is in the folder and that deleting the folder
  uninstalls it: PostgreSQL, branding assets and Caddy state are Docker volumes.
  Losing the folder can lose secrets while those volumes remain. The draft's
  `bootstrap-info.json` existence check does not establish successful bootstrap;
  the script can save errors or leave an ambiguous interrupted operation.
- An inherited Compose profile may activate bootstrap during ordinary startup.
  The `/healthz` check can hit the SPA fallback; real API readiness must be checked
  using the API's documented `/health/ready` boundary and response.
- Secret file permissions, container user mappings, Desktop/WSL path conversion,
  access control and backup/restore need platform-specific qualification. Avoid
  printing credentials, tokens or raw Compose diagnostics into logs.

## What this change supplies

`scripts/operations/quickstart_preflight.py` is a **standalone, read-only**
diagnostic; it is not an installer, and no installer safety is asserted. It accepts only a
new candidate identity (`ocwp-qs-` plus 32 lowercase hexadecimal characters), a
loopback port, and separate absolute secret/backup paths that do not yet exist and
are outside the source tree. Each path's immediate parent must already exist as a
resolvable directory; missing or broken ancestors are refused before Docker is
called. This is a snapshot, not a trusted-root or path-replacement defense. It
invokes `docker compose --project-name ...` for
both ordinary and all-profile resolved configs, explicitly clears inherited
`COMPOSE_*`/`OCWP_*` settings, disables automatic `.env` loading and inspects
project-scoped volume/network names, per-service image references and mount
sources/targets, secret paths and port mappings. Unexpected services, inherited
mounts, explicit container names, container network-namespace reuse and custom
volume drivers/options are refused. Existing project names, labels and the three
project image tags are checked; on Windows the port probe binds the wildcard IPv4 address with
`SO_EXCLUSIVEADDRUSE` and rejects reserved or ambiguous Win32 path names. This
port check is deliberately conservative. It does not create secrets or Docker
resources, start, stop or remove anything. An ambiguous inspection fails closed.
Each Docker CLI invocation has a 15-second subprocess timeout; this is not an
overall deadline or proof of process-tree containment. Timeout and unexpected
inspection errors produce a refusal without printing raw diagnostics.

The checks are a snapshot: they do not reserve the port or project/image names,
prove secrets and existing data match, protect against a concurrent creator, or
establish the Docker context cannot change. Image tags are mutable; the shared
PostgreSQL image is not claimed absent or authenticated. Other Compose options,
filesystem aliases/ACLs, remote-daemon host paths, IPv6 and the interval after the
probe are not comprehensively qualified. Never treat a pass as authorization to
run the old scripts. Persist an installation identity atomically and bind it to
all subsequent start/stop commands; handle absent, incomplete, or mismatched
secrets/data by refusing and directing the operator to a reviewed recovery path.
This tool intentionally refuses existing paths and projects; it is not a restart,
recovery, backup, or ownership verifier.

On Ubuntu WSL2 (Linux 6.18.33.2, Python 3.14.4, synthetic `/dev/shm`), a
broken-ancestor regression first reached Docker configuration instead of refusing
the path, then passed after strict parent resolution was added. This does not
qualify Debian, daemon-visible paths, filesystem permissions or concurrent changes.

### Test portability and evidence

Default preflight tests use synthetic resolved Compose configurations and mocked
resource listings; they do not invoke Docker. They exercise the real validation,
including per-service image/mount mutations, collision names and labels, profile
handling, subprocess timeout/nonzero secrecy controls, and a subprocess refusal
with Docker unavailable. The wildcard reuse-address bind collision case is
collected on Windows and Linux; the reserved-path case is Windows-only. Symlink
cases require successful symlink creation on Linux: inability is a test failure,
not a skip. On Windows, known privilege or unsupported-operation failures skip
those cases; other errors fail. A real Compose
`config`-only check (ordinary and all profiles plus image/mount mutations) is
explicitly opt-in with `OCWP_TEST_REAL_COMPOSE=1` when running
`pytest -q tests/operations/test_quickstart_preflight.py`; it never lists or
changes daemon resources. Without the opt-in it is not collected; when opted in
with no Docker executable it is reported skipped/unavailable. On the dirty Windows
worktree, the opt-in check passed once with Docker Compose 5.8.1: both real
`config` variants and their synthetic mutations were checked, while resource
listings remained mocked. This is not a daemon or installer qualification.
Synthetic fixtures alone do not prove Compose still resolves the source file as
expected, nor do they prove a daemon is safe.

On the dirty Windows worktree based on `43e3597`, the Docker-unavailable
preflight baseline reported 24 failures, 17 passes and four passed subtests;
the repaired preflight and adjacent identity/experiment selection reported
35 passes, 12 skips (three disabled identity cases and nine Linux-only cases)
and 66 passed subtests. These are local synthetic results, not hosted CI, a
Linux full-Python worker receipt or installer qualification. The closed worker's
exact skip ledger does not include the three disabled identity tests; including
those experimental files in a candidate needs separate resolution and fresh
worker qualification. Do not enable identity merely to remove skips.

A later Docker-free run of the standalone preflight selection on Windows reported
38 passes, zero skips and 66 passed subtests. The default selection on Ubuntu
WSL2 reported 37 passes, zero skips and 62 passed subtests using Python 3.14.4,
pytest's pure-Python files from Windows, plugin autoload disabled, `/dev/shm`
temporary files and `--capture=sys`. The opt-in Compose test was not collected
or run in either selection. These are focused local results on the dirty worktree,
not a closed-worker receipt, installer qualification or release acceptance.
After adding an explicit simulated Windows privilege-error-code regression, the
same focused selections reported 39 passes and 66 passed subtests on Windows,
and 38 passes and 62 passed subtests on WSL; neither selection skipped a test.

Hosted [run 48880968600](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/48880968600)
failed on PR head `c9ccc85a0add8ce0339b93e34eb9ca841079f05c`: shard A's
full-Python report plugin aborted with `duplicate_phase` after two subtests were
reported passed. In a local reproduction, pytest emitted multiple call-phase
reports for the same parent node and triggered the same verifier error. The
retained collection and reproduction identify the collision matrix as the likely
first node, but the hosted log did not name it. The qualification verifier rejected
the incomplete full-Python receipt; it did not independently establish three
separate Python, psycopg or PostgreSQL test failures. Shard A cleanup reported
owned containers absent.

The successor replaces four subtest matrices with independently collected
parametrized cases without changing the receipt verifier. Run this test module
with `python -m pytest tests/operations/test_quickstart_preflight.py`; direct
Python execution exits nonzero rather than silently running only unittest cases.
Before that runner guard, the focused Windows selection passed 101 cases; an
isolated WSL selection passed 97. With the guard regression added, those
selections passed 102 and 98 cases respectively. On WSL, the local harness also
passed the pytest reports for all 98 cases through the repository's reporting
hook, but is not a full contained worker receipt. Exact-successor hosted CI
remains pending;
the historical failure is retained and is not erased by the local passes.

The earlier Docker-unavailable preflight selection also passed on Ubuntu WSL2 with
Python 3.14.4: 29 passes and 62 passed subtests, using pytest's pure-Python
files from the Windows project environment with plugin autoload disabled and
`--capture=sys`. An initial attempt with default FD capture failed before tests
ran because a temporary capture file on the Windows-mounted scratch filesystem
could not be truncated; it was not a test pass. This WSL run is not the closed
CI worker or a full-suite result.

The identity and Linux synthetic publication experiments are historical and
**excluded from this standalone three-file candidate**. The former disabled
identity prototype refused creation and reuse; it was not connected to Compose
or the preflight and was not an installation or restart command. An earlier
prototype published a marker before writing it completely;
its empty-folder check was racy, Windows junctions could evade symlink checks,
and mode 0600 did not establish Windows ACL safety. Directory durability after
power loss was not demonstrated. No handle-based defense against path replacement,
access-control proof, secret/database binding, or Docker context protection has
been qualified. Do not treat old markers as authorization or run the unsafe draft.
Preserve ambiguous state for a reviewed recovery procedure. The publication
experiment is not part of this diagnostic or evidence of a safe installer.

## Remaining gates before a usable package

1. Implement a new first-run/restart state machine that uses a persisted unique
   identity, verifies the exact source and secret/data pairing, excludes inherited
   profiles and protects against interrupted bootstrap. Protect against concurrent
   starts and preserve all ambiguous state; never silently regenerate secrets.
2. Package without credentials or runtime data, and test the exact unpacked
   artifact on a dedicated daemon using unique, verified project/image names,
   fresh private paths, free loopback port and a new browser profile. No resource
   removal is authorized by this change.
3. Demonstrate synthetic first start, migrations, bootstrap, API readiness, login,
   data persistence across stop/restart and safe failure/recovery behavior.
   Inspect permissions and ensure outputs contain no credentials or tokens.
4. Separately qualify backup/restore, runtime permissions, device and operating
   systems, exact-source CI, independent review, provenance and release gates.
   No Linux/macOS/Windows support, production, release or pilot claim follows
   from the preflight or this audit.
