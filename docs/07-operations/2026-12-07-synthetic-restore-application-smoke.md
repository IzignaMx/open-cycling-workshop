# Synthetic PostgreSQL restore with in-process application smoke

Date: 2026-12-07 (UTC-06). Status: **partial local synthetic evidence**;
not a complete workshop recovery, release qualification or pilot acceptance.

## Scope and identity

On the owner's Windows computer, an ephemeral Linux worker ran
`tests/operations/test_backup_postgres_integration.py` against the identified
synthetic PostgreSQL 18.4 container `ocwp-libertad-synthetic-pg-20261204`, ID
`d13016109c04005971b98e512db87768f1a48ae96eeb0f82abb9fdf86f62d01f`,
owned by label `hermes-synthetic-20261204` and bound to `127.0.0.1:5434`.
The worker used image
`sha256:2912d166f3ccc0ce2adfc107567f12ea3601db8a2ab4698152a566d38240eb40`,
whose installed dependencies are historical, not a freshly rebuilt exact-source
image. The checkout was mounted read-only and placed first on `PYTHONPATH`.

The final run used an isolated worktree at base
`223d03f779cd3906f6bfb6b947250c10a171b4a6` with one tracked modification:
this new test. Its SHA-256 was
`c303ab089047cf6912c16690d7ec3908ac56c0eb0d90814d3aaa192d01d51ba9`
after the run. No full source manifest was captured, so this identifies the
test file and base, not all ignored inputs or the dependency environment. This
receipt was added after the run. Hosted qualification of the resulting commit
is separate and is not claimed here.

## Observed outcome

The final `pytest -q -ra --tb=short -p no:cacheprovider` invocation for that file
reported **8 passed, zero failed or skipped, one dependency deprecation warning,
in 9.26 seconds**. This includes six unsafe-URL rejection cases, the separate
original database-only restore case, and one new application smoke case. The
local, gitignored log `artifacts/local-restore-smoke-20261207/pr-candidate.log`
has SHA-256 `8a09d6c1179eb2407cde09609368889f4a17940e7bc31ba22fa2f33ef7d07b6b`;
the log is not part of the repository or a hosted artifact. An earlier run on
a different dirty checkout failed while seeding a product before its parent
location was flushed; the synthetic test fixture was corrected before this run.

The smoke case migrated and seeded its own UUID-named source database with
synthetic organizations, actor and product; it obtained a valid baseline page
and verified replay of the same continuation, created and verified a real backup
bundle, and restored it to a separate empty UUID-named target. It rotated the
restored organization's dataset incarnation with the exact precondition and
verified that reusing the old precondition was refused. The in-process API on
the restored target refused the old session and pre-restore continuation,
accepted a fresh login and a fresh baseline page, returned the restored product,
and permitted its owner to read stock while another organization's request and
a missing product both returned the same 404 error code. The backup restore
function's own `application_smoke_tested` field remains false: this separate
smoke ran only afterward. Baseline records do not establish inventory sync.

After the final run, a query found no databases with the fixture's
`ocwp_backup_source_` or `ocwp_backup_target_` prefixes; the specifically named
ephemeral worker was absent. The labeled synthetic PostgreSQL server remained
running. The backup and both test databases were temporary and are not retained
as an independent reproducible restore artifact.

## Limits

This does not establish a site restore, deployed runtime, browser or PWA,
filesystem blobs, unsent browser journals, secrets/TLS recovery, offsite copies,
operator procedure, actual devices, RTO, accessibility or real workshop
acceptance. No hosted check or release is implied.
