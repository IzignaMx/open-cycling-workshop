# Open Cycling Workshop Platform · Manual Actions & Blockers Checklist

## 2027-01-01 · Custom palette backend candidate

- [x] Implement a strictly versioned v2 API with one shared profile revision,
      additive migration 0015 and exact swatch comparison in format-2 branding
      backups; guard old v1 writes while custom colors exist.
- [x] Local focused tests: 397 passed, 29 PostgreSQL-dependent skips. No
      qualification of a real database, installation or production.
- [ ] Verify the exact candidate through hosted PostgreSQL concurrency,
      migration, asset-aware restore and full CI. Confirm no regression in
      quote/adoption/recovery/readiness gates.
- [x] Prepare strict client v2 parser and explicit same-origin versioned transport;
      seven regressions failed on the exact base, 18 focused tests passed on the candidate.
      No live negotiation, runtime or editor wiring is enabled.
- [ ] Connect the v2 editor and admitted offline cache to the operational shell;
      verify legacy-client behavior and explicit mixed-server rollout fences
      before deployment. See the
      [backend specification](docs/10-spec-development/2027-01-01-custom-palette-persistence.md).

## 2027-01-01 · Custom palette preview

- [x] Build a non-submitting light/dark palette preview with closed RGB input,
      deterministic contrast adjustment and independent semantic colors.
- [x] Run local frontend core (1,922 passing) and scoped static verification.
- [ ] Qualify the exact candidate through hosted browser checks, including
      permission gating, 320px/desktop, contrast and no shared-profile write.
      Local Chromium was missing and its pinned download was unavailable.
- [ ] Implement the versioned persistence, compatibility, offline and backup/
      restore gates in the
      [custom palette proposal](docs/10-spec-development/2027-01-01-workshop-custom-palette-proposal.md).
      No real tenant, deployment or profile is configured by this increment.

## 2026-12-25 · Five test gaps the reviews found are closed

- [x] Pin five behaviours the code already had: a whitespace-only skip
      reason fails the audit gate; an unreadable pip-audit report and an
      unreadable schema revision are raised `from None`; the Caddy launch
      control's hash line must match as a whole line and its version line
      needs a space after `v2.11.7`. Each mutant survived the published
      tests and is killed now.
- [ ] Qualify the exact final candidate of this change with hosted checks and
      independent review.

This is partial local evidence, not hosted qualification.

## 2026-12-25 · Caddy launch control reads its log lines in any order

- [x] Find why the CI step "Prove inventory query privacy in both actual Caddy
      configurations" failed at random. Docker stored the shell's stderr
      refusal before `getcap`'s stdout line and the probe required one order.
      Reproduced twice in 600 local runs; `launch_control` now identifies each
      line by its content.
- [ ] Qualify the exact final candidate of this change with hosted checks and
      independent review.

This is partial local evidence, not hosted qualification.

## 2026-12-24 · Dependency advisory exception (Pillow)

- [x] Approval by the repository owner, in chat on 2026-12-24, of an exact and
      expiring exception for `GHSA-rr9w-vmjp-9cg9` in Pillow 13.0.0 until 2027-01-31.
      It covers no other advisory, package or version. See the
      [record](docs/03-security-privacy/2026-12-24-dependency-advisory-exceptions.md).
- [ ] Replace the Pillow pin with a release that contains the upstream fix and delete
      the entry and the four tests that pin it (named in the record), before
      2027-01-31. After that date the gate fails on the entry until it is deleted or
      renewed with the owner's approval.
- [x] Qualify the exact final candidate of this change with hosted checks and
      independent review. Hosted checks passed 12 of 12 on the exact head
      `37ce6b0` and the change merged as `b4c9622`; independent reviews of
      `79f6d43` and of `37ce6b0` both concluded approve with nits.

This is partial local evidence, not hosted qualification or a security audit.

## 2026-12-24 · Device clock mismatch message

- [ ] Decide whether the web client should tolerate a bounded device clock skew. Today
      any server verification time later than the device clock is refused, with no
      tolerance; since `b94565e` the login names the clock instead of the other-tab
      text. A tolerance changes what the client accepts and needs its own review (see
      the
      [architecture note](docs/02-technical-architecture/2026-10-14-isolated-server-context-adapter.md)).
- [ ] Decide whether the other-tab text should stay the default for the other non-network
      refusals when a stored session is verified: an invalid session or a principal
      change still shows it outside a real fence.
- [x] Qualify the exact final candidate of the device clock message with hosted
      checks and independent review. Hosted checks passed 12 of 12 on the exact
      head `ef125b2` and the change merged as `b94565e`; independent reviews of
      `1e8bb5d`, of `ba43215` and of `ef125b2` all concluded approve with nits.

This is partial local evidence, not hosted qualification.

## 2026-12-20 · Compose recovery exercise (synthetic)

- [x] Exercise the Compose health check on a restored older-schema database with the
      non-superuser owner. `migrate` upgraded a synthetic 0004 snapshot to 0014 with the
      original rows intact and the API became ready. Started without `migrate` the API
      stayed at 503 with the revision in its log and became ready after `migrate`
      without a restart. With PostgreSQL stopped the log named only the exception
      class. See the
      [receipt](docs/10-spec-development/2026-12-20-compose-recovery-exercise.md).
- [x] Exercise the backup bundle tools on an older-schema database. The PostgreSQL
      tool took and verified a 0004 bundle but refused to restore it. The branding
      tool refused the 0004 backup; on 0014 it backed up and verified, but was not
      tested for restore.
- [ ] Establish a compatible recovery path before relying on a 0004 bundle. The
      verified bare-dump rehearsal is not evidence that this bundle can be restored.
- [ ] Qualify the exact final candidate of this change with hosted checks and
      independent review.
- [ ] Exercise `edge` waiting on a healthy API, the `unhealthy` state after the
      allowed failures, the worker, client queues and a `load` dataset under Compose,
      on Linux and macOS, and with the bind-mount backup directory of the
      `operations` service.
- [x] Decide whether the branding bundle should check the schema revision before it
      creates its generation directory, to give a precise message and leave nothing
      behind. Done: `branding_bundle backup` now reads the revisions first and refuses
      a database that differs from this release with a precise message, creating
      nothing (see the
      [runbook](docs/07-operations/2026-10-14-backup-restore.md)). Local tests only.
- [x] Qualify the exact final candidate of the branding backup schema check with
      hosted checks and independent review. Hosted checks passed 12 of 12 on the
      exact head `d3f1806` and the change merged as `aeede33`; independent
      reviews of `b6b398b` and of `d3f1806` both concluded approve with nits.

This is partial synthetic evidence, not an installation, recovery, release or pilot
acceptance.

## 2026-12-20 · Review follow-ups (readiness and login)

- [x] Log the exception class when the readiness probe raises (for example the
      database is unreachable or the version table cannot be read). See the
      [receipt](docs/10-spec-development/2026-12-20-review-followups-150-151.md).
- [x] Pin the `Server-Timing` path-prefix boundary, the status of each
      authentication response and the 401 for a current password that cannot
      be encoded.
- [x] Qualify the exact final candidate with hosted checks and independent review:
      `d956757` passed 12 of 12 hosted checks, an independent delta review returned
      approve with nits and no blocking finding (SQLite checks and mutations, no
      PostgreSQL, recorded in the pull request description), and it was merged as
      `2885b05`.

This is partial synthetic evidence, not an installation, recovery, release or
pilot acceptance.

## 2026-12-19 · Login follow-ups (SEC-004)

- [x] Omit `Server-Timing` from responses under `/api/v1/auth/` and stop excluding
      it from the login failure comparisons. See the
      [receipt](docs/10-spec-development/2026-12-19-login-followups.md).
- [x] Answer 422, not an unhandled error, when a new password cannot be encoded
      for hashing (create user, reset password, change password).
- [x] Qualify the exact final candidate with hosted checks and independent review:
      `9cf80fe` passed 12 of 12 hosted checks, an independent review returned
      approve with nits and no blocking finding (focused SQLite checks, no
      PostgreSQL, recorded in the pull request description; an earlier review of
      `efcd801` did not complete and is not counted), and it was merged as
      `83cb597`.
- [ ] Measure or equalize what remains of the login response time as seen from
      outside: the 0.2 to 0.5 ms cheap-path residual for an unknown organization
      and a possible lock-wait difference on PostgreSQL. Neither was measured
      across a network or under load.

This is partial synthetic evidence, not a security audit, a release or a pilot
acceptance.

## 2026-12-19 · Readiness checks the schema revision

- [x] Make `/health/ready`, `ocwpctl doctor` and `ocwpctl status` refuse a schema
      behind the build's minimum revision and accept a newer one by policy. RED,
      GREEN, mutation and PostgreSQL 18.4 results are in the
      [receipt](docs/10-spec-development/2026-12-19-readiness-schema-revision.md);
      they are local evidence; the hosted checks and the independent review of the
      exact head are recorded in the next item.
- [x] Qualify the exact candidate with hosted checks and independent review:
      `6b8e942` passed 12 of 12 hosted checks, an independent delta review
      returned approve with nits and no blocking finding (focused SQLite checks,
      no PostgreSQL, recorded in the pull request description), and it was merged
      as `357770f`.
- [x] Log the exception class when readiness cannot read the version table. See
      the review follow-ups above.
- [x] Exercise the Compose health check on a restored older-schema database. See the
      [Compose recovery exercise](docs/10-spec-development/2026-12-20-compose-recovery-exercise.md):
      the API container stayed at 503 and in Docker health `starting`, and became
      ready after `migrate`. `edge` and the `unhealthy` state were not exercised.
- [ ] Decide whether a build should also refuse a schema ahead of a declared
      compatibility window. Today only a schema behind the minimum is refused.
- [ ] Align or explain the revision window of `ocwpctl cutover` (0010 to 0014)
      against `MINIMUM_SCHEMA_REVISION`.

This is partial synthetic evidence, not an installation, recovery, release or
pilot acceptance.

## 2026-12-19 · Upgrade and rollback rehearsal (synthetic)

- [x] Rehearse the 0004 to 0014 upgrade, the `downgrade` refusals, restoring the
      pre-upgrade backup and the cutover activation on synthetic data. See the
      [receipt](docs/10-spec-development/2026-12-19-upgrade-rollback-rehearsal.md).
- [x] Decide what `/health/ready` and `ocwpctl doctor` should report when the
      schema revision is behind or ahead of the binary. In this rehearsal both
      passed on the restored 0004 database, where the only login tried (the
      administrator) returned 503. Decided and implemented: a schema behind the
      build is refused and a newer one is accepted by policy; see the
      [readiness receipt](docs/10-spec-development/2026-12-19-readiness-schema-revision.md).
- [x] Upgrade a restored 0004 snapshot with the Compose `migrate` service and the
      documented non-superuser database owner (the upgrade part of the rehearsal; one
      Windows Docker Desktop host, without `edge`). See the
      [Compose recovery exercise](docs/10-spec-development/2026-12-20-compose-recovery-exercise.md).
- [ ] Repeat the rest of the rehearsal on the Compose images (the `downgrade`
      refusals, the cutover activation and the old binary on the new schema), and the
      whole rehearsal on Linux and macOS, with a `load` dataset for lock times, a
      worker and a client queue.
- [x] Exercise the current backup bundle tool (it needs `pg_dump` and `pg_restore`)
      on an older-schema database and record the refusal it gives. This release
      takes and verifies a 0004 backup and refuses to restore it, saying that the
      backup schema does not match this release; the branding bundle failed on it
      with `backup failed; incomplete generation must not be used` and left a
      generation directory without a manifest. Since the 2026-12-24 schema check
      the branding backup refuses such a database first, with a precise message,
      and creates nothing (see the
      [runbook](docs/07-operations/2026-10-14-backup-restore.md)). Local tests only.
- [ ] Define which prior schema snapshots are supported, so the migration
      preservation item below can close.

This is partial synthetic evidence, not an installation, recovery, release or
pilot acceptance.

## 2026-12-17 · Login anti-enumeration

- [x] Make unknown-organization, unknown-account, inactive-account and wrong-password
      login failures indistinguishable by status, body and verification work. RED,
      GREEN, SQLite and PostgreSQL 18.4 results are in the
      [receipt](docs/10-spec-development/2026-12-17-login-anti-enumeration.md).
- [x] Qualify the exact final candidate with hosted checks and independent review:
      `96d293f` passed 12 of 12 hosted checks, four read-only reviews returned
      approve with nits and no blocking finding, and it was merged as `0fdc0b1`.
- [ ] Qualify login behavior across a real network and under representative load,
      and decide how to bound unauthenticated work: rate limits or lockout, and
      verification outside the organization row lock. Requests that reach
      password verification with an encodable password incur an Argon2id
      verification; earlier refusals are excluded. The additional controls are
      not implemented.
- [ ] Retain separate accessibility, physical device, installation, recovery, pilot
      and release gates. This change is not acceptance for any of them.

## 2026-12-07 · PWA icons synthetic preflight

- [x] Add locally served PWA manifest icons and exercise built precache, synthetic
      Chromium offline shell and the bounded API privacy control. See the
      [preflight receipt](docs/11-device-qualification/2026-12-07-pwa-icon-synthetic-preflight.md).
- [x] Run the stacked candidate locally after the test-only checkpoint race fix
      in PR #138: 1,876 core tests passed. The earlier candidate's one failure
      remains documented; the test-only predecessor still needs hosted checks.
- [ ] Qualify the exact candidate with hosted checks and review; the base's CI
      does not qualify this candidate.
- [ ] Test real Windows installation and launch, decide client versus standalone
      distribution, and qualify its Windows 10/11 downloadable packaging.
- [ ] Qualify Debian 13 x86-64 destination, trusted LAN, authenticated offline
      behavior, recovery, physical devices and workshop operation separately.

This is partial synthetic evidence, not an installability, product, recovery,
release or pilot acceptance.

## 2026-11-27 · Spare-parts and retail inventory scope

- [x] Audit source and existing hosted receipts: connected inventory is partial;
      PostgreSQL 43/43 and native inventory 17/17 in each previous stacked
      candidate lane. No claim of real workshop stock.
- [x] Integrate the [scope refinement](docs/10-spec-development/2026-11-27-spare-parts-retail-inventory-plan.md)
      and [matrix](docs/10-spec-development/inventory-scope-plan.json) into
      existing FRs, V0.3/V0.4 tasks and description coverage; preserve V0.1 gates.
- [ ] Qualify the exact planning candidate and predecessor separately in hosted CI.
- [ ] Implement and qualify V0.3 catalog, stock by location, purchasing, counts,
      workshop consumption and applicable connected/offline contracts in canonical order.
      The [catalog command recovery proposal](docs/02-technical-architecture/2026-12-07-proposed-catalog-command-receipts.md)
      is not accepted or implemented; retain the editor exposure gate until server
      and durable client recovery are independently qualified.
- [ ] Implement and qualify V0.4 independent retail and combined sale/payment/return
      flows without a second stock issue for parts already consumed in workshop.
- [ ] Reconcile a real site's authorized opening stock/physical count and evidence
      actual device, operator and installation acceptance at the respective gates.
- [ ] Complete the site recovery drill, including deployed application, blobs,
      browser journals, secrets and operator evidence. A separate
      [synthetic in-process application smoke](docs/07-operations/2026-12-07-synthetic-restore-application-smoke.md)
      does not close the real recovery gate.

This is verified planning coverage, not completed inventory functionality or
release/deployment approval.

## 2026-11-27 · PR129 stacked qualification and retarget

- [x] Review exact stacked CI45918812340 and all six workflows for `b49f10b`,
      tested merge `799acba`, tree `556de26`. Independently inspect Python
      artifact15163982390: 6,814 passes / 58 intentional skips, disjoint shards,
      clean source and both cleanup receipts for each shard. Frontend 1,872/API one.
- [x] Independently inspect direct15164289405 and aggregate15165635222:
      147/147 each with retry/error/flake/skip zero, including branding 21,
      inventory 17, administration 16 and source-completion one. Preserve the
      bounded recovery and login/downstream receipts and their exact digests.
- [x] Retarget PR129 to merged main `ed8057b`; the clean merge tree retains
      `556de26`, matching the tested stacked head before this documentation change.
- [ ] Qualify the exact retargeted documentation successor through hosted checks
      and review before merge. The [current branding receipt](docs/10-spec-development/2026-11-27-branding-manual-recovery.md#pr129-stacked-evidence-and-retarget-to-main--2026-11-27)
      supersedes only its tested source's hosted-pending statement. Historical
      administration/CDP causes and physical, inventory-completion, recovery
      and deployment gates remain open.

## 2026-11-27 · PR128 retargeted acceptance and merge

- [x] Review `5e99f17` CI45918527486 and all six successful workflows;
      independently inspect direct15165350518 and aggregate15165367151:
      146/146 each at retry zero, with inventory 17, administration 16 and
      source-completion one. Retain the exact-source login equality observations.
- [x] Integrate as `ed8057b`, with the same candidate/tested-merge tree
      `18a1d434`. Keep the [merge receipt](docs/10-spec-development/2026-11-26-source-login-observation.md#pr128-retargeted-acceptance-and-merge--2026-11-27)
      separate from original baseline failures and later branding work.
- [ ] Inspect fresh-main CI45970597364 and its four companions, observed in
      progress. Candidate success does not qualify that later source/run.

## 2026-11-27 · PR127 exact-main outcome

- [x] Inspect main `971bdd2` CI45918169386 and all five successful workflows;
      logs report Python 6,813/58 intentional skips, frontend 1,828/API one.
- [x] Review direct15164467503 and aggregate15165455270 actual ZIPs. Preserve
      direct 145 passes plus one administration identity flaky case: expected
      workshop name, received `OCWP`, 10-second timeout, passing retry 1.
      Aggregate passes 146 without retries; inventory 17/source-completion one
      pass at retry zero in both. No global retry-free or cause/fix claim.
- The [main receipt](docs/10-spec-development/2026-11-26-inventory-workshop-scope.md#exact-pr127-main-outcome-observed--2026-11-27)
  supersedes the earlier main-pending item only; it does not reclassify historical
  failures or prequalify PR128/PR129 and operational gates.

## 2026-11-27 · Shared-branding manual recovery

- [x] Reproduce real cache-entry refusals and the missing recovery action on
      pinned baseline `5acc434`; retain native RED and source-composition controls.
- [x] Verify bounded notice/manual refresh, diagnostic preservation, stale-result
      refusal and accepted-profile controls. Preserve kernel/cache admission and
      the finite coalescer; no automatic retry or response publication on refusal.
- [x] Pass 79 branding cases (31 runtime), five composition and six shell cases;
      full frontend 1,872 and repository 228 pass, with independent review and
      relevant static checks. These selections overlap.
- [x] Pass focused native one and final 21 cases with zero retries/flakes/skips,
      including real third-GET recovery, context/journal preservation, keyboard,
      disabled action, narrow targets and retained four-theme journeys. Preserve
      source/build receipt and confirmed container/synthetic-asset cleanup.
- [ ] Qualify the exact branding successor through hosted CI. Its final branch
      base `5e99f17` is a documentation-only successor of the actual local
      baseline `5acc434`; predecessor CI45918527486 is in progress, and its
      acceptance remains separate from this branding candidate.
- The [current checkpoint](docs/10-spec-development/2026-11-27-branding-manual-recovery.md)
  does not attribute the historical administration timeout or CDP failure.
  Physical, inventory-completion, recovery and deployment gates remain open.

## 2026-11-27 · PR128 stacked evidence and retarget

- [x] Verify exact stacked CI45913487074 and all six workflows; independently
      inspect Python source/shard/cleanup receipts and both browser archives.
      Each browser phase passes 146 cases at retry zero, including inventory 17
      and source-completion one, with no flaky/skipped/error cases.
- [x] Verify safe login observations in both phases: zero main-frame navigation,
      actual response seen, body valid, issued/stored token equality and completed
      login. Preserve all earlier failures without attributing the CDP cause.
- [x] Retarget PR128 to main `971bdd2`; verify its clean merge tree matches the
      previously tested head before documentation changes.
- [ ] Qualify the exact retargeted documentation successor before merge. The
      [stacked receipt](docs/10-spec-development/2026-11-26-source-login-observation.md#pr128-stacked-evidence-and-retarget-to-main--2026-11-27)
      supersedes only the previous source's hosted-pending statement; it does not
      prequalify a later commit or close operational/physical/deployment gates.

## 2026-11-27 · PR127 retargeted acceptance and merge

- [x] Verify exact `996f0bb` CI45912843815 and all six workflows; independently
      inspect direct/aggregate archives: 146 first-attempt passes each, including
      inventory 17/17, with no flaky/skipped/error cases.
- [x] Merge PR127 as `971bdd2`, with the same candidate/tested-merge tree;
      retarget PR128 to this new main without inheriting its acceptance.
- [ ] Inspect fresh-main CI45918169386 and all four companion workflows, which
      are in progress at this observation. Preserve separate source receipts.
- The [merge receipt](docs/10-spec-development/2026-11-26-inventory-workshop-scope.md#pr127-retargeted-acceptance-and-merge--2026-11-27)
  supersedes earlier PR127 retargeted-CI-pending/unmerged statements only. The
  older stacked source-completion failure and all operational gates remain open.

## 2026-11-27 · PR126 exact-main reconciliation

- [x] Verify CI45912372086 and all five main workflows on `5ccb44f`, including
      Local runtime. Preserve Python 6,813/58 intentional skips and cleanup,
      frontend 1,817 and API-client one as source-bound results.
- [x] Independently inspect both browser ZIP metadata and parsed reports:
      direct 15162126773 and aggregate 15163220776 each report 146 passes with
      retry zero, including inventory 17/17. Retain their exact digests.
- The [receipt](docs/10-spec-development/2026-11-26-inventory-page-retry.md#exact-pr126-main-outcome-observed--2026-11-27)
  supersedes PR126's earlier main/runtime-pending items only. Candidate CDP
  failures remain historical failures; PR127/PR128 and operational gates need
  their own evidence and are not qualified by this clean run.

## 2026-11-26 · Destination login response observation

- [x] Preserve PR126/PR127 failed response-body observations and reproduce the
      predecessor natively: two passes, one failure, zero retries/skips; retain
      exact source/build provenance and safe diagnostic fields.
- [x] Observe authoring/helper RED and retain intermediate passing controls;
      these do not qualify the final observer or native journey.
- [x] Complete the bounded page observer and final focused checks: 22 observer,
      seven response-capture controls and six authoring guards. Cap actual clone
      inspection at 32 KiB and preserve independent response/token/server proof.
      Broader verification and native acceptance remain separate.
- [x] Complete independent source review and static checks; pass 1,850 frontend
      and 228 repository cases, plus eight native trials with zero retries/flakes/
      skips. Retain full authentication/server-work receipts and confirmed owned
      database absence. The original helper is unchanged; seven response controls
      pass and no separate adjacent native wrapper run is claimed.
- [ ] Qualify the exact successor through hosted CI. Predecessor PR127
      CI45912843815 remains pending at this authored checkpoint.
- The [current checkpoint](docs/10-spec-development/2026-11-26-source-login-observation.md)
  does not establish the CDP cause or fix the separate branding/administration
  incident. Product, physical, recovery and deployment gates remain open.

## 2026-11-26 · PR126 integration and PR127 retarget reconciliation

- [x] Verify PR125 exact-main CI45902761276 and all five workflow successes;
      retain 146 direct/146 aggregate browser passes as log evidence and archive
      IDs/digests as metadata. Preserve its earlier candidate administration flake.
- [x] Verify PR126 CI45903853206 and all six workflows. Independently inspect
      both browser archives: inventory 17/17 and administration 16/16 without
      retry; each full phase remains 145 passed plus one flaky login-body case.
- [x] Integrate PR126 as `5ccb44f`, with the exact candidate/tested-merge tree.
      Its [receipt](docs/10-spec-development/2026-11-26-inventory-page-retry.md#pr126-scoped-acceptance-and-merge--2026-11-26)
      supersedes historical candidate-pending and unmerged statements only.
- [ ] Inspect separate PR126 main CI45912372086 and Local runtime45912372134;
      both are in progress at this observation. Their candidate result is separate.
- [x] Review stacked PR127 CI45905913295, all six workflows, the exact Python
      shards and both cleanups, and both inventory archives (17 single-attempt
      passes each). Preserve direct 145 plus one flaky source-completion case
      separately from aggregate 146 passes without flaky/skipped cases.
- [x] Retarget PR127 to main `5ccb44f`; verify the clean merge tree equals
      the previously tested `479f430` head tree before documentation changes.
- [ ] Qualify the exact retargeted documentation successor before merge. The
      [stacked receipt](docs/10-spec-development/2026-11-26-inventory-workshop-scope.md#pr127-stacked-evidence-and-retarget-to-main--2026-11-26)
      does not prequalify a later source or prove a new CI run.
- Keep login-body CDP diagnosis separate from inventory and the branding probe.
  Zero observed main-frame navigations do not establish the CDP failure's cause.
  Historical failures and all physical, recovery and deployment gates remain open.

## 2026-11-26 · Inventory workshop selection consistency

- [x] Reproduce mismatched account-only directory/reading scope and ineligible
      operational directory controls in isolated source checks; retain native
      baseline failure with 51 workshops, zero retries and four fixture passes.
- [x] Complete the bounded correction, focused GREEN and independent review;
      preserve current authority, immediate invalidation and late-response fences.
- [x] Verify the exact rebuilt PWA with 1,828 frontend tests and 17 native inventory
      journeys, all passing without retries/skips; preserve source/build receipts
      and confirm disposable database cleanup.
- [x] Verify repository contracts (227 passing) and repository verifier on the
      current candidate; retain exact hosted qualification separately.
- [ ] Qualify the exact successor through hosted checks; its base PR126 remains
      draft with CI pending and is not integrated at this authored checkpoint.
- Keep the separate branding probe's three deliberate failures and two passing
  controls distinct from the historical CI timeout: no cause attribution, fence
  relaxation or automatic retry follows from that investigation.
  See the [current checkpoint](docs/10-spec-development/2026-11-26-inventory-workshop-scope.md).
- Full inventory, physical acceptance, recovery and deployment gates remain open.

## 2026-11-26 · Explicit inventory page retry

- [x] Inspect the missing direct recovery action for failed catalog/history pages;
      preserve the ADR's live pagination, Newest/refresh reset and no-auto-retry rules.
- [x] Reproduce controller/panel and frozen native baseline failures, then pass
      25 focused cases, 1,817 frontend tests, 227 repository tests and 17 native
      cases with zero retries/flakes/skips. Native proof includes same-position
      manual recovery, independent stock receipt, keyboard/focus and narrow targets.
      Preserve source/build-bound receipts and owned database cleanup absence.
- [ ] Qualify the exact successor through hosted checks; current authority,
      invalidation and no-auto-retry boundaries remain in the
      [current checkpoint](docs/10-spec-development/2026-11-26-inventory-page-retry.md).
- Keep the known administration identity timeout, all FR inventory gaps, physical,
  recovery and deployment gates separate from this read-recovery correction.

## 2026-11-26 · PR125 scoped acceptance and merge

- [x] Verify all six candidate workflows and independently review direct and
      aggregate inventory archives: 17 cases each, every case one attempt, all
      four accessible-name/theme journeys and retained geometry checks.
- [x] Preserve aggregate browser 145 passed plus one flaky administration identity
      timeout, versus 146 direct passes. Retry 1 does not resolve its internal
      cause; no administration or retry policy changes are included.
- [x] Integrate as main `c65d54d`; 227 postmerge repository tests pass. The
      [receipt](docs/10-spec-development/2026-11-26-inventory-accessible-actions.md#pr125-candidate-acceptance-and-merge--2026-11-26)
      supersedes earlier candidate-pending fields only within its scoped evidence.
- [ ] Inspect separate main CI45902761276 when complete. Physical, complete
      inventory, recovery and deployment gates remain open.
- [x] Separately verify prior PR124 main CI45888038861 and five successful
      workflows; no failure or later source is reclassified by that receipt.

## 2026-11-26 · Inventory catalog accessible actions

- [x] Inspect missing visible-label text in the product action's accessible name
      and ambiguity for same-name products with different SKUs.
- [x] Verify the bounded visible-label/name/SKU correction: component seven,
      fixture four, core 1,806 and repository 227 pass. Frozen native baseline
      fails at the missing name; candidate passes 17/17 with zero retries/flakes/
      skips, including all four themes and keyboard product-ID selection.
      Pinned PWA build/static checks pass; independent review found no blocker.
      Source/build-bound native receipt retained and owned test-container absence confirmed.
- [ ] Qualify the exact successor through hosted checks; preserve ID-based
      selection, connected-only reads and existing grants. See the
      [current checkpoint](docs/10-spec-development/2026-11-26-inventory-accessible-actions.md).
- [x] Link the inventory feature README's browser statement to the dated November
      25 local receipt; that prior 17-case result does not qualify new source.
- Physical assistive technology, inventory, recovery, rollout and deployment
  gates remain open; no product requirement is removed.

## 2026-11-26 · Corrected PR124 acceptance and merge

- [x] Verify corrected candidate `9e8c718` CI45865062069 and all six workflows,
      including Security; preserve old failed Security45811741828 independently.
      Review exact-tree PostgreSQL phases/cleanup in artifact15141365529 and
      Security evidence15140655994. Browser counts remain log-only evidence.
- [x] Integrate as main `382fa000` with the candidate tree; 227 postmerge
      repository tests passed. See the [acceptance and merge receipt](docs/10-spec-development/2026-11-26-rest-create-id-conflicts.md#corrected-pr124-acceptance-and-merge--2026-11-26).
- [ ] Verify separate main CI45888038861 when complete. Candidate checks do not
      qualify later source; physical, stock, recovery and deployment gates remain open.

## 2026-11-26 · PR124 hosted results and Security correction

- [x] Inspect CI45811741910 and ten new PostgreSQL cases' actual phases in
      artifact15114159444; preserve five successful workflows separately from
      failed Security45811741828 and safe metadata artifact15112443031.
- [x] Verify that both Gitleaks findings refer to one public test-count value in
      two scanned commits, not credential material. Retain the original failure.
- [x] Observe scanner/policy RED, then pass all 24 canaries including changed
      value/path and other-rule controls. Precommit history scan with corrected
      policy reports zero findings at existing HEAD9921b540; it is not a scan of
      the future corrected commit.
- [x] Complete 15 native policy tests with zero skips, including all four
      mutation classes across five exact exceptions; independent review found no
      blocker. REUSE 1,150/1,150 and the 41-active-package dependency audit pass.
- [ ] Scan the exact final commit and qualify the successor through required
      hosted checks before merge; local Trivy remains unexecuted.
      No scanner disabling, broad exclusion or premature Security pass is implied.
      See the [candidate receipt](docs/10-spec-development/2026-11-26-rest-create-id-conflicts.md#pr124-initial-hosted-evidence-and-security-blocker--2026-11-26).
- [x] Separately inspect PR123 main618c445 CI45810295315 and all companion
      successes; its log reports direct/aggregate146 each without flake/retry/CDP
      markers. This supersedes PR123's historical main-pending item only.

## 2026-11-26 · REST create ID-conflict correction

- [x] Reproduce supplied customer-ID reuse returning HTTP201 then HTTP503.
- [x] Implement and locally verify stable HTTP409 conflicts across existing
      customer, bicycle and service-order REST creates, preserving original
      rows/effects, authorization, references and sync idempotency. Broad selection:
      1,763 passed/79 environment skips; native PostgreSQL 10 passed separately;
      final focused/repository 261 passed. Real HTTP smoke, API-client test/types,
      static and generated-contract checks pass; test-container absence confirmed.
- [ ] Qualify the exact successor through hosted CI. The overlapping local results
      and their limits are recorded in the [current checkpoint](docs/10-spec-development/2026-11-26-rest-create-id-conflicts.md).
- This work does not close physical, inventory, G1–G6, recovery or deployment gates.

## 2026-11-26 · PR123 candidate acceptance and merge

- [x] Qualify candidate `cb5ca69` through CI45800567229 and five companion
      workflows; direct/aggregate browsers each 146 passed without reported
      retries/flakes. Integrate as `618c445`, preserve candidate/main tree equality
      and 227 passing postmerge repository checks.
- [ ] Inspect separate main CI45810295315 when complete. Candidate success is
      not its result; the [merge receipt](docs/10-spec-development/2026-11-26-source-completion-login-document.md#pr123-candidate-acceptance-and-merge-receipt--2026-11-26)
      supersedes the old candidate-hosted-pending field only.
- Internal CDP cause remains unproven. Historical browser failures, V0.1 physical,
  inventory, recovery, rollout and deployment gates remain unchanged.

## 2026-11-26 · Destination document preservation candidate

- [x] Reproduce the native baseline response-body failure with retries zero and
      fail-stop; retain its trace and the two unexecuted planned trials.
- [x] Correct the test's duplicate destination navigation, retaining exact issued
      token/session equality and independent server readback; source guard RED
      then five authoring checks passed. Add a bounded nonsecret navigation receipt.
- [x] Complete three bounded native candidate trials and two adjacent wrapper
      journeys, all passing with zero retries; all candidate receipts show zero
      main-frame navigations and complete required login evidence. Repository
      contracts: 227 passed. Independent source review found no blockers and
      dedicated test-database container absence was confirmed.
- [ ] Qualify the exact successor through hosted CI. Internal CDP cause remains
      unproven; no original failure is reclassified. See the [current evidence](docs/10-spec-development/2026-11-26-source-completion-login-document.md).
- This is test-only. Product, physical-device, G1–G6, installation/restore,
  inventory and deployment gates remain unchanged.

## 2026-11-26 · PR122 postmerge receipt and open browser failure

- [x] Verify merged main `810a462` and fresh-main CI45549103908 job/log success:
      Python 6,770 passed/58 intentional skips, frontend 1,805, API client one;
      direct and aggregate browsers each 146 passed without a reported flaky case.
      This supersedes PR122's historical hosted-pending source status only.
- [x] Preserve candidate CI45540359069: direct and aggregate each 145 passed plus
      one flaky source-completion case; the same failure exists in the older
      baseline. See the [postmerge evidence](docs/10-spec-development/2026-11-25-project-inventory-audit.md#pr122-postmerge-evidence--2026-11-26).
- Historical investigation request: the bounded reproduction and local candidate
  evidence are now recorded in the destination-document section above. The
  intermittent `Network.getResponseBody` internal cause remains unknown; the clean
  postmerge run does not resolve it. Hosted successor qualification remains open.
- Physical T1–T8/R01-T035, G1–G6, actual stock reconciliation, installation restore
  and operational deployment remain open. No device or operator gate is closed
  by these hosted results; no production change is introduced here.

## 2026-11-25 · Current project and inventory audit

- [x] Inspect merged PR121/main `3d11bbd` and reconcile the current documentation
      pointers. See the [source inventory and evidence boundary](docs/10-spec-development/2026-11-25-project-inventory-audit.md).
- [x] Complete local inventory verification: initial suite 456 passed/64 skipped;
      dedicated PostgreSQL read proof 43 passed and command/migration/authority
      selection 104 passed, both with zero skips. These groups overlap. Native
      browser: 17 passed with zero retries. Repository contracts: 226 passed. Synthetic
      database container absence was confirmed after cleanup.
- [ ] Qualify the exact successor through hosted CI and independent review; historical
      CI44692144993 covers the earlier `491ac31d` tree only. Merge metadata is not
      fresh-main runtime qualification. Exact-main CI44997636297 and runtime44997636334
      report success in separately inspected Actions metadata; archives were not revalidated.
- [ ] Supply actual Windows/Android equipment and operator evidence for T1–T8
      and R01-T035; identify the installation target, trusted origin and proven
      restore before any operational deployment can be claimed.
- Inventory software is partial: mounted commands/connected reads exist, while
  write UI, offline inventory, purchasing/POS and full stock acceptance retain
  their planned scope. No real workshop stock count was inspected.
- Earlier sections preserve dated checkpoints, including then-pending publication
  and test requests. This summary does not mark those historical failures passed
  or close G1–G6, physical, capacity, recovery or quote activation gates.

- [ ] Preparar la [ficha Windows/Android](docs/11-device-qualification/2026-11-19-windows-android-preflight.md): propuesta no calificada, preflight de lectura y condiciones de ensayo. No instala ni sustituye T1–T8/G1–G6.
- [ ] Retomar sólo con equipo y operador: [acciones manuales aplazadas del piloto Windows/Android](docs/11-device-qualification/2026-11-20-windows-android-manual-actions.md). La evidencia CI no cierra las pruebas físicas ni autoriza el despliegue.

- [x] Qualified the independent-client inline reception route interruption and causal trace/receipt on exact main `13a9afb3`, CI `44505545387` attempt 1 (143 direct cases, retry zero). See [scope and evidence](docs/10-spec-development/2026-11-19-isolated-reception-route.md). Socket-drop is a synthetic API transport interruption, not Internet/LAN or physical LIBERTAD qualification. Keep G1–G6 open and reuse the existing equipment/origin sheet and safe T1–T8 protocol.

## 2026-11-19 · Reception phase observations

- [x] Qualified the three-reception App/server measurement and independently reviewed
      its successful trace/receipt: main `06dc8f8d`, CI `44472900336`, 3/3 receptions
      and 142 direct browser cases with retry zero. Hosted timing is descriptive,
      not physical LIBERTAD acceptance; the separate isolated-route result is recorded above.
- [ ] Identify actual LIBERTAD hardware, trusted authorized test installation and
      restore evidence before scheduling a physical reception trial. Do not infer
      readiness from CI, small samples or historical IndexedDB benchmarks.
      See [measurement boundaries and decision card](docs/10-spec-development/2026-11-19-reception-phase-measurement.md).

## 2026-11-18 · Source completion and genuinely new destination work

- [x] Qualified the actual App/server journey: recover UNSENT in A, confirm applied
      outcome on server, then independently authenticate B and author distinct new
      work with no copied local journal/capture. Main `95813a35`, CI `44254219936` passed.
- [x] Independently reviewed successful trace/receipt, exact source history and
      complete private server feed for PR115/main `95813a35`. This is native
      synthetic evidence, not physical acceptance; see the linked scope record.
- [ ] Decide protected entry/auth/coexistence/recovery under the proposed ADR before
      any real transition. No selector, migration, retirement or deployment here;
      G1–G6 and physical LIBERTAD acceptance remain open.
      See [scope](docs/10-spec-development/2026-11-18-source-completion-new-work.md).

## 2026-11-16 · Synthetic origin and artifact admission

- [ ] Qualify actual old/current App/SW in one context on distinct origins; prove
      historical maintenance ran while current bytes, journal and TTL stayed intact.
- [ ] Verify exact-artifact admission rejects old/mixed/corrupt replacements and
      serves immutable bytes despite later disk changes. This is test-host evidence.
- [ ] Approve a transition ADR and implement lossless concurrent-writer handover,
      privacy and production artifact-floor enforcement before enabling the selector.
      G1–G6 remain open; no deployment or new-format writes are authorized here.
      See [scope and next steps](docs/10-spec-development/2026-11-16-capture-origin-admission.md).

## 2026-11-15 · Injected browser crash capture recovery

- [x] Distinguish qualified graceful restart from injected main-thread crash.
- [ ] Qualify the new old/current native crash scenarios on the exact candidate;
      local authoring/collection is not execution. Never bypass local restrictions.
- [ ] Require owned-process inventory/group/session absence before reopening or
      deleting the synthetic profile. Any survivor or uncertainty retains it;
      no post-crash kill/close fallback or process-containment claim.
- [ ] Verify separate PROTECTED metadata and absent payload, UNSENT bytes, journal
      and unchanged absolute TTL; keep G1–G6 and selector activation separate.
      See [scope and limits](docs/10-spec-development/2026-11-15-capture-process-crash.md).

## 2026-11-15 · Persistent-profile capture process restart

- [x] Distinguish hosted PR107 page reload evidence from real process restart.
- [x] Preserve failed tracing and offline-navigation CI evidence; pin corrected
      engine and isolate historical frozen dependencies without relaxing hashes.
- [ ] Execute the engine diagnostic plus two graceful restart scenarios on an authorized runner,
      with verified process exit, same profile and offline-from-launch evidence.
- [ ] Complete G1–G6 separately. No crash, handover, migration, rollback-floor or
      selector activation is established by these independent artifact controls.
      See [scope and evidence](docs/10-spec-development/2026-11-15-capture-process-restart.md).

## 2026-11-13 · Actual capture App/SW offline reload

- [x] Keep v1 writes and scope the next proof to exact historical/current App builds.
- [ ] Qualify native offline page reload, SW navigation, draft and journal controls
      on this exact candidate. Local browser launch remains unavailable, not bypassed.
- [ ] Complete G1–G6 separately. No process restart, migration, old-client exclusion
      or selector activation is established by this bounded test. See
      [scope and evidence](docs/10-spec-development/2026-11-13-capture-app-reload.md).

## 2026-11-13 · Isolated native capture boundary harness

- [x] Complete harness/source validation and independent review: frontend 1,527,
      harness controls 16, repository 207 and production isolation 2 pass;
      lint/format/types and both builds pass. Three native cases collected only.
- [ ] Execute three native reducer/storage scenarios on an authorized runner.
      Local Chromium launch failed with socket Operation not permitted; no bypass.
- [ ] Independently qualify actual cc18a203 App/SW and G1–G6. Reducer plus current
      database class is not the historical application. No format/selector or
      origin migration is activated. See [scope](docs/10-spec-development/2026-11-13-capture-native-harness.md).

## 2026-11-13 · Historical reader exclusion and rollback boundary

- [x] Keep exact-v1 production writes; record why epochs, revocation, new markers,
      SW updates and schema bumps do not exclude historical same-origin code.
- [x] Complete local decision/counterexample checks and independent review:
      frontend 1,511, kernel 25 and repository 206 pass; lint/format/types pass.
      Strategy is delivered; technical reader exclusion remains unresolved.
- [ ] Close G1–G6 with an accepted transition ADR, actual cc18a203 App/SW native
      rehearsal, lossless handover/restore, privacy/cleanup and rollback-floor proof.
      New-origin isolation is proposed, not approved or implemented. Do not purge
      drafts, reset TTL, force reload or activate the selector to bypass this gate.
- Current safe action is v1/shared-origin operation. No operator migration or
  deployment is requested. See [decision and measurable gates](docs/10-spec-development/2026-11-13-capture-rollout-boundary.md).

## 2026-11-12 · Preventive draft compatibility baseline

- [x] Pin actual historical reader bytes and reproduce the unsafe v8/v9 reopen
      and unknown-payload deletion counterexamples. No version-bump shortcut.
- [x] Observe five preservation/refusal/TTL/clock/leave RED regressions, then implement
      the bounded reader; all production draft writes remain exact v1.
- [x] Finish local aggregate and independent review: 21 passed, zero failed,
      five environment blockers; frontend 1,505; Python 6,113 plus 685 environment
      skips. Preserve exact source and receipts in the durable review archive.
- [ ] Obtain exact-source native/browser evidence and publication authority.
- [ ] Before any future payload/selector activation, prove exclusion of readers
      older than this compatibility baseline and document the minimum rollback
      version. This is not solved by this preventive reader change alone.
- Existing physical/restore/capacity/quote gates remain open; no operator action
  is requested now. See [evidence](docs/10-spec-development/2026-11-12-capture-format-compatibility.md).

## 2026-11-12 · Saved-order associated identities

- [x] Verify PR102 main and reproduce missing readback with runtime/UI RED cases.
- [x] Finish local aggregate and independent source review: 21 checks passed,
      zero failed, five environment blockers; frontend 1,483; Python 6,112 passed
      and 685 environment skips. Preserve source-bound commit/bundle/receipts.
- [ ] Obtain exact-candidate native/browser evidence and publication authority.
- Existing-bicycle intake remains blocked on safe mixed-version draft recovery:
  Dexie v8 can reopen v9, and the old sweeper rejects unfamiliar draft shapes.
  This is not solved by a database version bump; no operator action is requested.
- Physical, restore, capacity and quote gates stay open. The historical branding
  timeout remains unresolved. See [scope/evidence](docs/10-spec-development/2026-11-12-order-associations.md).

## 2026-11-12 · Optional transition notes

- [x] Verify fresh PR101 main source, select existing optional-note handoff, and
      reproduce seven owner/normalization plus four view failures before the fix.
- [x] Prove bounded draft ownership, actual App wiring, navigation/unload guards,
      local commit/unknown handling, duplicate exclusion and saved offline reload
      with fake-IDB. This does not qualify native browser persistence.
- [x] Finish exact-candidate local qualification and final independent review:
      aggregate 21 passed, zero failed, five environment blockers; frontend 1,455;
      Python 6,111 passed with 685 environment skips. Native evidence is pending.
- [ ] Obtain specific publication authorization and exact-source hosted/native
      browser evidence before integration. Physical T1–T8/R01-T035, M2/capacity,
      actual restore and quote activation remain open. No new operator action is
      required. The original branding timeout remains unresolved.
- PR101 main CI43167845835 qualifies the baseline only, not this new source.
  See [scope and evidence](docs/10-spec-development/2026-11-12-transition-notes.md).

## 2026-11-12 · Saved order intake readback

- [x] Reproduce missing intake readback with six failing component cases, then
      pass 54 focused cases and a full-runtime fake-IDB offline reload case.
- [x] Complete local aggregate: 21 passed, zero failed, five environment blockers;
      Python 6,102 plus 685 environment skips, frontend 1,433, focused 56 and
      repository 202. Independent source review accepted after correcting the
      desktop actions-column placement; native layout remains unverified.
- [ ] Obtain specific publication authorization and exact-source hosted/backend
      browser evidence before integration. The offline lifecycle assertions are
      authored, not native-browser persistence proof.
- PR100 main acceptance belongs only to the baseline. The original administration
  identity timeout remains unresolved. Physical T1–T8/R01-T035, M2/capacity, real
  restore and quote activation remain open. No new operator action is required by
  the read-only UI. See [scope and evidence](docs/10-spec-development/2026-11-12-order-intake-readback.md).

## 2026-11-11 · Rebuilt inventory catalog page filter

- [x] Verify fresh clone against PR99 main6a81c90; preserve original failed runs.
- [x] Reconstruct the bounded page-local name/SKU filter after loss of unpublished
      commit25684a5. Old checks do not qualify this new source.
- [x] Complete fresh local qualification: aggregate 21 passed, zero failed, five
      blockers; Python 6,101 plus 685 environment skips, frontend 1,425, inventory
      54 and repository 201. Independent review plus 11 focused tests passed.
- [ ] Obtain exact-candidate hosted/browser evidence before conditional integration
      authorized by the user. Retain initial shallow-clone legacy-build failure.
- [ ] Prove actual filter lifecycle and four-theme accessibility in a permitted
      browser environment with a dedicated E2E database. Do not bypass restrictions.
- Physical T1–T8/R01-T035, M2/capacity and real restore remain open. See
  [scope/evidence](docs/10-spec-development/2026-11-11-inventory-page-filter.md).

## 2026-11-10 · PR99 browser assertion follow-up

- [x] Preserve CI42894474317 direct-browser failure: 133 passes, four structural
      theme failures from a page-wide selector matching filter option plus badge.
- [x] Scope only the unchanged state-visibility assertion to the named order list;
      preserve all touch, color, reflow, screenshot and keyboard assertions.
- [ ] Qualify the corrected source in its own hosted CI before integration.
- Inventory expiry repetition was skipped; its incomplete evidence is downstream,
  not an independently reproduced inventory defect. No failed workflow rerun.

## 2026-11-10 · Local order filters

- [x] Add exact state and priority filters to the existing local queue with reset,
      combined search and unchanged runtime protection. RED: five failures/four
      controls; focused 48 and frontend 1,418 pass; repository contracts 200 pass.
- [x] Complete independent source review without blocking findings.
- [x] Complete corrected aggregate: 21 passed, zero failed, five environment blockers;
      Python 6,100 passed and 685 environment skips.
- [ ] Qualify the new browser journey against this candidate. It is collected/typechecked, not
      executed; local Playwright Chromium executable is missing.
- [ ] Obtain exact-candidate hosted qualification before any integration claim.
- PR98 is integrated and its fresh-main receipt supersedes the historical pending
  items below only for that baseline. Original main failure remains unexplained.
  Physical T1–T8/R01-T035, capacity/M2, real-data restore and deployment remain
  unqualified. [Evidence](docs/10-spec-development/2026-11-10-local-order-filters.md).

## 2026-11-10 · PR98 automatic-sync test completion

- [x] Preserve PR98 CI42572334394 attempt one as failed. Its direct frontend
      invocation identified `controller.test.mjs:1066`, expected `synced`, observed
      `syncing`; 1,402 passed and one failed. The later 1,403-pass aggregate frontend
      result does not cancel that failure. Browser, kernel and repetitions were skipped.
- [x] Verify full source-bound Python/PostgreSQL 6,725 plus 58 exact skips and both
      shard cleanups; auxiliary runtime/security/microfixture passed within scope.
- [x] Reproduce delayed completion, preserve all assertions and correct waiter
      cleanup. Eight focused and 1,409 frontend cases pass; deliberate old-wait,
      early-failure and timeout controls fail as expected without unhandled activity.
- [x] Finish independent review (161 controller cases) and full local aggregate:
      Python 6,099 plus 685 environment skips, frontend 1,409/API one, 21 checks
      pass and five environment blockers. Final repository contracts: 199 passed.
- [ ] Publish the necessary correction in the already authorized PR98, qualify
      its new source, and integrate only after review and all checks pass. Fresh
      main verification remains separate; no rerun or acceptance is inferred.
- Original main CI42556226651 has an unknown case/cause, still not resolved.
  Physical T1–T8/R01-T035, M2/capacity, deployment and real-data restore remain
  unqualified. [Follow-up record](docs/10-spec-development/2026-11-10-frontend-sync-completion.md).

## 2026-11-09 · Frontend diagnostics and unresolved main failure

- [x] Integrate PR97 only after review and all PR checks passed. Its exact reviewed
      tree is now main ba831f8; this supersedes historical publication-pending
      entries only for that integration, not main qualification.
- [x] Preserve failed main CI42556226651 attempt one: aggregate 26/27; second
      frontend invocation 1,402 passed/one failed. The 4,000-character output tail
      lost the failing case. Two local 1,403/1,403 passes do not resolve its cause.
- [x] Prepare and validate bounded private-data-safe frontend diagnostics: Python
      6,098 plus 685 environment skips; frontend 1,403/API one; 21 checks pass,
      five environment blockers. Independent review accepted; process pass/fail
      remains authoritative. Original main failure is not resolved.
- [ ] Obtain specific authorization before publishing a new diagnostic candidate.
      Main remains failed; no workflow rerun or new acceptance is inferred.
- Physical T1–T8/R01-T035, M2/capacity, deployment and real-data restore remain
  unqualified. Evidence: [bounded record](docs/10-spec-development/2026-11-09-frontend-diagnostic-retention.md).

## 2026-11-08 · Order transition attribution

- [x] Reconcile accepted PR96 main and select bounded author/date/source display
      under the user's multi-user workshop request; FR-SVC-016/R02-T013 stays partial.
- [x] Inspect timestamp/actor provenance and existing scoped history. Local records
      include attempts, not necessarily pending or server-accepted transitions.
- [x] Complete RED/GREEN, final local checks and independent review: Python 6,070
      plus 685 environment skips; frontend 1,403/API one; 21 aggregate checks pass,
      five environment blockers. Independent 64 focused checks pass. Baseline
      results are not candidate proof; browser/PostgreSQL remain unqualified.
- [ ] Obtain specific publication authorization before opening a new PR, then
      qualify the candidate in its own hosted/browser environment.
- Author identifiers are not mechanic assignment or resolved names. No IAM lookup,
  new permission, schema, API, notification dispatch or deployment is included.
  Physical T1–T8/R01-T035, M2/capacity and real-data restore remain unqualified.
  Evidence: [bounded record](docs/10-spec-development/2026-11-08-order-transition-attribution.md).

## 2026-11-08 · PR96 accepted main baseline

- [x] Fresh main 3534fdd5/tree 5c6491a6 passed CI42459836502: Python 6,696 plus
      58 intentional skips, frontend 1,356/API one, aggregate 27/27; direct and
      aggregate browser 136/136 each, all single-attempt. Repetitions 20/9/5/10 and
      kernel 14 passed; all ten checks/four workflows passed on attempt one.
- [x] Independently check source, complete coverage, container cleanup and artifact
      sizes/digests. Browser structured reports were inspected, not pixels/videos/
      traces; build-resource cleanup was not assessed.
- The [PR96 receipt](https://github.com/IzignaMx/open-cycling-workshop/pull/96)
  supersedes historical customer-edit publication/CI blockers below only for that
  accepted main. It does not qualify the new attribution candidate or physical gates.

## 2026-11-08 · Independent existing-customer editing

- [x] Explicit user decision permits name/email/phone editing as a bounded
      prerequisite while V0.1 remains partial; FR-CUS-003/R02-T001 stays partial.
- [x] User selected memory-only unsaved edits; restore original creation/order
      recovery and remove the unpublished experimental schema/channel extension.
      User confirms no versions are installed or in production.
- [x] Complete chosen memory-only local validation: Python 6,069 plus 685 environment
      skips; frontend 1,355/API one; 21 aggregate checks pass and five environment
      blockers remain. Independent review 39+4 passed; saved updates stay durable.
- [ ] Execute the affected genuine browser/PostgreSQL journeys in separately
      authorized CI. Native Chromium fails before app loading with socket EPERM,
      even through the permitted escalated path; no bypass is used.
- [ ] Obtain new publication authorization before pushing/opening a PR. PR95's
      authorization and accepted main do not qualify or authorize this candidate.
- Physical T1–T8/R01-T035, M2/capacity, deployment and real-data restore stay
  deferred/unapproved. Evidence: [bounded record](docs/10-spec-development/2026-11-08-customer-editing.md).

## 2026-11-08 · PR95 accepted main baseline

- [x] Fresh main 463ac45d/tree 6b289f20 passed CI 42424473619, Python 6,695 plus 58
      exact skips, frontend 1,299/API one and aggregate 27/27. All ten checks in
      four workflows passed on attempt one. The [PR95 receipt](https://github.com/IzignaMx/open-cycling-workshop/pull/95)
      supersedes the historical inventory publication/qualification entries below
      only for that exact source. Large browser archives remain uninspected.
- This baseline is not evidence for the new customer-edit candidate or physical
  acceptance.

## 2026-11-07 · Retained inventory pagination tests

- [x] Retain a bounded deterministic selection under normal pytest discovery,
      validate scope/order/cursor and read-only snapshots, and demonstrate test
      sensitivity using temporary fault injection without production edits.
- [x] Complete current local verification: four new inventory tests, nearest
      inventory 456 passed plus 64 environment skips, full Python 6,068 passed
      plus 685 environment skips; independent source review and 199 checks passed.
- [ ] Obtain applicable publication authorization and qualify any published
      candidate separately. PR94 acceptance does not qualify these new tests.
- Physical T1–T8/R01-T035 remain deferred, not accepted. No capacity/M2,
  deployment, real-data restore or complete V0.1 acceptance follows.
  Evidence: `docs/10-spec-development/2026-11-07-inventory-regression-retention.md`.

## 2026-11-07 · PR94 accepted main baseline

- [x] Main 6930675b / tree ef4feabd passed CI42096624558: Python 6,690 plus
      58 exact skips, all 169 text and eight PostgreSQL cases; frontend 1,299,
      API one, aggregate 27/27, browser 133 direct/133 aggregate, repetitions
      20/9/5/10, expiry ten and kernel 14. All ten checks/four workflows passed
      on attempt one.
- Historical independent source/cleanup/receipt and small artifact digests were
  checked. Large browser archives remain uninspected. The [PR94 receipt](https://github.com/IzignaMx/open-cycling-workshop/pull/94)
  supersedes its source-stage pending entries below only for that exact accepted
  main. It does not qualify this new test-retention candidate or physical gates.

## 2026-11-05 · Workshop text admission

- [x] Probe new boundaries: branding/blob 29 passed; session controls 16 passed.
      Eight duplicate-Authorization policy assertions are not confirmed defects.
- [x] Reproduce NUL admission and legacy-sync surrogate encoding failure using
      synthetic fixtures. Offline psycopg adaptation rejects unpersistable text;
      the pre-execute hook is simulation, not real PostgreSQL/HTTP-status proof.
- [x] Complete local targeted correction: 169 new cases passed; independent
      review accepted with 22 extra probes and exhaustive Unicode guard checks.
      Static/contracts and repository 194 passed. Preserve replay/authority,
      strict canonicalization and unknown metadata compatibility.
- [x] Complete final Python: 6,063 passed, 685 environment skips, 12 warnings.
      Production/tests remained frozen; repository 194 and regressions 169 are
      rerun after the final receipt. Frontend/browser were not repeated.
- [ ] Run new genuine PostgreSQL cases in authorized hosted CI without exemptions.
- [ ] Obtain applicable publication authorization and fresh candidate acceptance.
- No physical, real restore, M2/capacity or deployment acceptance follows.
  Evidence: `docs/10-spec-development/2026-11-05-workshop-text-admission.md`.

## 2026-11-05 · PR93 accepted main baseline

- [x] Main 7e768ee3 / tree e5ba83b6 passed CI42071971585: Python 6,512 plus
      58 exact skips, all 85 parser cases; frontend 1,299, API one, aggregate
      27/27, browser 133 direct/133 aggregate, repeats 20/9/5/10, expiry ten and
      kernel 14. All ten checks/four workflows passed on attempt one.
- Independent source/cleanup/receipt and small artifact digests verified; large
  browser archives remain uninspected. Historical parser pending entries below
  are superseded only for that accepted source, not this new text correction.

## 2026-11-05 · Unambiguous backup manifests

- [x] Reproduce ambiguous duplicate JSON names and add bounded rejection before
      runner/engine/asset effects. RED 62 failures / 23 controls; GREEN 85 cases.
      Nearest operations 195 and independent 25 probes passed. Preserve version-1
      writer compatibility, CLI and unique additive PostgreSQL metadata.
- [x] Complete local Python: 5,893 passed, 677 environment skips, 12 warnings;
      static/types/contracts passed. Independent code and wording review accepted.
      Repository 193 and nearest operations 195 are rerun after the final receipt.
      Frontend runtime/build/browser are not repeated for this parser-only change.
- [ ] Obtain applicable publication authorization and fresh hosted evidence.
- No actual backup/restore or PostgreSQL command was executed in these probes.
  Mocks do not close OPS-GATE-006. Physical T1–T8/R01-T035, capacity, M2,
  SPENT40927223929, UNKNOWN41011497919 and Pages remain unchanged.
- Evidence: `docs/10-spec-development/2026-11-05-backup-manifest-duplicates.md`.

## 2026-11-05 · PR92 accepted main baseline

- [x] Main fb7b9ce9 / tree 505314da passed CI42013294946: aggregate 27/27,
      Python 6,426 plus 58 exact skips, including six new PostgreSQL cases;
      frontend 1,299, API one, browser 133 direct/133 aggregate, repeats20/9/5/10,
      expiry ten and kernel 14 single-attempt passes. All ten main checks passed.
- Runtime, Security and microfixture also passed. Bounded receipts and small
  artifact digests were independently checked; large browser archives remain
  uninspected. Earlier PR92 pending entries are superseded for that source only,
  not acceptance for this new parser hardening.

## 2026-11-05 · Create-location validation

- [x] Reproduce 12 invalid-location REST/sync failures with real signed sessions.
      No cross-organization writes. Add a shared tenant-qualified location check
      after writer admission and authorization; preserve unexpected DB failures.
- [x] Complete final local verification: Python 5,807 plus 677 environment skips,
      frontend 1,299, API one; static/contracts/build passed. Independent 382 plus
      five probes passed. Final regressions 41 plus six explicit PostgreSQL skips;
      these six must run in hosted shard a, with no skip-ledger exemption.
      Repository 192 and final regressions are rerun after the receipt.
- [ ] Obtain new publication authorization and fresh hosted qualification before
      integration. Local PostgreSQL/browser availability is not implied.
- Physical T1–T8 remain deferred, not accepted. Capacity, M2, deployment,
  R01-T035, SPENT40927223929, UNKNOWN41011497919 and Pages remain unchanged.
- Separate backup parser duplicate-key observation is not fixed by this change;
  unknown-field compatibility is ambiguous. No real restore/exploit demonstrated.
- Evidence: `docs/10-spec-development/2026-11-05-location-create-validation.md`.

## 2026-11-05 · PR91 accepted main baseline

- [x] Main 79994caf / tree 1de52d45 passed CI41995029739: aggregate 27/27,
      Python 6,378 plus 58 exact skips, frontend 1,299, API one, browser 133
      direct/133 aggregate, repeats 20/9/5/10, expiry ten and kernel 14.
      Runtime, Security and microfixture passed that exact source.
- Independent bounded receipts and small artifact digests passed. Large browser
  archives remain uninspected. Prior PR91 pending snapshots below are superseded
  for that source only, not acceptance for the new location-validation change.

## 2026-11-05 · Autonomous testing and workshop read boundaries

- [x] Reproduce and locally correct nested bicycle cross-location disclosure,
      five expected read denials returned as 500, and missing HTTP no-store.
      Tests-first: authorization seven RED failures; privacy 52 RED failures.
      Final focused matrices 25 and 59 passed; independent review 175 plus 18
      ASGI probes passed. No schema, role, session or persistence change.
- [x] Run 36 additional seeded offline/capture transaction tests. Fake IndexedDB
      and in-process reopen only, not native disk or power-loss evidence.
- [x] Complete local verification: Python 5,765 plus 671 environment skips and
      12 warnings; frontend 1,299, API one; static/contracts/PWA build passed.
      Repository 191 and focused 84 rerun after final receipt. Native Chromium
      launch was blocked by socket permissions; interrupted, no native pass.
- [ ] Obtain authorized publication and fresh hosted acceptance before integration.
- Physical T1–T8 are deferred for this autonomous testing pass by current request,
  not passed or waived. R01-T035, actual installation/recovery, capacity, M2,
  SPENT40927223929, UNKNOWN41011497919 and Pages remain unchanged.
- Evidence: `docs/10-spec-development/2026-11-05-autonomous-read-boundaries.md`.

## 2026-11-05 · PR90 accepted main baseline

- [x] Main 9356d467 / tree ed606d59 passed CI41969020058: aggregate 27/27,
      Python 6,293 plus 58 exact skips, frontend 1,299, browser 133 direct/133
      aggregate, repeats 20/9/5/10, expiry ten single attempts and kernel 14.
      Runtime, Security and microfixture also passed that exact source.
- Independent bounded receipt review completed; large browser archives remain
  uninspected. This is not acceptance for the new read-boundary changes.
- Earlier PR90 source-stage pending entries below are historical, superseded for
  that source only. Preserve initial failed CI41958483575 and its limits.

## 2026-11-05 · PR90 initial native locator failure

- Preserve CI 41958483575: direct and aggregate 132 passed / 1 failed; lookup
  retried once. Aggregate 26/27 is not qualification. All repetitions skipped;
  expiry guard correctly failed. Python 6,293 + 58 exact skips independently
  verified; runtime/security/micro/DCO passed only for that initial source.
- [x] Reproduce exact-label mismatch using actual rendered component and installed
      Playwright selector/name functions. Controlled textarea content joins raw
      label text; exact textbox accessible name stays stable. This is simulation,
      not local native browser or physical IME proof.
- [x] Repair only the test locator with exact role/name and positive count-one.
      Assert the final draft value instead of re-filling it. Keep all composition,
      selection, journal, normal-Enter and submission assertions and product guard.
- [x] Revalidate corrected local source: Python 5,680 + 671 environment skips,
      12 warnings; frontend 1,299; repository 190, rerun after final stamp.
      Static/native types/collection and independent review passed.
- [ ] Obtain fresh corrected-source hosted qualification before merge.
      Large browser archives remain uninspected; physical/capacity/M2/Pages gates
      remain unchanged.

## 2026-11-05 · Customer lookup composition correction

- [x] Reproduce three composition-confirmation Enter failures in the actual picker
      handler, then pass 24 focused lookup tests with the bounded keyboard guard.
- [x] Complete local checks and independent review: Python 5,680 passed with
      671 environment skips and 12 warnings; frontend 1,299 passed; focused 24
      and independent event matrix eight passed. Static/types/contracts/build passed.
- [ ] Obtain exact-source hosted qualification. One native PWA case collected and
      typechecked, zero executed locally; Chromium socket creation was blocked.
      Docker was unavailable for local security/runtime qualification. Synthetic
      DOM events are not physical OS IME acceptance. Existing chunk warning remains.
- Preserve ordinary Enter search without order submission, busy behavior, selected
  customer and intake draft. No schema/API/storage/authority change.
- R01-T035/T1–T8, capacity, SPENT40927223929, UNKNOWN41011497919 and Pages remain
  unchanged. No seventh M2 run, deployment or physical acceptance follows.

## 2026-11-05 · PR89 accepted main baseline

- [x] Verify main d39128b in CI 41925254203: Python 6,292 + 58 exact skips,
      frontend 1,296, API 1, browser 133 direct / 133 aggregate, repetitions
      20/9/5/10, isolated kernel 14; expiry guard and aggregate passed.
- The exact-source checkout and job logs were inspected. Browser archives were
  not downloaded or byte/trace/screenshot reviewed. This does not qualify the
  changed composition handler or close physical/operational release gates.
- The earlier PR89 sections below are historical source-stage snapshots. Their
  five failed runs and unknown facts remain preserved, not current merge blockers.

## 2026-11-04 · PR89 fifth oversized refusal; local bounded streaming

- [x] Preserve CI 41901853638: fifth listeners subtype oversized observed; fourth
      subtype remains UNKNOWN. Initial prep/direct 133/lookup passed; Python 6,258 + 58 exact skips. All repetitions zero; aggregate build/browser not executed.
- No protected listener, owner, table composition or historical count established.
- [x] Replace 64 KiB per-table cap explicitly with combined 4 MiB including headers
      and LF, 16,384 logical data rows, 1,024-byte physical LF-lines excluding LF,
      4,096-byte chunks,
      and shared two-second cooperative budget. Not interruptible hard wallclock.
- Both valid tables must reach EOF before absence; unterminated line is malformed.
  Closed subcodes only, no raw values. Keep refusal and all service/handoff gates.
- Local synthetic proof: focused 101 passed, independent 304 passed. Final Python:
  5,679 passed, 671 environment skips, 12 warnings, 434.27 s, exit 0, before final
  documentation stamp. Frontend: 1,296 passed, zero failures/skips. Six repair
  paths, 25 overall. Post-stamp repository: 189 passed; docs static/format clean.
  Old-cap RED and blank-row regression/correction retained.
  No wait/retry/kill,
  actual cleanup/DB/reset, publication, CI or merge. Not an atomic snapshot or
  hosted budget guarantee. Physical/capacity/SPENT/UNKNOWN/Pages unchanged.

## 2026-11-04 · PR89 fourth refusal; local-only diagnostics

Historical diagnostics snapshot; fifth observed subtype and new local budget are above.

- [x] Preserve CI 41885869487: initial preparation accepted; direct browser 133
      passed including lookup; Python 6,243 + 58 exact skips; frontend 1,296.
- First additional preparation refused at listeners stage. No repeat executed;
  later phases skipped and expiry incomplete. Aggregate build/browser correctly
  not executed: 24 passed among 26 emitted entries, not complete qualification.
- Actual condition and owner remain UNKNOWN; the stage alone proves no actual
  listener. Do not infer an owner or perform cleanup.
- [x] Prepare optional closed listener_reason values only: oversized, malformed,
      read_error, protected_listener. No counts, addresses, IDs, raw errors or
      /proc content. Preserve 64 KiB cap, first refusal and acceptance behavior.
- Simulated local proof: eight initial RED failures, 58 wrapper + 10 CI contracts
  passed; independent 271 targeted and 1,447 equivalence cases passed. Final Python:
  5,645 passed, 671 environment skips, 12 warnings, 424.17 s, exit 0, before this
  documentation stamp. Post-stamp repository: 188 passed; docs static/format clean.
  Frontend: 1,296 passed, zero failures/skips. Six repair
  paths, 25 overall. Historical refusal subtype remains UNKNOWN. No Docker/PG/reset,
  cleanup, publication, hosted CI or merge. Physical T1–T8/R01-T035, capacity,
  SPENT/UNKNOWN and Pages remain unchanged.

## 2026-11-04 · PR89 third failure; local phase-isolation preparation

Historical phase-preparation snapshot; fourth refusal is above.

- [x] Preserve CI 41864390743: aggregate 27/27 and both browser suites 133 passed,
      lookup completed, but workflow unqualified. Python: 6,128 + 58 exact skips;
      frontend: 1,296. Sync/order repeats: 20/20; cutover: 8/9, zero retries.
- Administration repeats skipped; expiry zero of ten, guard failed closed. Do not
  accept aggregate success as a replacement for any required repetition gate.
- Counter provenance remains UNKNOWN. No production lookup defect or flaky-test
  classification follows from the READY timeout after explicit verification retry.
- [x] Prepare and review CI-only existing fixture preparation between independent
      completed phases, preserving within-case history and all counts/assertions.
      Trusted service identity and fixed destinations must be checked; TOCTOU and
      trusted-runner limits remain explicit, not hostile-host attestation.
- Mock-only local validation; no Docker/PG/cleanup execution or remote changes.
  Six guarded boundaries, four additional preparations, no retries. Existing
  initial-direct and aggregate preparations use the same guard; prior refusal or
  incomplete preparation blocks aggregate prep/browser explicitly as not executed.
  A genuine browser failure after accepted preparation is distinct. Limits:
  inspect 5 s / 16 KiB plus 1 s reap;
  two `/proc` reads of 64 KiB; DB connect 5 s / statement 2 s; preparation child
  120 s with discarded output. Not a hard host-time/disk bound. Final combined
  local counts: Python 5,630 passed, 671 environment skips, 12 warnings,
  425.66 s, exit 0, before final documentation stamp; frontend 1,296 passed.
  Post-stamp repository: 187 passed; documentation static/format checks passed.
  Wrapper strict mypy passed; legacy verifier retains 36 unchanged baseline mypy
  diagnostics, not a clean result. No actual Docker/PG/reset or hosted qualification.
  No publication, CI, merge or M2 authority here.
- Raw cutover trace/ZIP stays out of Space backups. Physical T1–T8/R01-T035,
  capacity, SPENT/UNKNOWN and Pages remain unchanged.

## 2026-11-04 · PR89 diagnostic failure; test-locator repair

Historical locator-repair snapshot; third failed qualification is above.

- [x] Preserve second CI 41847937571: 26/27 controls, not accepted. Both browser
      suites: 132 passed / 1 failed; lookup retried once. Python: 6,127 + 58 exact
      skips; frontend: 1,296. Earlier shim and broad-button failures cleared.
- [ ] Obtain all required repetitions: sync/order, cutover, administration and
      inventory expiry were skipped after direct browser failure. The always-run
      expiry guard failed on `check "skipped"`; its artifact is incomplete, with
      zero of ten expiry repetitions executed. Aggregate 26/27 is not all gates.
- [x] Validate eight bounded snapshots: page two contains the target option,
      READY/exhausted, exact baseline 51, query/name match, selection still empty.
- [x] Reproduce exact-label locator mismatch with actual rendered components and
      installed Playwright selector functions. The initial zero-count assertion
      was vacuous. This is local selector proof, not native browser execution or
      evidence of a production pagination defect.
- [x] Validate test-only named-combobox locator and positive count-one guard.
      Frontend: 1,296 passed. Python: 5,515 passed, 671 environment skips,
      12 warnings, 383.52 s, exit 0, before final documentation/correction-contract
      stamp. Post-stamp repository: 186 passed; static/format checks passed.
      Five repair paths, 19 overall; native collected/typechecked, not executed
      locally. No production lookup change is admitted.
- [ ] Complete fresh hosted qualification before merge. This source checkpoint
      performs no publication or M2 execution. Preserve both failed receipts and
      historical UNKNOWN evidence; large browser ZIPs were not downloaded.
- Physical T1–T8/R01-T035, capacity, SPENT/UNKNOWN and Pages remain unchanged.

## 2026-11-04 · PR89 initial hosted failure; bounded diagnosis underway

Historical diagnostic-stage snapshot; superseded by the second failure and proof above.

- [x] Preserve initial CI 41821564647: 25/27 controls passed, not accepted.
      Direct and aggregate browsers each reported 131 passed / 2 failed, with one
      retry for each failing case. The browser step failed; it has no continue-on-error setting.
- Python: 6,126 passed + 58 exact skips; frontend: 1,293 passed on initial tree 32542706. These partial successes do not qualify changed diagnostic source.
- [x] Identify the offline keyboard shim type error and existing broad-button
      strict-mode locator failure; narrow corrections have local proof only.
- [ ] Establish the new native lookup failure's cause, currently UNKNOWN.
      Passing local baseline and mounted App probes do not establish a hosted cause.
- [x] Prepare bounded synthetic diagnostic instrumentation without raw customer
      names/IDs. Frontend: 1,296 passed, including three diagnostic privacy/bounds tests.
      Strict web/offline/native types, lint and format passed; seven affected native
      cases collected, zero executed locally. This is not a production lookup fix.
- [x] Complete final Python: 5,514 passed, 671 environment skips, 12 warnings,
      395.12 s, exit 0, on frozen product/tests before this documentation stamp.
      Post-stamp repository: 185 passed; documentation static/format checks passed.
      Scope: ten repair paths, 19 overall versus accepted main. Coordinator approved
      this diagnostic package's publication and ordinary CI, not M2.
- [ ] Merge only after complete fresh qualification. Large browser archives were
      not downloaded; no trace, screenshot or missing-page DOM review is claimed.
- Preserve initial failure receipt and historical local proof separately. Physical
  T1–T8/R01-T035, capacity, SPENT/UNKNOWN and Pages remain unchanged.

## 2026-11-04 · Bounded local customer-name lookup

Historical pre-publication local checkpoint; current hosted failure is above.

- [x] Admit S2 local-read operability for the shipped intake picker as a bounded
      FR-CUS-002/R02-T001 prerequisite; full search and V0.2 remain incomplete.
- [x] Implement volatile name-only lookup using one existing kernel page of up to
      50 candidate IDs per action, with explicit continue/restart and honest local
      completeness. This is not a bound on all DB reads, latency or server coverage.
- Keep one in-flight lookup, replace rather than accumulate results, and retain
  at most one currently authorized selected-customer pin. Maximum 51 options.
  Selection stays explicit by ID; never automatically select the first result.
- Preserve the intake draft. Fence queries/results to exact session, capture source,
  view token and query generation; clear/mask on non-ready or missing read grants.
- No contact/ID/tag search, schema/index/API/storage/authority expansion or background
  full scan. Native behavior and fresh qualification remain pending.
- [x] Complete local verification and independent review. Publication remains
      pending coordinator confirmation of applicable user authorization.
- Final frozen-product Python: 5,513 passed, 671 environment skips, 12 warnings
  (389.21 s, exit 0), before this documentation-only stamp. Frontend: 1,293 passed;
  focused lookup: 21 independently reviewed; repository: 184 passed, rerun after
  the stamp. Static/types/build passed; existing chunk-size warning retained.
- Preserve the initial five fixture failures separately from the real two-held-digest
  branding RED/control. Existing offline activity hook fixed the race; removing
  both signals in a mutation reproduced it. No new branding authority or storage.
- Scope: 15 files. One native PWA case collected/typechecked, zero executed locally;
  native and hosted qualification remain pending.
- No publication or seventh M2 run is authorized. Physical T1–T8/R01-T035,
  capacity, SPENT/UNKNOWN and Pages remain unchanged.
- [Bounded design and plan](docs/10-spec-development/2026-11-04-local-customer-lookup.md).

## 2026-11-04 · PR88 accepted main, historical lookup baseline

- [x] Accept main 5f5c0e3e / tree a5ff0e33: CI 41810260574 passed 27/27;
      Python: 6,123 + 58 exact skips; frontend: 1,272; API: 1; browsers: 132
      direct-log / 132 aggregate; repeats: 20/9/5/10; kernel: 14; zero retries.
- Two inline-intake PWA cases, 75 invalid batch items with two valid peers and
  28 replay cases were verified. Runtime/security/micro accepted; no M2 ran.
- Large archives were not downloaded or byte/trace/screenshot reviewed. These
  results do not qualify changed lookup source. The intake section below preserves
  source-stage pending gates later resolved by separate PR88 approval and evidence.

## 2026-11-04 · Existing intake admissibility prerequisite

- [x] Admit integrity repair of already shipped bicycle/order intake under
      FR-BIK-003/R02-T002 and FR-SVC-001/R02-T005 as a documented prerequisite.
      V0.1 remains physically partial; this is not R01-T030 or V0.2 completion.
- [x] Enforce the five bicycle DB caps and priority cap, required Python-blank
      rejection and malformed intake types without changing prepared values.
- Preserve nullable-field omission/clear semantics, receipt-first replay and
  per-item server savepoints. Omitted priority defaults to normal; supplied null
  or non-string priority rejects. The frontend blank-string default stays unchanged. Invalid inline input must create no orphan bicycle or order,
  no local journal commands, and must retain the editable draft.
- Exclude REST-only order Text caps, transition notes, IDs/authority, migrations,
  new priority policy, financial commands and feature expansion.
- Four real-controller RED cases admitted one or two journal commands and cleared
  drafts. Pure backend observations are not native PostgreSQL proof.
- [x] Finish local tests and independent review; fresh runtime evidence is pending.
- Full local Python: 5,510 passed, 671 environment skips, 12 warnings (395.46 s,
  exit 0), before this documentation-only stamp. Frontend: 1,272 passed; focused
  backend: 200 passed with one existing warning; repository: 181 passed, rerun
  separately after the stamp. Static/types/build passed; chunk warning retained.
- Independent review accepted backend 200, builder/feedback 33 and actual recovery
  five; five mutation controls detected and exhaustive Unicode comparison matched.
- Scope: 25 files. Two new PWA cases / 16 file cases collected, zero executed
  locally. Collection is not native browser or PostgreSQL qualification.
- Optional bicycle omission remains supported. Local paired admission is atomic;
  server processing retains per-item savepoints, not cross-item atomicity.
- No publication, seventh M2 run or new authority is granted. Physical T1–T8,
  R01-T035, capacity, SPENT/UNKNOWN and Pages remain unchanged.
- [Design, scope matrix and plan](docs/10-spec-development/2026-11-04-intake-admissibility.md).

## 2026-11-04 · PR87 accepted main, historical intake baseline

- [x] Accept main 2f9abe5c / tree a64e063d: CI 41793841607 passed 27/27;
      Python: 6,045 + 58 exact skips; frontend: 1,256; API: 1; browsers: 130
      direct-log / 130 aggregate; repeats: 20/9/5/10; kernel: 14; zero retries.
- Named single-label email PWA, typed-field batch and 12 historical receipt-replay
  cases were verified on this main. Runtime/security/micro accepted; no M2 ran.
- Large browser archives were not downloaded or byte/trace/screenshot reviewed.
  These results do not qualify changed intake source. The customer-admissibility
  section below preserves its source-stage gates, later resolved by separate
  PR87 approval and exact-source acceptance. It is not current publication authority.

## 2026-11-04 · Customer command admissibility

- [x] Admit the bounded FR-CUS-001/R01-T030 integrity correction: new-command
      admissibility, not search or V0.2 completion.
- [x] Complete strict domain types and local backend-projection validation while
      preserving existing prepared values, normalization and PR86 length limits.
- Preserve receipt-first replay, per-item conflicts, successful valid batch peers,
  explicit null clearing versus omission preservation, and create unknown-key
  compatibility. Reject before entity/journal effects and keep editable drafts.
- [x] Complete fresh local validation and independent review; native browser and
      PostgreSQL acceptance are not established for this candidate.
- Frontend behavioral RED is retained. Fresh backend RED has 27 behavioral
  failures/68 passes. The earlier 12-failure fixture artifact raised
  NoReferencedTableError and does not count as behavioral RED.
- Local Python: 5,432 passed, 671 environment skips, 12 warnings (384.99 s,
  exit 0), before this documentation-only stamp. Final frontend: 1,256 passed;
  focused backend: 108 passed with one existing warning; repository: 178 passed
  with a separate post-stamp rerun. Static/types/build passed; chunk warning retained.
- Independent review accepted production/tests; all 1,114,112 code points matched
  the 29 Python whitespace characters and three mutations were detected.
- One new PWA case / 14 file cases collected, zero executed locally. Collection
  is not native acceptance; hosted qualification remains pending.
- No publication, seventh M2 run, credentials, schema or migration is authorized.
  Physical T1–T8/R01-T035, capacity, SPENT/UNKNOWN and Pages remain unchanged.
- [Bounded design, matrix and plan](docs/10-spec-development/2026-11-04-customer-admissibility.md).

## 2026-11-04 · PR86 accepted main, historical baseline for this candidate

- [x] Accept main 23def8f4 / tree 409a: CI 41780887753 passed 27/27; Python:
      6,004 + 58 exact skips; frontend: 1,246; API: 1; browser: 129 direct-log /
      129 aggregate; small repeats: 20/9/5/10; kernel: 14; zero retries. Runtime/security/micro accepted.
- Three customer-length PWA cases passed in the direct job log. Large browser
  archives were not downloaded or byte/trace/screenshot reviewed. No M2 ran.
- This evidence does not qualify changed admissibility source. The field-limit
  section below is its original source-stage snapshot: its publication/hosted
  gates were later resolved by separate PR86 approval and exact-source evidence.

## 2026-11-04 · Customer field limits, local integrity correction

- [x] Admit FR-CUS-001/R01-T030 post-normalization limits as an active V0.1
      integrity correction, not customer search or R02 completion.
- [x] Finish and independently validate local name200/email320/phone64 code-point
      checks, preserved drafts, closed errors, REST422 and sync conflict without
      invalid entity effects; prove a valid batch peer still succeeds.
- Keep normalization unchanged with no truncation. Existing invalid retained
  work is not deleted, rewritten or silently replayed.
- [ ] Obtain separate publication approval. No seventh M2 run is authorized.
- [Design, plan and historical baseline](docs/10-spec-development/2026-11-04-customer-field-limits.md).
  Local Python5391 passed/671 environment skips/12 warnings; final frontend1246,
  focused backend70/frontend24 and repository175 passed. Full Python preceded
  only the final documentation stamp; repository contracts are rerun afterward.
  Static/build checks passed with existing Vite >500KB warning retained.
  Three new native cases/13 collected in the file were not executed locally
  (Docker/psql unavailable). Hosted acceptance remains pending.
  Historical CI does not qualify changed source. None of18 files matches M2 triggers.
  No new authority/storage/migration; physical, SPENT/UNKNOWN and Pages unchanged.

## 2026-11-04 · PR85 merged historical baseline

- [x] Independently accept main4b3b886c/tree6a1e: CI41757541938 passed27/27,
      Python5987 + 58 exact skips, frontend1237/API1, browser126 direct-log/126
      aggregate, repeats20/9/5/10 and kernel14 retry0. Runtime/security/micro accepted.
- Large browser archives were not downloaded or byte/trace/screenshot reviewed.
  This main push did not run M2. The separately approved sixth PR85 attempt is
  historical; the earlier unchecked sixth-run/publication entries below are
  retained source-stage snapshots, not invitations to repeat consumed work.
- Production machine authority and native durable-restore qualification remain
  incomplete. The selected restore-versus-restart policy remains in force.

## 2026-11-03 · Selected restore policy, local characterization only

- [x] Select explicit fresh connector enrollment after database restore under
      the delegated policy decision. Automatic identity continuity through a new
      durable witness is not selected.
- Ordinary service restart is not database restoration: restart alone must not
  trigger destructive re-enrollment or dataset-incarnation rotation. The disposable
  lab's fresh process witness is not a production restart policy.
- The production machine authority remains absent; its implementation, permissions,
  enrollment/retirement roles, credential lifecycle and recovery fencing need a
  separate concrete design. No persistent access or infrastructure is authorized.
- New authority characterization uses fake SQL against real control flow. It is
  not native PostgreSQL restore proof, production lifecycle evidence or a new
  hosted laboratory pass. The exact local package passed202 targeted tests
  (173 repository and29 pure bootstrap cases). Full Python/frontend suites were
  not rerun; historical counts below do not cover these new tests.
- [x] Independently validate this local documentation/characterization package.
- [ ] Obtain separate publication approval; no sixth M2 run is authorized.
- See the [selected lifecycle policy](docs/superpowers/specs/2026-11-03-m2-lifecycle-restore-proposal.md).
  Full M2, T1–T8/R01-T035, SPENT40927223929, UNKNOWN41011497919, capacity and Pages
  remain unchanged.

## 2026-11-03 · PR84 fresh-main ordinary acceptance

- [x] Accept merged main `c0fe501a9f93393c106c49aece4a27af495b79e9`, tree
      `bbb9b6e4d140c96df54ee18ac4890f64a4a4be51`, under separate merge approval.
- [x] Independently accept [CI41713827892](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/41713827892):
      27/27, Python5974 + 58 exact skips, frontend1237/API1, direct126 from the
      terminal log and aggregate126. Small reports20/9/5/10 and kernel14: retry0.
      Runtime41713827934, security41713827842 and micro41713828087 accepted.
- Large browser archives were not downloaded or byte/trace/screenshot reviewed.
  No M2 workflow ran on main push. This does not qualify restore or physical gates.
- Retained coordinator archive receipt `artifacts/m2-hosted/pr84-postmerge/final/review.json`,
  SHA256 `ec46275af1fa1fda87c19be9bc2200638020dca6ec891f3d5a0298ef86d7f8ef`.
  This is not a tracked or public repository file.
- The PR83 checkpoint below is historical. Its pending lifecycle choice has been
  resolved by the selected policy above; its runtime evidence remains unchanged.

## 2026-11-03 · PR83 accepted bounded laboratory and fresh main

- [x] Merge PR83 under separate approval. Main is
      `35f88e0f2a9a9e7b0f0dece03498cc6265205b91`, tree
      `106e11df74b4e656c4b6227610648b3466c3e436`.
- [x] Independently accept fifth synthetic M2 run41568644741 on the same tree:
      19 checks, 16 supervisor milestones, 13 API checks, stopped API/database
      disposal and independent owned-container/root absence for that attempt.
- [x] Independently accept fresh-main CI41656497568: 27/27, 5971 Python passes
      plus58 exact skips, 1237 frontend/API1, 126 direct/126 aggregate browser
      passes; small repeat reports20/9/5/10 and kernel14 have zero retries.
      Runtime41656497424, security41656497803 and micro41656497409 accepted.
- Large browser ZIPs were not downloaded or byte/trace/screenshot verified.
  Direct counts come from the job log; aggregate counts from its JSON receipt.
- The bounded laboratory plan is complete; full M2 remains incomplete.
  Production identities, operator provisioning, grants and restore/lifecycle
  policy remain separate decisions. No production implementation is admitted.
- [ ] Review the [proposed lifecycle/restore design](docs/superpowers/specs/2026-11-03-m2-lifecycle-restore-proposal.md) and resolve required decisions
      before authorizing another implementation or execution increment.
- Five laboratory permits are consumed; no sixth run is authorized or executed.
  Fresh-main ordinary CI is not a sixth M2 run. Historical failed attempts and
  unproven first/second cleanup remain unchanged; later cleanup is not secure erasure.
- T1–T8/R01-T035, SPENT40927223929, UNKNOWN41011497919, maximum capacity and Pages
  remain unchanged. See [immutable evidence and limits](docs/10-spec-development/2026-11-03-m2-laboratory-acceptance.md).

### Historical source-stage snapshots

The following M2 sections retain their original unchecked approval/runtime gates.
They describe what was pending when authored, not a request to repeat consumed
runs or reopen completed bounded acceptance. The current section above supersedes
those statuses only where supported by its specific receipts.

## 2026-11-03 · M2 local certificate correction, hosted cause still UNKNOWN

- [x] Close fourth hosted attempt41552838556 with failure at connector_run and
      independently verified cleanup for that attempt. Twelve supervisor steps
      completed; API reported13 checks. Neither proves connector/TLS acceptance.
- [x] Qualify ordinary CI41552838539:27/27,5954 Python+ 58 exact skips,
      1237 frontend,126 direct/126 aggregate browsers. Large ZIPs remain unreviewed.
- [x] Correct the locally reproduced negative-TLS evidence classifier: unrelated
      certificate errors cannot count as hostname or trust rejection evidence.
- [x] Obtain01:21 local-only certificate/key experiment permission, reproduce
      strict error92 from current CA commands, compare explicit extensions and
      independently verify temporary resource removal. No network or trust change.
- [x] Freeze and independently review the combined local repair. Full-suite
      results accompany the exact candidate receipt; no native acceptance inferred.
- [ ] Obtain separate publication and single-run permission before a fifth
      diagnostic attempt. No merge is authorized; all four run permits are spent.
- The offline OpenSSL3.5.7 result proves a local generation defect, not the
  purged hosted certificate or precise fourth-run cause. T1–T8/R01-T035,
  SPENT40927223929, historical UNKNOWN41011497919 and Pages remain unchanged.
- See [source, evidence and boundaries](docs/10-spec-development/2026-11-02-m2-incremental-diagnostics.md).

## 2026-11-02 · M2 diagnostic evidence: third attempt failed, cleanup verified

- [x] Consume exactly three separately authorized laboratory attempts; retain
      first/second cleanup as unproven and third runtime cause as UNKNOWN.
- [x] Independently verify third-attempt owned container/root absence. This is
      not secure erasure or retrospective proof for earlier attempts.
- [x] Qualify ordinary CI41541751816 on head280c8923:27/27,5851 Python+ 58 exact
      skips,1237 frontend,126 direct/126 aggregate browsers. Large browser ZIPs
      were not downloaded or byte/trace/screenshot inspected.
- [x] Implement and independently review local closed incremental diagnostics,
      including fault, canary, identity and unconditional-cleanup regressions.
- [ ] Obtain separate approval before publishing any further changes or executing
      a fourth diagnostic attempt; no merge is authorized.
- [ ] Qualify actual M2 PostgreSQL/TLS/process/isolation behavior. The third
      failure has no retained internal stage signal; ordinary CI is not M2 proof.
- No production route, credential policy, network/mount access or resource/time
  limit expansion. Physical T1–T8/R01-T035, SPENT40927223929, historical
  UNKNOWN41011497919 and Pages remain unchanged. Earlier sections are historical.
- See [diagnostic evidence and boundaries](docs/10-spec-development/2026-11-02-m2-incremental-diagnostics.md).

## 2026-11-02 · M2 hosted preparation: no runtime acceptance

- [x] Record 18:51 preparation-only authority for isolated harness/workflow.
- [x] Prepare test-only PostgreSQL/TLS/UDS processes and exact-source supervisor;
      no normal application routes, production grants or host firewall changes.
- [ ] Freeze and independently review local evidence/source before publication.
- [ ] Obtain explicit publication **and execution** approval: the same-repository
      PR trigger would run immediately, bounded to one standard 30-minute job.
- [ ] Observe actual PostgreSQL, TLS, OS isolation and independent cleanup receipts;
      local functional/static/fake-controller tests do not close those gates.
- Proposed evidence: two closed JSON files, <=1 MiB, one-day retention. Build/pull
  disk peak has no separate quota beyond the existing runner capacity; image and
  free-space admission checks do not imply a peak bound. See
  [preparation and proposed limits](docs/10-spec-development/2026-11-02-m2-hosted-preparation.md).
- No keys, runtime password files, containers or GitHub executions were created
  during preparation. M2/SDK and physical V0.1 remain incomplete.

## 2026-11-02 · M2 synthetic laboratory: historical local functional checkpoint

- [x] Record separate design and16:07 isolated synthetic implementation approval;
      no production access, new human grants, publication or deployment authority.
- [x] Keep machine authority, ASGI application and owned memory projection inside
      a test-only package absent from normal app routes/wheel/schema.
- [x] Complete independent corrective review and local regression: laboratory102,
      full Python5060+671 environment skips, repository151, frontend1237.
      Static/build/contracts passed; none is native/runtime qualification.
- [ ] Implement/qualify actual PostgreSQL18, separate process/TLS, enforced egress,
      mounts/resources/transport and crash teardown in a capable authorized environment.
      Docker/psql are absent here; preflight refuses runtime execution.
- [ ] Obtain separate publication authority before any remote candidate.
- SQLite/ASGI functional tests are not native/runtime qualification. No real data,
  new human permission, production credential or installation was created. See
  [source and limitations](docs/10-spec-development/2026-11-02-m2-synthetic-laboratory.md).
- PR82 M1 has a retained final fresh-main receipt (CI41463493290,27/27); the older
  pending source stamp below is historical. Full M2/SDK and V0.1 remain incomplete.

## 2026-11-02 · M1 host-only reference: historical source checkpoint

- [x] Reconcile accepted PR81 main `aa432060` from the retained final Library v2
      receipt, not the stale PR body whose final update failed. See
      [source and scope record](docs/10-spec-development/2026-11-02-official-module-reference.md).
- [x] Implement and independently review the bounded static reference; focused5 pass.
      Frontend attempts1236+1 failure then1237 pass are both retained; the unchanged
      timing assertion failure is unexplained, not declared fixed.
- [ ] Qualify the static official metadata reference, omission/error isolation,
      capture preservation, accessibility and actual host composition.
- [x] Record separate12:57 approval; PR82 published draft for CI.
- [ ] Qualify the corrective exact head before ready/merge, then fresh main.
      First direct browser125/126 failed only isolated fixture Node-environment
      bundling; correction is test-only and still needs fresh native execution.
- M0 remains qualified data-only source; M1 is a prerequisite, not an SDK, loader,
  installer, connector identity, permission grant or offline operational feature.
  V0.1 remains partial. Physical R01-T035/T1–T8, full crash/capacity/installation,
  historical UNKNOWN cleanup and SPENT40927223929 remain unchanged; no Pages deploy.

## 2026-11-02 · Same-session capture reload: historical source checkpoint

The pending/draft wording below predates accepted PR81 fresh main and is superseded
by the final Library v2 receipt above. Earlier failed CI evidence remains unchanged;
the stale PR body is not final acceptance proof or a request to replay workflows.

- [x] Record explicit user policy approval at07:25: shared IndexedDB, absolute
      24-hour draft-PII TTL, logout purge and expired cleanup on app open.
      [Scope, receipt provenance and limits](docs/10-spec-development/2026-11-02-capture-reload-recovery.md).
- [x] Independently accept the bounded design/plan at07:37, not implementation proof.
- [x] Record explicit07:54 approval for atomic shared writer version/sequence
      enforcement and mixed-version tests; this is not publication authority.
- [x] Resolve reproduced old-v7/new-v8 duplicate-creation path after explicit
      shared-commit protocol approval and independent expanded design review.
      Actual old-runtime probes and two killed guard mutants verify the correction.
      Prehydration logout privacy regression is independently corrected as well.
- [x] Implement and locally verify exact-session restore, pre-dispatch protection, clock,
      cleanup failure, v7→v8 preservation and old-writer behavior.
- [x] Record the separate08:21 publication sequence approval; PR81 is draft.
      Scoped corrections do not waive complete validation and independent review.
- [ ] Pass fresh exact-head native/hosted qualification before ready/merge, then
      verify fresh main. Policy/publication approval is not deployment authority.
- PR79/80 prior fresh-main receipts are reconciled in the new record. Earlier
  pending wording below remains historical; no workflow replay is requested.
- Full crash/device loss, physical T1–T8/R01-T035, capacity and global OFF-007
  completion remain open. Historical cleanup41011497919 is UNKNOWN;
  ownership40927223929 remains SPENT and Pages source3c6513d unchanged.

## 2026-11-02 · Product-description planning coverage

Historical source-authored pending fields are superseded by the PR80 fresh-main
receipt above; planning coverage remains distinct from runtime qualification.

- [ ] Qualify this documentation/test candidate separately; no runtime module
      completion follows from a complete planning matrix.
- [ ] Continue existing source integrity work and separately record physical
      T1–T8/R01-T035, installation/recovery/accessibility/capacity evidence.
- The [coverage and sequencing record](docs/10-spec-development/2026-11-02-product-description-alignment.md) identifies planned
  agenda/staff tasks and concrete metric/document/profile acceptance.
  PR79 remains separate; no deployment, financial sync replay or new grants.

## 2026-11-02 · Capture visit continuity: historical local checkpoint

The source-authored pending items below are superseded for candidate publication
and merge by the [PR79 receipt](https://github.com/IzignaMx/open-cycling-workshop/pull/79).
Merged main is `7cf38e17e1981607287b0d5a41abedeead3bcf5e`; the historical fresh-main
pending checkpoint is superseded by the PR79 fresh-main receipt above. Original local results remain historical, not new
archive verification or requests to replay accepted candidate workflows.

- [x] Reconcile PR78 fresh-main source acceptance for `b88c4eee` using the
      coordinator's retained independent acceptance receipt, not new archive review.
      See [current scope and provenance](docs/10-spec-development/2026-11-02-capture-visit-continuity.md).
- [x] Implement the separately reviewed volatile same-scope capture visit;
      1,119 frontend and 4,946 Python tests passed locally (671 Python skips).
      Independent bounded source review accepted.
- [ ] Execute native browser and exact-source hosted/fresh-main qualification;
      six browser cases collected locally are not executed proof.
- [ ] Obtain explicit authorization before publishing or integrating this new package.
      Prior PR78 authorization does not carry forward.
- Full reload/crash drafts, durable intent/batch correlation, physical T1–T8 and
  R01-T035, installation/recovery/capacity stay separate. Historical cleanup UNKNOWN,
  spent ownership40927223929 and Pages source3c6513d are unchanged.

## 2026-11-01 · Borradores recientes y recibos de capturas anteriores

Historical source-authored checkpoint: pending hosted/main items below are
superseded by the PR78 receipt above, not requests to replay prior workflows.
Their original local limitations and failure history remain unchanged.

- [x] Proteger las ediciones de formularios montados frente a un recibo exitoso
      anterior; RED/GREEN fresco y revisión independiente. Véase el
      [registro de alcance y evidencia](docs/10-spec-development/2026-11-01-capture-draft-receipts.md).
- [ ] Calificar el candidato exacto mediante controles hosted y navegador PWA;
      cuatro casos recopilados localmente no equivalen a ejecución.
- [ ] Verificar fresh main tras la integración condicionada a todos los gates.
- Segunda reconstrucción del mismo alcance el 2 de noviembre tras pérdida del
  candidato local; no se heredan sus hashes ni resultados. No hay garantía de
  borradores durables al recargar, navegar o desmontar por reconexión.
- Sin despliegue, cambios de permisos ni pruebas físicas. T1–T8/R01-T035,
  recuperación/capacidad y cleanup histórico UNKNOWN permanecen pendientes.

## 2026-11-02 · Reconstructed current checkpoint; physical gates remain open

Historical source-authored checkpoint: pending hosted/main items below are
superseded by the PR78 receipt above, not requests to replay prior workflows.
Their original local limitations and failure history remain unchanged.

- [x] Reconcile retained PR77 candidate and fresh-main acceptance for `cdb44aac`:
      [source-bound record](docs/10-spec-development/2026-11-01-documentation-reconciliation.md). This records prior independent acceptance,
      not new artifact validation or qualification of subsequent edits.
- [ ] Qualify the reconstructed documentation/capture candidate and any later main.
      Second environment replacement lost the November1 candidate and logs;
      no byte identity or prior local-pass inheritance is claimed.
- [ ] T1–T8 on both physical devices and R01-T035 remain pending/blocked.
      Keep installation, storage, recovery, accessibility and capacity gates separate.
- PR76 corrective source has later accepted baseline evidence; earlier failures
  remain below. Historical cleanup41011497919 remains UNKNOWN. Ownership
  measurement40927223929 stays spent. Pages source3c6513d is not redeployed.

## 2026-10-31 · Protocolo físico seguro, ejecución pendiente

Historical checkpoint — superseded for source qualification by the current
record above; physical execution remains pending. Unchecked publication items
below preserve the original checkpoint, not a request to replay its workflows.

- [ ] Ejecutar únicamente el [protocolo seguro](docs/11-device-qualification/2026-10-31-safe-tier1-protocol.md)
      cuando sus precondiciones y autorizaciones del operador estén satisfechas.
      Registrar T1–T8 por dispositivo en la [plantilla vigente](docs/11-device-qualification/2026-10-31-safe-tier1-results.md).
- No cierra R01-T035: el spike de 100,000 registros, almacenamiento físico,
  conflicto, reinstalación, presión, recuperación y accesibilidad integral
  mantienen gates separados. Ninguna prueba física fue ejecutada por este cambio.
- Los documentos de agosto quedan históricos; no copiar credenciales, borrar
  volúmenes/IndexedDB, desactivar protecciones ni llenar discos. La preparación
  de runtime/certificados/permisos requiere su propio alcance autorizado.
- [ ] Validar el candidato exacto y el main posterior en CI. Los resultados
      anteriores pertenecen a sus fuentes; no califican esta nueva documentación.
- Recuperación: el paquete local de 30 de octubre no estaba disponible tras el
  reinicio. Esta reconstrucción del mismo alcance tiene nuevos bytes y pruebas;
  no se presenta como el commit anterior. Véase el [plan](docs/superpowers/plans/2026-10-31-safe-physical-acceptance.md).

## 2026-10-30 · Microfixture cleanup blocker after PR75

Historical checkpoint — superseded for source qualification by the current
PR77 baseline receipt above. Failed runs and historical UNKNOWN are unchanged.

- PR75 merged as `7c69071a`, tree `eb7e7d01`, after candidate CI41007988890
  passed Python5,499/58 expected skips, core1,021, aggregate27/27 and direct101/
  aggregate101 with all retained repetitions and kernel14, zero retries.
- [ ] Close fresh-main containment qualification: run41011497919 failed during
      canary containment with command_timeout; primary cleanup failed and finalizer
      was unverified. Empty identities do not prove no container. Exact historical
      operation, cause and owned-resource absence remain unknown. Generic runner
      orphan-process cleanup is not an owned-container absence receipt.
- [x] Independently review the bounded correction:19 new mock cases,304 focused
      tests plus15 subtests; full local4,905 passed/671 environment skips with12
      retained dependency warnings. No hosted corrective proof is claimed.
- PR76 first micro run41018864858 failed because direct-file invocation could not
  import the package needed by a diagnostic writer before primary cleanup. Its
  independent finalizer succeeded after strict ownership reconciliation; uploaded
  observations are not workload receipts. The primary workload receipt is absent
  and the second record specimen was skipped. Preserve this separate failure.
  A module-entrypoint correction and diagnostic-import isolation require fresh
  validation; no same-head rerun or retrospective workload success is claimed.
- First PR76 Python shard A also produced an invalid incomplete proof because
  unittest subtest reports repeated a call phase for one node. The strict verifier
  correctly rejected this; both shards' owned cleanup is verified absent. Preserve
  the incomplete A result and expand all15 matrix scenarios into separately
  collected tests without relaxing the reporter. No full-suite pass is inferred
  from that failed hosted run. The consolidated corrective local suite passed
  4,924/671 environment skips, focused323 with no subtests; actual mock-pytest
  phase and hostile-environment checks passed. Fresh hosted proof remains open.
- A separate mock reproduction proves incomplete CID hints can abort cleanup
  before strict owner reconciliation. The [bounded correction plan](docs/superpowers/plans/2026-10-30-micro-owned-cleanup.md)
  reuses existing exact ownership checks; it does not prove this caused the run.
  No timeout increase, old-run retry, spent ownership measurement replay, Pages
  redeploy or raw owner/credential publication is permitted.
- Candidate qualification is not fresh-main qualification. Other postmerge
  checks continue independently; do not erase the failed companion or claim its
  resources were historically cleaned by a later source correction.

## 2026-10-30 · Transition visit protection (local, hosted pending)

Historical checkpoint — superseded for source qualification by the accepted
PR75 candidate receipt above and later PR77 baseline. Preserve original local
failures and limited browser-proof boundaries below.

- [x] Complete independent final review of the [transition-only design](docs/superpowers/specs/2026-10-30-transition-visit-protection-design.md)
      and [TDD plan](docs/superpowers/plans/2026-10-30-transition-visit-protection.md).
      Proposed host visit retains protection across automatic verification; no
      authentication fence is suppressed. Fifty entries is a conservative UI
      bound, not measured capacity; unresolved entries cannot be evicted.
- Scope changes propose content-free transition-only denial, not an auth/read/sync
  hold. Automatic logout must not be confused with explicit resolution. Capture
  forms/drafts and full reload recovery require separate designs; missing journal
  rows or matching values cannot prove rollback or identify an unknown intent.
- [x] Implement and independently review local owner/controller/UI behavior:
      1,021 core cases passed with zero skips, including27 new cases. Six initial
      controller RED cases included2 repository calls instead of1. Scope mismatch,
      retained startup, actual controller reconnect, late old settlement, logout
      non-resurrection and capacity refusal are covered. Source-only lint passed;
      the initial all-static-pass summary was incorrect: preserved test lint exit1
      reported an empty catch. PR75 CI41005801485 independently failed frontend
      lint before direct browser execution. Preserve this failed candidate.
- [ ] Qualify the exact source in hosted CI: five new actual PWA cases plus all96
      retained, full Python/PG restores/security/runtime and aggregate evidence.
      Local Python3.12 lacks pytest; actual browser has not run locally.
      Native-completion barrier after reconnect remains UNKNOWN; post-repository
      controller barrier preserves known commit. Browser old-callback delivery is
      smoke evidence, not full-settlement/token-sensitivity proof; controller
      awaits the original promise. Real capability edits revoke the bearer, so
      browser proves a negative auth fence, not a fabricated ready scope change.
- No concrete ordinary-create refresh defect was reproduced: existing saved/held
  behavior and tests remain valid; no speculative create fix was added.
- Ownership40927223929 remains spent and Pages3c6513d unchanged.

## 2026-10-30 · Existing order transition feedback (PR74 accepted)

- [x] Independently review the [bounded design](docs/superpowers/specs/2026-10-30-order-transition-feedback-design.md):
      preserve positive local commit across follow-up read failure, never infer
      rollback from rejection, fixed safe feedback and synchronous per-order guard.
- [x] Qualify PR74/main `ff890bca`, tree `f9ddd024`, fresh CI40994045589:
      Python5,499/58 exact expected skips; core994/994; aggregate27/27;
      direct96/aggregate96, repeats20/9/5/10 and kernel14 all retry0. Independent
      source-bound archives and all six actual screenshots accepted.
      Preserve first local full988/989: retained probe-backoff case observed0 calls
      instead of1; focused case passed unchanged, historical cause unproved.
      No timeout or assertion was weakened. Synthetic tests are not physical proof.
- The guard belongs to the mounted list and survives filtering/pagination only.
  Full workspace unmount, including automatic reconnect verification, loses it:
  that is NOT noncommit or reconciliation evidence. Existing auth/read fences
  still apply; no new recovery/unblock authority or automatic retry is introduced.
- Physical Windows/Android R01-T035 remains distinct from quota/eviction,
  screen-reader/touch, installation/recovery and inactive quote/module gates.
  Ownership40927223929 stays spent; Pages source3c6513d is unchanged.

## 2026-10-30 · Selective quota-safe capture (PR73 accepted)

- [x] Independently review the [capture design](docs/superpowers/specs/2026-10-29-quota-safe-capture-design.md).
      Rejected Dexie promises can follow a native commit, including quota-named
      failures. Retry requires an already-observed native abort of the exact
      top-level transaction; late/missing/conflicting evidence stays unknown.
- [x] Qualify PR73/main `b393c58`, tree `243e19f`, fresh CI40977757107:
      5,499 Python passed/58 exact expected skips; core959/959; aggregate27/27;
      direct90/aggregate90, repeats20/9/5/10 and kernel14 all retry0. Independent
      source-bound archives and all four actual screenshots accepted. Synthetic
      failure handling is not universal quota-retry or physical-capacity proof.
- First PR73 candidate CI40953371358: Python 5,499 passed/58 expected skips;
  direct browser 87/90 passed, including all 86 retained cases. Three new cases
  failed before fault injection on default-theme/combobox fixture setup. Preserve
  this failure. Retain CI40961595576's 88/90 wrapping-label failure after fault
  injection (draft preserved), and CI40967259534's offline Dexie declaration
  failure despite browser90/90. Minimal exact-role textbox and declaration-only
  corrections passed candidate CI40972596703 and the fresh postmerge proof above.
- [ ] Complete physical quota/eviction/capacity and screen-reader/touch acceptance.
      A local mounted-form uncertainty latch is not a durable duplicate-prevention
      guarantee across explicit discard/navigation or session changes. Do not
      delete IndexedDB/queues, evict application data or add persistence grants.
- The ownership experiment40927223929 remains spent. This work performs no new
  measurement, Pages publication, operational deployment, route or module activation.

## 2026-10-29 · Consumed ownership measurement and local receipt correction

- [x] Qualify PR71/main `c2512681` with fresh CI40919175924: independent27/27,
      5,473 passed/58 expected skips, all430 new mocks, retained checks and retry-free browser.
- [x] Execute the single approved run40927223929 once. It failed `protocol`;
      both owned-container cleanup receipts verified absence. Artifact12922020170
      remains immutable. The grant is spent; no rerun or workflow identity rotation.
- [ ] Establish ordinary-role/observer/H/S runtime evidence: **not established**.
      Receipt skipped/false/zero placeholders do not prove no admission. Actual
      admission and the historical failing boundary remain unknown.
- [x] Independently review and qualify PR72/main6106028 with fresh CI40938841480:
      27/27 controls, 5,499 passed/58 expected skips including 456 ownership mocks,
      direct86/aggregate86 browser and retained repeat/kernel evidence, all retry0.
      The [receipt correction](docs/superpowers/specs/2026-10-29-quote-ownership-receipt-design.md):
      schema2 unknown/null facts when observation is unavailable; strict valid early
      failed RESULT preservation. Pure/mock correction is not runtime validation
      and does not authorize another trial, new resources or production activation.

The following preparation section preserves its pre-publication checkpoint;
its unconsumed/pending wording is superseded by the dated receipt above.

## 2026-10-29 · One-shot ownership preparation (hosted qualification pending)

- [x] Independently review the [disposable-role initializer adaptation](docs/superpowers/specs/2026-10-29-quote-ownership-measurement-design.md#disposable-role-adaptation-and-retained-blocker-history)
      for mocked implementation: unchanged initializer in COPY-only source-bound
      fixture image, ordinary disposable ocwp role/database. Bootstrap demotion is
      prohibited; no role SQL has run. Preserve the historical blocked pure snapshot.
- [x] Complete independent concrete controller/finalizer review and combined
      mocked/static checks: 430 ownership tests, 715 including retained containment,
      strict source checks.
- [ ] Complete exact-source hosted qualification before the single coordinator
      dispatch. Authored manual-only workflow is not executed.
      Pure/mock tests do not establish real backend absence or hard cancellation.
      Original setup65 includes the fresh API guard; experiment26, cleanup55 and
      finalizer60 remain unchanged. First dispatch is spent even on setup failure.
      The one-shot remains unconsumed; no automatic trigger or extra privilege.

## 2026-10-29 · Cleanup control-flow S2b (historical local checkpoint)

Current source receipt: PR70 merged main `0726b922`, CI40856084229 accepted
27/27 aggregate controls, 5,043 passed / 58 expected skips. The following local
checkpoint predates that receipt and preserves its original scope and limitations.

- [ ] Independently review and qualify the [bounded first-control-flow change](docs/superpowers/specs/2026-10-29-quote-cleanup-control-flow-design.md).
      Assistant-selected policy after independent design review: identical first
      non-Exception BaseException and first-observed traceback suffix survive
      cleanup; quarantine and finite attempt topology remain. Local deterministic
      evidence: 16 new variants, 417 affected passes, five sensitivity mutations.
      Ordinary errors, COMMIT-unknown and same-ID receipt recovery are unchanged.
      No hosted S2b acceptance, hard cancellation, bounded cleanup, backend absence,
      capacity, physical acceptance, route activation or publication is claimed.

## 2026-10-29 · Deterministic service lifetime S2a

- [x] Independently review the [four local characterization cases](docs/superpowers/specs/2026-10-29-quote-service-lifetime-design.md)
      and qualify their exact source: PR69 main `73661dbe`, tree `2c06102f`,
      fresh CI40842539417 accepted 27/27 aggregate controls;
      5,085 collected / 5,027 passed / 58 expected skips, all four new cases,
      retained 55 S1 / 14 JWT / eight PG / six restores, dual cleanup and browser.
      This 2026-10-29 receipt supersedes the historical pending checkpoint.
      SQLite faults are not PostgreSQL, network loss, hard cancellation or
      bounded cleanup evidence. S2a left cleanup-arriving cancellation precedence
      unresolved at that checkpoint; the later PR70 S2b receipt above qualifies only
      its synchronous cleanup policy, not hard cancellation. No
      executor, ledger or public command activation is added.

## 2026-10-29 · Data-only M0 source reconciliation

- [x] PR64 merged `bd2dbd6` with fresh CI40668763286: 27/27,
      4,978 collected / 4,920 passed / 58 expected skips; all 83 descriptor cases
      and named retained/PG/restore/cleanup/browser evidence accepted. This is
      data-only descriptor qualification, not a runtime SDK or module execution.
      Preserve original `ocwp-source:a960bdd` compatibility target and historical
      failed NON-QUALIFYING QEMU40668763297.

## 2026-10-29 · Unmounted quote ASGI admission S1

- [x] Independently review the [S1 contract and evidence](docs/superpowers/specs/2026-10-29-quote-asgi-admission-design.md):
      PR68 main `72927ca`, fresh CI40831394467 accepted 27/27 with
      5,081 collected / 5,023 passed / 58 expected skips, all 55 admission cases
      and named JWT/PG/restore/cleanup/browser gates. Preserve the earlier failed
      local RLIMIT_AS attempt; this qualifies only unmounted S1 source. Controlled
      ASGI fixtures do not qualify wire framing, middleware/proxy composition,
      total Python/DB cancellation or actual server memory bounds.
- [ ] Keep route activation, HTTP error mapping, authenticated typed command
      composition, capacity, physical-device and installation/recovery gates
      separate. No real grants, deployment or new diagnostic run is included.

## 2026-10-29 · Temporary automatic QEMU diagnostic pause

- [x] Independently review and integrate the [local trigger-only pause](docs/superpowers/plans/2026-10-29-qemu-trigger-pause.md).
      PR67 main `38a8542e`, tree `ab5ec8b`, fresh CI40820385839 accepted
      27/27 aggregate controls; 5,026 collected / 4,968 passed / 58 expected skips
      (2026-10-29 receipt). QEMU absent as intended is not a passing diagnostic.
      Only QEMU `pull_request` and main `push` events are removed; manual dispatch
      remains without new run authority. Native ARM64/runtime qualification,
      full diagnostic jobs, security controls and resource budgets are unchanged.
- [ ] Before reactivation, diagnose the root cause, review a bounded fix and
      obtain a specific choice to re-enable automatic triggers. Preserve all
      historical failed NON-QUALIFYING outcomes; pausing is not passing.

## Current static publication receipt · 2026-10-29

- [x] Verify Pages Source GitHub Actions and `github-pages` selected Branch
      `main` only, with no tag rule, before dispatch.
- [x] Publish exact qualified main `3c6513d685fe659816bd3ddb47dab91003d3a787`
      once; [run 40807430478](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/40807430478)
      completed build, deployment and live verification successfully.
- [x] Independently verify uploaded artifact/source identity, all eight live
      files and actual desktop/mobile accessibility plus redirect-canary proof:
      3/3 tests, zero retries/skips. See the
      [receipt](docs/10-spec-development/2026-10-28-manual-public-pages.md#first-live-publication--2026-10-29).
- [ ] Preserve physical-device, installation/recovery, streaming/cancellation,
      capacity and quote/module activation gates. Static publication does not
      close them or authorize additional deployments.

## Current queue · 2026-10-27

- [x] Verify PR60 merged main `7d4c696` with CI 40474510277: 27/27,
      4,794 collected / 4,736 passed / 58 expected skips, eight new actual-PG
      cases and six restores all phases, both primary/independent cleanup proofs,
      direct/aggregate 86/86 retry 0 and clean 20 + 9 + 5 + 10 repetitions.
- [x] Close PR52–55 as actual main ancestors via PR57 after per-file and independent
      review. Preserve original commits, branches and historical failures.
- [x] Merge reviewed exact-diff archives in PR61 at `993ac6c` after CI40550803639
      and independent review; then close consumed PR51/56 with immutable links.
      Fresh open-PR pages 1/2 were empty at 18:06 UTC. Preserve all branches and
      failures; no diagnostic reexecution or workflow revival.
- [x] Complete fresh main993ac6c postmerge CI40556696239 evidence review:
      27/27, 4,794 collected / 4,736 passed / 58 exact expected skips, all eight
      PG/six restore cases and both cleanup proofs; direct/aggregate 86/86 retry0.
      Preserve optional QEMU failed NON-QUALIFYING and all external gates.
- [ ] Independently qualify the bounded [quote privacy prerequisite](docs/10-spec-development/2026-10-27-quote-http-privacy.md):
      exact private namespaces, bounded errors and app/Uvicorn/Caddy logging
      boundaries. No routes, body adapter, OpenAPI/UI/grants or deployment.
- [ ] Keep edge-local generated correlation, actual streamed-byte admission,
      synchronous Python/DB cancellation/total deadlines, mixed-old-writer and
      complete lifecycle gates open. PR60 ingress/adoption tests do not authorize
      real-account adoption or quote exposure.
- [ ] Keep R01-T035 physical Windows/Android/laptop/Pi/manual accessibility open;
      hosted browser/native ARM64 do not replace actual devices.
- [ ] Complete separately authorized installation inventory, isolated corruption,
      actual-volume restore and measured RPO/RTO before reopening an installation.
- [ ] Keep capacity/latency and quote API/UI activation separate. Do not repeat
      consumed trials or change limits. Current user authorizes reviewed/tested
      OCW consolidation and spec continuation, not bypass, deployment or grants.

See the [current source-bound disposition/evidence record](docs/10-spec-development/2026-10-27-pr-backlog-reconciliation.md).
All dated sections below retain their original checkpoint instructions/results;
stale pending, draft and merge wording is historical, not the current action queue.

## 2026-10-26 · Approved canary-create allowance

- [x] Complete independent source/documentation review and 509 local checks for
      canary-only 5→15 seconds within unchanged 65-second setup.
- [ ] Complete the single authorized exact-source normal hosted validation.
      Stop on failure; no automatic retry or further limit change is authorized.
- [ ] Consider PR59 merge only after required qualification and final review;
      deployment, installation reopening and quote activation remain excluded.
      Preserve old failures and historical cleanup uncertainty. See
      [the evidence boundary](docs/10-spec-development/2026-10-26-canary-create-allowance.md).

## 2026-10-26 · Full-history recovery gate

- [x] Complete independent source review and 89 focused recovery/operator tests.
- [ ] Obtain exact-candidate PostgreSQL/restore evidence for complete quote
      inventory before recovery rotation. SQLite functional tests
      do not establish PostgreSQL restore, locks or installation qualification.
- [ ] Before any separately authorized reopening, stop every API/edge/worker/old
      writer on the isolated restored target, preserve originals/browser journals,
      run complete validation then incarnation rotation, and prove fresh same-ID
      replay without new effects. A populated 0012 database must undergo preserved
      forward migration to 0013; never infer an effect version or repair evidence.
- [ ] Keep installation inventory, physical corruption, actual-volume RPO/RTO,
      Windows/Android/laptop/Raspberry and quote activation gates open. PR58 merge
      is not installation or deployment approval. See the
      [source-bound record](docs/10-spec-development/2026-10-26-full-history-recovery.md).

PR #58 is merged at `9e5bea10ec041682e63d04e3bb2d2a484a3a6196`; no deployment.
Its postmerge CI failed before shard A collection at a canary-create timeout,
with both cleanup proofs verified absent; shard B and direct/aggregate browsers
passed. Aggregate is 24/27, not full qualification. Historical sections below
retain then-current instructions/results, not a current rerun or merge queue.

## Current owned-cleanup and matcher successor · 2026-10-26

- [x] Preserve CI 40249194704 failure on head `41263b4`: direct and aggregate each 84 passed / two failed / zero flaky; full Python stopped before collection at canary creation. Primary and independent cleanup failed; historical owned-container absence is not proven.
- [x] Record October 26 17:54 user approval for strict manifest-owned incomplete-CID handling, bounded diagnostics, the cross-realm negative matcher correction and **one** fresh complete normal validation under unchanged budgets. This does not authorize another consumed trial, a retry, merge or deployment.
- [x] Independently review the bundled code, fail-closed ownership/absence proofs, bounded diagnostic redaction and local regressions: 271 helper cases (43 added), 502 combined qualification tests with zero skips, matcher controls and 934 frontend core tests passed. Final documentation consistency review and hosted qualification remain separate.
- [ ] Inspect that single fresh source-bound normal validation through terminal direct/aggregate browser, full Python, all six mandatory restores, both serial-shard primary and independent cleanup gates, Security, DCO, containment and Local runtime. A pass for another source or a non-qualifying sidecar cannot close this gate. Preserve optional QEMU as NON-QUALIFYING.
- [ ] Keep V0.1 partial, PR #58 draft/unmerged, quote API/UI closed and physical-device, full-history recovery, real-installation, capacity/latency and remaining authority gates open.

See the [owned-cleanup reconciliation](docs/10-spec-development/2026-10-26-owned-cleanup-reconciliation.md). Dated sections below retain historical source-bound checkpoints, not instructions to rerun experiments.

## Branding helper successor · 2026-10-26

- [x] Preserve CI 40218677350's aggregate 79 clean passes plus one retry pass and reproduce the helper-state failure without changing production authority or readiness.
- [x] Verify six local helper controls after the narrow readiness correction; preserve the observed pre-fix failure. No new operator action is required for this test-only change.
- [ ] Establish exact-successor direct and aggregate browser results, including the new native DOM regressions and existing retry-free repetition stages. Local controlled observations are not native browser/API evidence; do not infer a clean aggregate from a successful exit that contains retry passes.
- [ ] Keep PR #58 draft/unmerged, quote API/UI closed, and all physical-device, recovery, capacity and installation gates below open on their own evidence. No merge, deployment or budget increase is authorized.

See the [readiness evidence record](docs/10-spec-development/2026-10-26-branding-administration-readiness.md). The dated checkpoint below remains source-bound rather than current-head qualification.

## Current reconciliation · 2026-10-25

This is the October 25 source-bound action queue. Dated sections below retain their original
checkpoints; unchecked historical experiment items are not instructions to rerun
them. See the [source-bound reconciliation](docs/10-spec-development/2026-10-25-pr58-status-reconciliation.md)
for scope, evidence and prioritized spec dependencies.

- [x] Verify PR #58 remains draft and unmerged at `21245faacc991d91c1dd334bd37ba49c17141252`, against main `8a7eeecc39b0a43097484d10dc30af541ae38156`.
- [x] Record complete serial qualification in [CI 39990179262](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/39990179262): 4,649 collected, 4,591 passed, 58 expected skips, six mandatory restores, both shard cleanup gates and 27/27 aggregate controls. This closes hosted qualification for this source, not a physical-device or product-capacity gate.
- [x] Record same-head Security, Local runtime/native ARM64, DCO and containment success. Preserve the optional QEMU timeout as failed and NON-QUALIFYING.
- [ ] Complete final integration review and any new-head checks before a separately authorized merge; no merge, deployment or new budget is authorized here.
- [ ] Close **R01-T035** with actual Windows and Android Tier 1 device records in the existing protocol/results template. Hosted Chromium does not replace physical storage, touch or assistive-technology acceptance. Current runtime/recovery safety rules take precedence over historical disposable-fixture instructions: never delete installation volumes or weaken TLS/browser security.
- [ ] Qualify the actual laptop/Docker Desktop installation, then Raspberry Pi hardware/storage/power and trusted LAN clients. No connected physical device is available in this reconciliation session; record source/image identity, topology and results rather than inferring a pass from ARM64 builds.
  - Local evidence (2026-12-02): the [local Docker qualification](docs/10-spec-development/2026-12-02-local-docker-qualification.md) ran the full-Python shards, the browser E2E suite and the Compose smoke (10/10 checks, Docker Desktop 29.9.2, Compose 5.8.0) on the owner's laptop for main `85d046d`. The item stays open: hosted Linux, the Compose browser phase, Raspberry Pi and physical Tier 1 records are not covered.
- [ ] Complete real-installation inventory, isolated restore/corruption drills and measured RPO/RTO, preserving browser journals and database/assets/TLS identity before any authorized installation change.
- [ ] Complete quote full-history pre-reopen validation, independently reviewed capacity/latency plan and remaining activation/ingress/authority gates. Keep quote API/UI closed; do not repeat consumed PR #51/#56 trials or increase limits without specific approval.

## Historical checkpoints

The following entries preserve evidence and requirements at the stated dates.
The current reconciliation supersedes their pending hosted-qualification prose
only for the exact source and scopes named above; historical failures remain failures.

## Serial qualification and corrected dependencies · 2026-10-23

- [x] Preserve the explicit 900-second failure and both scoped cleanup proofs in [CI 39743798095](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/39743798095), and the 25 advisory entries in [Security 39743798122](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/39743798122).
- [x] Obtain approval for corrected Pillow/certifi dependencies, related tests, two serial exhaustive 900-second shards at unchanged per-container budgets, a 55-minute Python job and one complete hosted validation. No merge or deployment.
- [ ] Independently review the final dependency/serial-protocol diff and local evidence, including old-version rejection, unchanged decoder isolation, exact union/skip/restore proof, stale/missing/duplicate shard rejection and cleanup gating.
- [ ] Qualify the fresh corrected images and complete source-bound shard pair; preserve failed artifacts without retries or budget escalation. Prior runtime/browser/security evidence is not inherited by this candidate.
- [ ] Keep physical-device, installation-specific recovery, quote activation and product-capacity gates separate. Serial qualification is not a measured capacity result.

## Proposed worker-only memory experiment · 2026-10-20

- [x] Preserve [diagnostic CI 39416676359](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/39416676359): exit 137, 4,486 collected, no final result, both cleanup absence proofs, worker sampled peak 511.93 MiB under its 512-MiB cap. Zero sampled OOM counters and no terminal observation do not confirm or exclude OOM.
- [ ] Obtain specific approval before publishing and running one 768-MiB Python-worker experiment. PostgreSQL 1 GiB/data 512 MiB, Python 900 seconds, CPU/swap, tests and cleanup remain unchanged; the separate canary remains 512 MiB.
- [ ] Require exact-source full collection, intentional skip identities, all restores and final containment. A larger worker cap is not a guaranteed fix, product-capacity result, merge or deployment approval.

## Direct writer-matrix fixture correction · 2026-10-20

- [x] Preserve [CI 39379037252](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/39379037252): 4,463 collected, partial 4,298 dot and 58 skip observations, 107 cases without completed markers, `wall_budget`, both cleanup absence proofs. No validated final result exists.
- [x] Remove only unused HTTP infrastructure from the 125-case direct SQLite writer matrix, preserving fresh seed/schema, all combinations, real lock calls and exact assertions; pass 224 related tests with zero skips and retain every prior collection identity.
- [ ] Independently review the exact correction and obtain complete fresh hosted evidence within the unchanged 900 seconds, 512-MiB database data mount and 1-GiB database memory. No test omission, limit increase, production change, merge or deployment is included.

## Full-suite WAL checkpoint candidate · 2026-10-20

- [x] Preserve the ninth failed full-suite attempt, [39376683110](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/39376683110), including its valid source identity and both absence proofs. Logged pytest counts are not a validated final receipt.
- [x] Keep the 512-MiB PostgreSQL data mount, 1-GiB database memory, 512-MiB worker, CPU/swap/deadline/fixture and cleanup boundaries unchanged; pass 283 local supervisor/receipt tests.
- [ ] Independently review and qualify the full-suite-only `max_wal_size=128MB` candidate, including live settings readback and preserved durability. Do not label this soft checkpoint trigger a disk cap or claim the unmeasured prior WAL footprint.
- [ ] Require full collection, exact intentional skips, all mandatory restores and final containment before accepting the rerun. No limit widening, forced checkpoint/vacuum, product changes, merge or deployment is included.

## Fixed CI correction qualification · 2026-10-20

- [x] Verify PR #58 source `b6a614deea41440973d1645f17f9b98e8078fc16` and preserve its failed Python and security evidence.
- [x] Pass 258 local full-suite supervisor/receipt checks for the fixed PostgreSQL budget, including eight new cases and five observed pre-fix failures.
- [ ] Obtain exact-source complete Python qualification with PostgreSQL data tmpfs 512 MiB and memory 1 GiB; worker 512 MiB, one CPU each, zero swap, Python 900 seconds, exact 58 intentional skips, all six restore cases and both cleanup proofs remain required.
- [x] Pass ten actual native Gitleaks 8.30.1 canaries and all 52 local policy/security-wrapper tests, including per-exception negative mutations, with no skipped cases.
- [ ] Complete hosted pinned-scanner canaries, full-history scanning, REUSE, dependency audit and Trivy on the corrected source. Do not inherit earlier security passes.
- [ ] Preserve the separate integration, physical-device, migration/recovery and quote-activation gates. No merge or deployment is authorized by this correction.

## Clean quote service integration · 2026-10-18

- [x] Preserve the original 214-case evidence and both failed static runs: [39091798151](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/39091798151) and [39092755007](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/39092755007). The latter has complete outer diagnostics but truncated inner formatter output; neither failed static run supplies final workload metrics.
- [x] Independently verify all six corrected-source static commands and both cleanup proofs in [run 39093315481](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/39093315481).
- [x] Recover the exact historical clean source and prepare the four canonical source-file reconciliation without reintroducing experiment-only controls.
- [x] Pass the bounded locked Prettier 3.9.6 check for CI YAML and the three status documents; apply the narrowly reviewed `persist-credentials: false` setting to the CI verification checkout.
- [x] Preserve [PR 58's first CI attempt](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/39140389383): image-build failure with missing build diagnostics, skipped pytest, unobserved independent cleanup, and no full-Python artifact. The original Docker-build cause remains unknown.
- [x] Retain the separate two-file Prettier failure and prepare its exact canonical Markdown changes with locked Prettier 3.9.6 on bounded inert copies. The main browser steps were skipped; secondary verifier fixture attempts failed without Chromium (80 unexpected tests, 159 failed attempts, no assertion passes). The aggregate remained 21 passed, five failed and one blocked, with no fallback pytest for missing receipt.
- [x] Preserve [the second preparation failure](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/39141875819): actual exit 1, bounded client reap and complete 5,041-byte output. The failing combined RUN is known; its underlying subcommand cause remains unknown. Missing ownership is retained as an unqualified cleanup observation, not absence proof; pytest was skipped.
- [x] Preserve [the third preparation failure](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/39143857377): 39,855 spool bytes, retained 16,384-byte tail, 23,471 omitted prefix bytes, no 1-MiB saturation, reaped client exit 1. Its pnpm assertion reports `Permission denied`; official pinned package data confirms executable `pnpm.mjs` and non-executable compatibility `pnpm.cjs`. The earlier two build causes remain unproven.
- [x] Preserve [the fourth attempt's successful image preparation and failed containment setup](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/39145603647). The exact-source receipt has no completed canary, collection or result; database/worker samples are zero. Both manifest-owned cleanup checks verified absence, while build-resource cleanup remains unassessed. The first failing preflight check was not retained.
- [x] Preserve [the fifth attempt](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/39147495876): image preparation and cancellation canary passed, then database scratch readback failed before business/pytest launch. Collection/result are null; both scoped cleanup checks verified absence. Raw scratch rows were not retained.
- [x] Preserve [the sixth attempt](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/39149558971): actual pytest collected 4,422 cases, then reported 180 passed, five skipped and one failed, leaving 4,236 unreached. The pinned legacy-source Git query exited 128 without retained stderr. All six mandatory restores were unreached; final result/resource counters remain absent. Image preparation, canary and reached scratch checks passed, and both manifest-owned cleanups verified absence. Builder cleanup remains unassessed.
- [x] Qualify the real historical codec/cutover fixture and all five bounded loader cases in [run 39151218879](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/39151218879). Preserve exact historical provenance and the unavailable earlier Git fatal message. The separate real legacy App/SW build and its full-history checkout remain unchanged.
- [x] Preserve the same seventh attempt's next failure: 4,427 collected, 948 passed, five skipped and one failed, with 3,473 unreached. The publication shell returned 1 without retained subprocess stdout/stderr. Final result/resource counters remain absent; both manifest-owned cleanups verified absence and builder cleanup is unassessed.
- [ ] Qualify the synthetic repository test's explicit `cwd=source` and three bounded-output mock cases. The unchanged release helper requires invocation from an existing Git repository because its pre-clone bundle verification uses the current repository; standalone outside-repository invocation is unsupported. Keep real backup/ref/tree assertions, no skips and all containment limits. The missing historical stderr prevents attributing the observed shell exit to a specific command.
- [x] Verify the fixed canonical scratch lookup during reached containment and all eight added mount/ownership refusal cases plus the existing preflight diagnostic case in [run 39151218879](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/39151218879). Every requested mount, size, option and kernel check remains enforced. The earlier missing raw rows still prevent claiming the alias mismatch was the sole historical cause; this partial attempt does not qualify the complete suite.
- [ ] Review and qualify the Docker 28.0.4 mount-representation correction and bounded fixed-field preflight diagnostic. Exact tmpfs configuration, refusal of alternate mounts and all post-start kernel checks remain required; the independently demonstrated source defect is not proof of the historical first failure. The seven added mocked cases passed in [run 39151218879](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/39151218879); complete-suite qualification remains pending.
- [ ] Review and qualify the minimal executable-entry correction and CI-only runner-temp branding asset placement. Preserve the production asset default and strict clean-source check. The earlier direct browser 80/80 and final verifier 24 pass/three `identity_dirty` rejections remain source-bound evidence, not a full-Python pass. Bounded path/status diagnostics retain rejection and explicit truncation without file contents; their three mocked cases passed in [run 39151218879](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/39151218879). Complete-suite qualification remains pending.
- [ ] Qualify the prepared diagnostic regressions and complete containment setup on the final source. The image recipe passed on the fourth and fifth attempts; all fixed build/workload/record limits remain unchanged from the reviewed plain-progress route. Missing ownership/image/receipt still fails closed, and builder cleanup remains unqualified.
- [ ] Qualify the final clean tree through fixed full-image preparation and one complete source-bound Python receipt; do not relabel earlier results as final-tree execution.
- [ ] Preserve the 900-second business limit, one-CPU 512-MiB worker, one-CPU 1024-MiB database with 512-MiB data tmpfs, bounded scratch/output, exactly 58 intentional skips and all six required restore cases. Keep both ordinary larger specimens in the complete collection.
- [ ] Complete technical review of the corrected source before any later execution. The first draft PR triggered ordinary CI, Security/DCO, Local runtime/native ARM64, QEMU diagnostics and the existing quote microfixtures; those scopes remain separate from the full-Python worker.
- [ ] Complete the full-history pre-reopen validator, real-installation inventory, physical-restore/corruption and capacity/activation obligations separately.

## Joint bounded quote-effects candidate · 2026-10-17

- [x] Independently verify six corrected PostgreSQL 0012 cases in run 39053813148.
- [x] Review the joint bounded full-integrity design and exact raw-bind seam.
- [x] Implement and independently review versioning, admission and full payload validation.
- [x] Verify all six static/contract commands in run 39061922896.
- [x] Verify eighteen pure boundary cases and 54 phases in run 39063614879.
- [x] Verify four genuine PostgreSQL 0013 cases in corrected run 39065290465.
- [x] Verify the fixed 119 guard / 62 database-free product / 6 static selection in run 39069601139.
- [x] Verify 204 current-source service/effect/DTO/mock and PostgreSQL metadata/bridge cases in run 39072574166.
- [x] Close the four SIM300 findings: repository and Ruff passed in run 39073762410.
- [x] Close all six corrected-source static commands in run 39074239970.
- [x] Execute all 32 selected PostgreSQL loader/writer cases successfully in run 39075248467, with independent artifact checks.
- [x] Close the four new SIM300 findings: repository and Ruff passed in run 39075919485.
- [x] Verify the retained single-line formatting correction and all six static commands in run 39076298550, with independent evidence review.
- [x] Qualify all 40 finite PostgreSQL service/payload/atomicity/race cases and six selection mocks in run 39077801165.
- [x] Close the import-order finding: repository and Ruff passed in run 39078500578.
- [x] Verify the retained formatter hunk and all six static commands in run 39078898414, with independent evidence review.
- [ ] Close the remaining affected integration regressions on the final intended integration tree.
- [ ] Close the [337-check existing regression selection](docs/10-spec-development/2026-10-17-quote-existing-integration-checks.md): its original four failures are preserved; corrected functional cases passed in run 39082181517, and the static closure passed in run 39082876503; final integration-tree qualification remains open.
- [x] Verify all 66 corrected functional cases and six mocks in the [oracle correction](docs/10-spec-development/2026-10-18-quote-oracle-adapter-correction.md), run 39082181517.
- [x] Close its retained formatter failure and three unrun commands in run 39082876503 through the [12-check mock/static selection](docs/10-spec-development/2026-10-18-quote-oracle-format-closure.md).
- [ ] Review ordinary pull-request CI workload containment before opening the clean integration PR; its full Python selection includes specimens excluded from the finite groups.
- [x] Verify three migration integrity cases and nine phases in run 39066342042.
- [x] Verify valid historical 0012 migration/replay in run 39065290465.
- [x] Verify refusal of unsupported old effects in run 39066342042.
- [x] Prove DDL rollback after the final ALTER in run 39066342042.
- [x] Prove tiny logical restore with generated metadata and valid retained effects in run 39067901565.
- [x] Review and execute the one-case signed-PG18.4-client restore candidate under unchanged limits.
- [ ] Complete broader integration, concurrency and capacity gates before activation.
- [Selected amendment](docs/02-technical-architecture/2026-10-17-bounded-quote-order-effects.md).
  Earlier preparation entries are historical checkpoints, not current completion claims.

## PostgreSQL settings-result correction · 2026-10-17

- [x] Preserve and independently review failed run `39053071575` and cleanup.
- [ ] Review the minimal Result conversion and bounded traceback patch.
- [ ] Qualify the corrected source against all six existing PostgreSQL/DTO cases.
- [ ] Run new focused regressions and the broader integration suite.
- [Evidence and limits](docs/10-spec-development/2026-10-17-postgresql-settings-result-correction.md).

## PostgreSQL-0012 service qualification · 2026-10-17

- [x] Close all six static/contract commands on `559f9f31`, run `39052034132`.
- [ ] Review the finite PG bridge, actual identity evidence and exact candidate.
- [ ] Run its six-case workload once under the existing verified limits.
- [ ] Verify source, migration, protocol, resource and cleanup receipts.
- [ ] Integrate schema 0013 only after receipt-version and payload-admission adaptation.
- [Scope and exclusions](docs/10-spec-development/2026-10-17-postgresql-0012-service-qualification.md).
  Earlier preparation sections are historical checkpoints.

## Static contract subtimeout · 2026-10-17

- [x] Retain first-four-command passes and OpenAPI timeout from run `39051546208`.
- [ ] Review six-second OpenAPI allowance within unchanged global 20 seconds.
- [ ] Obtain complete six-command result, then continue finite PostgreSQL semantics.
- [Rationale and pending scope](docs/10-spec-development/2026-10-17-static-contract-subtimeout.md).
  Previous preparation sections remain historical checkpoints.

## Formatter correction · 2026-10-17

- [x] Recover complete formatter output from run `39051023447`.
- [ ] Review exact observed changes to the two guard/test files.
- [ ] Close all six static commands, then finite PostgreSQL-0012 semantics.
- Earlier preparation sections are historical; no activation is qualified.

## Static output retention · 2026-10-17

- [x] Preserve run `39050280067`: repository and Ruff lint passed, format failed.
- [ ] Review and run bounded direct tool-output retention without catalogs.
- [ ] Apply observed format corrections, then close types and contracts.
- [ ] Continue finite PostgreSQL-0012 qualification after static closure.
- [Evidence and limits](docs/10-spec-development/2026-10-17-static-output-retention.md).
  Earlier preparation blocks remain historical.

## Observed Ruff corrections · 2026-10-17

- [x] Retain all four diagnostic records from run `39049797128`.
- [ ] Review the four exact corrections and obtain all six static results.
- [ ] Qualify the finite PostgreSQL-0012 service cases after static closure.
- One output line is unparsed; the capture remains explicitly incomplete.
  Earlier pending sections below describe historical preparation checkpoints.

## Static diagnostic retention · 2026-10-17

- [x] Independently close failed run `39048370590`; verify cancellation and absence.
- [ ] Review the minimal diagnostic correction without guessed product changes.
- [ ] Run the fixed static gate and retain actionable standard diagnostics.
- [ ] Close actual static findings before PostgreSQL-0012 qualification.
- [Current evidence and pending scope](docs/10-spec-development/2026-10-17-static-diagnostic-retention.md).
  Earlier preparation blocks are historical checkpoints.

## Direct static source repair · 2026-10-17

- [x] Retain static run `39044828140`: repository passed, Ruff failed; later checks unrun.
- [x] Retain repair run `39046578616`: export failed and no patch was retained.
- [ ] Independently review direct source corrections and exact candidate.
- [ ] Execute the unchanged bounded six-command static qualification once.
- [ ] Close all actual static findings before the finite PostgreSQL-0012 gate.
- No generated repair was applied; no complete static or PostgreSQL pass is claimed.
  [Current scope and historical evidence](docs/10-spec-development/2026-10-17-direct-static-source-repair.md).
  Older preparation checklists below are historical, not current results.

## Fixed service static and contract gate · 2026-10-17

- [x] Independently accept [semantic run 39043072145](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/39043072145)
      on `a9450392`/tree `3f9b851f`: six tests, 18 passing ordered phases, zero
      errors/skips, exact source/resource evidence and both absence receipts.
- [ ] Review the new fixed six-tool source, strict failure-only marker/parser,
      exact image additions, unchanged resource ceilings and wrapper assertions.
- [ ] After acceptance, make a fresh remote-parent/trigger preflight and separate
      one-shot publication decision for `codex/quote-service-static-contracts`.
- [ ] Obtain actual static/contracts results for every exact command. A first
      failed tool stops later nodes; report them as unrun. No local check ran.
- [ ] Retain all broader semantics, PostgreSQL, schema/version, hard deadline,
      exposed API/UI, capacity, restore, physical/operator and activation gates.
- All prior consumed workflows and their source-bound results are preserved.
  TypeScript freshness is not compilation; mounted OpenAPI freshness is not
  new-service exposure qualification. [Exact prepared scope](docs/10-spec-development/2026-10-17-quote-service-static-contracts.md).
  Earlier pending blocks below are historical preparation checkpoints.

## Fixed service semantic qualification · 2026-10-17

- [x] Independently accept [corrected run 39041920516](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/39041920516):
      exactly six original tests, all 18 ordered phases, scoped actual source and
      resource evidence and both final absence receipts. This closes that gate.
- [ ] Independently review the new exact source tree, six fixed selectors, one
      late-expiry reachability assertion, workflow identity and unchanged bounds.
- [ ] After acceptance, obtain a fresh remote parent/branch/trigger preflight and
      separate one-shot publication decision. This preparation does not publish.
- [ ] Execute the distinct six semantic nodes once, requiring every protocol,
      scoped source/control/final resource evidence and both absence receipts.
- [ ] Keep static/contracts, full grants/enrollment, APPROVE/REJECT, PostgreSQL,
      hard deadlines, versioned payload admission, API/UI, capacity, restore and
      activation pending. False-flag replay here means the creation receipt.
- Every consumed workflow stays byte-identical and every prior run remains bound
  to its original source. No retry or resource increase follows from preparation.
  [Exact pending scope](docs/10-spec-development/2026-10-17-quote-service-semantic-qualification.md).
  Earlier preparation blocks below remain historical checkpoints.

## Corrected-source service qualification · 2026-10-17

- [x] Independently verify [correction run 39041234055](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/39041234055):
      eight exact passes, zero errors/failures/skips, actual controls and both final absence receipts.
- [ ] Review the minimal new corrected-service workflow and exact unchanged
      six-node source/fixture/guard binding before its unique publication.
- [ ] Execute and qualify the six original service protocols under unchanged
      limits, retaining failure diagnostics and both final absence checks.
- [ ] Keep the two moved pure tests, wider service semantics, PostgreSQL,
      capacity, versioned payload admission and activation gates pending.
- No prior consumed workflow is altered or retried. Earlier preparation blocks
  below remain historical checkpoints; the latest evidence is in this section.

## Initial service collection failure and correction · 2026-10-17

- [x] Preserve [failed run 39039629649](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/39039629649),
      exact source identity and digest-verified artifact `12103397218`.
- [x] Verify actual containment, cancellation and both owned-container absence receipts.
- [x] Identify the independent static collection defect affecting two pure tests.
- [ ] Review the local test separation and closed failure diagnostics exactly.
- [ ] Review and run the separate fixed eight-node correction gate once with the
      frozen outer helper, 20-second deadline and both final absence receipts.
- [ ] Verify corrected collection and original six-case service behavior under
      bounded containment. The consumed original workflow is not rerun.
- [ ] Preserve PostgreSQL, capacity, deadlines, schema/version, routes and activation gates.
- Current result and proposed verification are described in the
  [collection correction](docs/10-spec-development/2026-10-17-service-collection-correction.md).
  The dated preparation blocks below are historical, not current qualification claims.

## Initial six-case service qualification · 2026-10-17

- [x] Reconstruct published guard tree `400a69cb` exactly from current-main tree
      `323661ad` and the 11-file published payload before adding service sources.
- [x] Preserve the successful guard-only bootstrap run
      [39007201961](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/39007201961):
      34 finite guard cases, actual controls/canary and both cleanup receipts.
- [ ] Independently review the exact reconciled tree, frozen manifest and import
      closure before a separately authorized service-trigger publication.
- [ ] Qualify exactly six existing nodes once under the unchanged 20-second
      service ceiling. Service tests, static checks and contracts remain unexecuted.
- [ ] Keep schema 0012 for this initial batch. Schema 0013 and effect-version
      admission are a separate uncombined proposal; no migration/model/registry
      change is included here.
- [ ] Preserve all PostgreSQL, semantic, deadlines, routes/fences/UI, capacity,
      restore, physical/operator and activation gates. Consumed workflows stay
      unchanged; a consumed or skipped service run cannot be replaced implicitly.
- The following candidate/preparation entries are dated historical checkpoints;
  current status and exact scope are in the
  [six-case reconciliation](docs/10-spec-development/2026-10-17-quote-service-six-case-candidate.md).

## Internal quote service candidate · 2026-10-16

- [ ] Independently inspect the exact unmounted service/DTO/effect source.
- [ ] Authorize a named contained venue and verify actual preflight before tests.
- [ ] Execute prepared tiny tests and static/contracts; no RED/GREEN has been observed.
- [ ] Resolve acquisition, synchronous Python and cleanup deadline enforcement.
- [ ] Complete cohesive ingress/API/TS/UI and PostgreSQL/restore evidence before exposure.
- [ ] Retain failed capacity/profile evidence and all activation/operator gates.
- Scope: [unexecuted candidate](docs/10-spec-development/2026-10-16-quote-service-candidate.md).

> Living operational checklist for actions that cannot be proven or completed autonomously from every execution environment. Keep this file current until the corresponding evidence exists in `docs/10-spec-development/execution-state.yaml` and the V0.1 qualification artifact.

## Product stack ordinary closure · 2026-10-16

PR57 head `1d7bd1f6f2aa805e855b2b6c0649905aae5f5fd3`, source tree
`540d963d686dd30bda31e7382b15837eae2c9c44`, was independently qualified in
[CI 38950691834](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/38950691834):
218 actual browser executions at retry 0, 3,789 Python passes with 31 explicit
skips and three warnings in each pass, 928 frontend and one API-client pass,
24 PostgreSQL-wrapper passes and 27 controls. Ordinary runtime, native ARM64,
three ARM builds, security and contained tiny/fixed fixtures also passed.
See `product_stack57_ordinary_closure_20261016` in execution-state.yaml for exact
runs, limits and verified fixed-record bytes/cleanup.

The six dated scope documents below remain historical snapshots. Their pending
claims describe those checkpoints; this block supplies later ordinary evidence.
PR53/54 first browser failures and artifacts remain failed. PR51 maximum and PR56
20-second profile remain failed; QEMU remains failed/non-qualifying. Main48's
original restart cause is unknown. General runtime cleanup has no independent
final absence receipt; contained microfixture absence was independently verified.
No screenshot-pixel review, speedup, percentile or physical-device claim follows.

- [x] Complete independent source/package/body review and ordinary hosted evidence
      for the PR57 tree containing the product stack, excluding experiments51/56.
- [x] Authorize cumulative integration and retarget PR57 to main.
- [ ] Qualify the exact cumulative main-integration candidate. The first docs
      publication triggered checkout `046754f2` against old PR55 before retarget;
      its identical tree does not qualify the main merge. This subsequent
      status-only commit requires fresh review/CI against main.
- [ ] Qualify maximum capacity, nominal latency/contention, application atomicity,
      activation-specific restore, physical devices and operator rollout.

## Reconstructed quote result codecs · 2026-10-16

- [x] Independently review the two-call-only design and unchanged validation boundary.
- [x] Complete tiny differential/count/rollback tests and independent source review.
- [x] Close exact package/body review before publication.
- [x] Qualify published PR57 head `1d7bd1f6` / tree `540d963d` through ordinary CI.
- [x] Preserve PR56's failed 20-second diagnostic, four completed revisions and
      verified stop/absence; no rerun or timing prediction follows from this change.
- [ ] Keep capacity, ordinary latency, contention and restore gates separate;
      see [the narrow codec scope](docs/10-spec-development/2026-10-16-quote-result-codec-once.md).

## Session-bound local sync wake · 2026-10-16

- [x] Reproduce a local commit overlapping an empty-push delta cycle before the fix.
- [x] Check same-session coalescing, immutable IDs, cancellation, error and retry
      deadline behavior with deterministic local tests and controlled clocks.
- [x] Close independent exact final package/body review before publication.
- [x] Obtain later combined-tree hosted browser qualification without changing
      timeouts, assertions or the strict retry-free gate. Preserve failed direct
      artifact 12054078215 and its passing retry as distinct evidence.
- [ ] Keep quote-capacity profile execution and production activation separate;
      see the [bounded fix and timeline](docs/10-spec-development/2026-10-16-session-local-sync-wake.md).

## Administration visual identity · 2026-10-16

- [x] Complete independent exact-source review of the QA-only readiness change.
- [x] Close final package/body review before publication.
- [x] Run later combined-tree direct and aggregate browser qualification with the
      existing retry-free gate; preserve artifact 12051089473 and its failed run.
- [ ] Do not claim a production branding fix or measured original recovery time;
      see the [evidence boundary](docs/10-spec-development/2026-10-16-administration-identity-readiness.md).

## Quote operation replay · 2026-10-16

- [x] Independently review the operation-loop rewrite, frozen differential oracle,
      all 19 invariants and final public/storage validation.
- [x] Close exact final package/document review before publication.
- [x] Complete later combined-tree ordinary hosted qualification; keep any future maximum
      verification separately authorized and the consumed PR51 workflow unchanged.
- [ ] Preserve failed capacity, ordinary-latency, contention, restore and operator
      gates in the [reconstruction scope](docs/10-spec-development/2026-10-16-quote-single-pass-reconstruction.md).

## Quote locked-history byte reuse · 2026-10-16

- [x] Independently review the narrow private count reuse and tiny equivalence
      tests, including the array-depth regression.
- [x] Qualify exact published source before accepting runtime claims.
- [ ] Keep maximum capacity, latency, contention and restore gates open. PR51
      one-shot failed after twelve acknowledged revisions; stop/removal verified.
- [x] Preserve separate PR51 ordinary tiny/fixed success and failed trial evidence
      in the [byte-reuse scope](docs/10-spec-development/2026-10-16-quote-prefix-byte-reuse.md).

## Quote contained microfixture · 2026-10-16

- Diagnostic run 38893517005 isolated an invalid whitespace-containing fixture
  reference; later fixed-fixture success and review are recorded above.

- Fixed-record run 38892696736 failed after containment/canary with cleanup
  verified; inner cause/bytes were unknown at that checkpoint. Later diagnosis
  identified invalid fixture whitespace, and corrected fixed-fixture bytes passed.

- First hosted run 38889970654 failed before canary/PG; cleanup passed. The
  readonly Git correction subsequently passed hosted review; original failure remains.

- [x] Independently review corrected run 38890620234 actual cgroups/privileges,
      cancellation canary, tiny PostgreSQL fixture and final cleanup evidence.
- [x] Review exact-source single-record feasibility bytes/limits and cleanup;
      original micro success does not qualify the new fixed larger record.
- [ ] Separately review maximum fixtures and latency/organization-lock acceptance
      before any new maximum trial. The ordinary fixture has no maximum mode;
      consumed PR51 and PR56 experiments remain excluded and may not be repeated.
- [ ] Keep full capacity/atomicity/restore, application/fence, physical-device and
      operator rollout gates open. No production activation is authorized.
- PR49 actual-main instrumented CI/runtime/security closure is recorded in the
  [preflight scope](docs/10-spec-development/2026-10-16-quote-capacity-preflight.md).
  Original main48 restart cause remains unknown; QEMU remains non-qualifying failed.

## Quote catalog/main46 reconciliation · 2026-10-15

- [x] Preserve the exact catalog and pure-read sources through a normal merge,
      retaining both documentation histories and independent union review.
- [x] Fresh locked Python: 1,831 passes, eight skips, 477 deselections; Node24
      core: 912 passes. Local static/types/contracts and current PWA pass.
- [ ] Complete exact-candidate hosted qualification after local reconciliation;
      main46 postmerge acceptance remains a separate prerequisite. Historical
      per-slice passes below do not qualify the new integrated tree.
- All adoption, application-route, capacity, physical/operator and deployment
  gates below remain open. No real account or installation was changed.

## Quote catalog compatibility · 2026-10-15 local-only slice

The [bounded compatibility slice](docs/10-spec-development/2026-10-15-quote-catalog-compatibility.md)
adds three explicit literals and the current Owner starter snapshot. This is a
separate prerequisite; earlier checkpoint-specific exclusions remain historical.

- [x] Synthetic identity/CLI and generic frontend checks cover frozen legacy
      grants, restrictive intersection, old owner edits, explicit full-current
      owner operations, narrow branding adoption and fresh/stale catalogs.
- [x] OpenAPI changes only two capability-list limits from 19 to 22; regenerated
      TypeScript retains the same representation. Catalog v2, access policy 2,
      operational read maps, SQL0012 and authenticated local schema 7 are unchanged.
- [x] Original bounded local rerun: 704 passes / 156 explicit PostgreSQL/dialect
      skips; core 912, static checks, HTTP smoke and current/pinned PWA builds
      pass. Independent source probes and final document/evidence review are
      closed with no remaining blocker for this bounded local scope.
- [ ] Publication, exact-candidate hosted/native qualification, physical/operator
      acceptance and deployment are not claimed.
- [ ] Separate quote-only operator adoption, protected routes and fresh-authority
      transactions, every stage-3/all-ingress fence, maximum-capacity/restore
      qualification and real enrollment remain unimplemented or unqualified.
      No real accounts, tokens or credentials were changed.

Supported old APIs reject unknown quote literals. A manually preseeded quote
literal in both account and signed token becomes recognized after this catalog
addition; this unsupported state is explicitly outside the non-expansion claim.
The existing frontend also refuses duplicate stored grants without normalizing
or submitting them; exact duplicate preservation is backend evidence only.

## Quote revision read contracts · 2026-10-15 bounded preparation

- [x] Implement and locally verify pure closed metadata/detail DTO projections
      from complete repository snapshots; immutable financial data remains
      separate from current lineage context. Small-fixture suite: 581 passes,
      255 deliberately deselected; 67 new projection cases included.
- [x] Independent source review: no remaining blocker, seven additional small
      cases and the strengthened two-scope continuation test passed.
- [ ] Later exact-source hosted qualification; no PostgreSQL/HTTP/UI or capacity
      claim follows from the pure-slice review.
- [ ] Catalog compatibility is now integrated separately; quote-only adoption,
      fresh narrowed protocol-1 application admission, scoped resolution, transport
      guards/private headers and OpenAPI/client evidence before exposing reads.
- [ ] UI/API exposure, maximum-capacity qualification, complete Task 6 and all
      activation/operator gates remain open. The failed separate 111-operation,
      ~8.4 MB cumulative preflight and held guard review are not superseded by
      small functional tests. No heavy fixture or PostgreSQL test ran here.

See [read-contract scope and evidence](docs/10-spec-development/2026-10-15-quote-read-contracts.md).

## Quote/main45 reconciliation · 2026-10-15 current checkpoint

Normal local merge `d45c22e1`, tree `d8f978f6`, joins reviewed quote parent
`ae249f96` with actual main `19882936`. The incoming observer correction remains
test-only. Both shared documentation histories, SQL0012/local schema 7, the quote
recovery wrapper, three-cycle runtime and mandatory expiry guards are retained.

- [x] Previous combined PR44 head `3dd88d32`, tree `b43c6c94`, passed independently
      reviewed CI 38713762360 on attempt 1: 27 controls, direct/aggregate Python
      each 3,330/23 skips, matching-PG18 quote/branding 24 without skips, inventory 43
      and all 218 browser executions including ten retry-free expiry cases.
- [x] That same earlier tree passed Runtime 38713762511, Security 38713762346,
      three ARM64 builds and the native decoder gate. All11 runtime checks and
      three restart cycles passed. The original restart cause remains unknown;
      successful runs did not exercise hosted failure diagnostics.
- [x] New merge source reviewed independently: 735 passes/188 explicit PG skips,
      observer 12 and configured static checks. Available full local aggregate:
      21 passes, zero failures, five environment blockers; Python 2,898/455 skips,
      core 883. One lost execution session produced no result; the separate full
      second attempt completed. Neither skipped tests nor the lost run are passes.
- [ ] Main45 postmerge CI 38759501221 must finish and have its actual evidence
      reviewed before coordinator publication. No green main45 CI claim is made
      at this checkpoint; its separate runtime/security evidence is not CI.
- [ ] New exact published candidate requires full hosted PostgreSQL/restore,
      direct/aggregate browser, ten retry-free expiry, three-cycle runtime,
      security/native/three-build and DCO qualification before merge.
- [ ] Maximum persisted quote fixtures under unchanged resource limits remain
      unqualified. Exact codec ceilings do not establish PostgreSQL runtime
      capacity; complete Task 6 qualification stays open. The accepted ADR retains
      the capacity gate before activation/stage 3.
- [ ] Routes, grants/adoption, enrollment, all-ingress fences, offline/work/stock
      integration and physical/operator gates remain separate and unactivated.

See the [source-bound reconciliation evidence](docs/10-spec-development/2026-10-15-quote-persistence.md#actual-main45-reconciliation).
Earlier sections below retain their checkpoint-specific pending states and
original failures; they are not substituted for the current candidate's gates.

## Quote persistence · 2026-10-15 planned gates

The candidate now normally merges actual inventory main `5ab7dd7c` at
`3e3b120e`, preserving both source boundaries and all hosted gates. Its full
available local aggregate passed 21 controls with zero failures and five
environment blockers: 2,898 Python passes / 455 skips and 877 frontend passes.
Independent combined review is closed; this is not fresh hosted PostgreSQL,
native browser, expiry repetition or three-cycle runtime qualification.

PR44's first hosted candidate failed direct Python tests and AMD64 runtime.
Direct and aggregate Python each retained two varchar-refusal assertion failures,
2,944 passes and 23 skips. The two tests now require the exact backend-specific
refusal and unchanged retained rows; PostgreSQL requalification is pending.
The runtime passed fresh migration and seven checks, then timed out after the
intentional API stop/start, before any backup. It retained no container logs;
the underlying cause remains unknown. A bounded diagnostic-only runner change
has combined independent source review. Follow-up head `26b589be` passed all
eleven runtime checks and Security on their first attempts, including its single
API restart and generic PostgreSQL restore; this does not explain the original
failure or exercise the new failure diagnostics. A separately reviewed
qualification proposal and its implementation now require three consecutive
fail-fast restart cycles with unchanged readiness deadlines; independent source
review is closed. Exact changed-head hosted evidence remains
pending. Do not retry the failed candidate or infer quote-specific restore passes. See the
[retained failure record](docs/10-spec-development/2026-10-15-quote-persistence.md#first-hosted-candidate-and-runtime-diagnostics).

The [accepted boundary](docs/02-technical-architecture/2026-10-15-quote-persistence-and-online-command-boundary.md)
authorizes repository-first Task 6 only. The additive schema has local SQLite
and independent source evidence; PostgreSQL runtime qualification remains open.

- [x] Additive SQL0012 schema, registration and immutable/tenant constraints on SQLite.
- [x] Bounded private storage codecs/semantic commands and independent boundary review.
- [ ] Exact-source hosted aggregate/security/DCO and SQL0011→0012 PostgreSQL
      migration, race, restore and maximum-fixture runtime evidence.
- [ ] Exact-head three-cycle API restart qualification and all remaining runtime
      checks. Retain the unknown original failure cause even if these pass.
- [x] Implement atomic repository/reconstruction and retain discovered failure regressions.
- [x] Final independent source review and available local qualification: 21 pass,
      zero fail, five environment blockers; hosted/runtime gates remain open.
- [ ] Separate application/grant/capability compatibility and all-ingress fences
      before any quote mutation route is exposed.
- [ ] Separate operator authority, backup/restore and replacement of every old
      server/maintenance writer before first real enrollment. Protocol 1 alone
      cannot fence an old server binary.
- [ ] Later line-coverage, work/reservation, post-transition consent and offline
      integration; initial consent is not an operational quote/inventory journey.

## Main42 postmerge expiry blocker · 2026-10-15

[PR42](https://github.com/IzignaMx/open-cycling-workshop/pull/42) merged normally as
`5ab7dd7c21b9540db7cf9c4df63a3201239251fd`, tree
`fadb25559dcacbd41bbac6ec31bf71fdebb7cc7c`. Its successful exact-tree premerge
[CI38706189653](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/38706189653)
remains valid historical evidence. The separate
[postmerge CI38710698436](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/38710698436)
is **failed** and is not qualified by its other passing controls.

- [x] Postmerge direct80 and aggregate80 browser journeys passed on their first
      attempts; source-bound PostgreSQL43 and both Caddy configurations passed.
      Direct/aggregate Python each completed2,861 checks,14 explicit skips and
      three warnings, including completed fixture teardown. Core877, kernel14,
      sync20/cutover9/clock5, two distinct asset-aware recovery cases and repeated
      seven-asset pinned builds passed. The verifier JSON records27/27 controls.
- [x] Independent bounded visual review inspected42 views from30 current-run
      original captures. Unsent form text survives navigation/disconnection before
      reload; saved local customer and durable pending history survive reload,
      where unsent form inputs are blank. No visible defect was found in the
      inspected regions. This is not physical-device certification.
- [x] Exact-main [runtime/native/three-build gates](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/38710698259)
      and [Security](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/38710698379)
      passed independently reviewed artifacts. The
      [QEMU diagnostic](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/38710698405)
      failed and remains non-qualifying, with cause unproven.
- [ ] Mandatory expiry repetition produced9 passes/1 failure, all retry0.
      Its CDP response-body failure occurred before that attempt selected a
      product or advanced its clock. Steps42/43 and the step49 recheck failed;
      skipped direct contract steps45–48 remain distinguishable from those same
      controls passing inside the aggregate verifier. The generic error text
      does not prove navigation or a product expiry defect.
- [ ] Review and qualify the fresh separate
      [test-owned observer correction](docs/10-spec-development/2026-10-15-inventory-expiry-observer.md)
      with actual full-matrix and ten retry-free native expiry passes. Local VM
      tests and test collection cannot close this gate. Do not rerun unchanged
      failing source merely to obtain a green result.
- [ ] Physical Windows/Android/Raspberry, real touch/browser zoom, screen-reader,
      glare, operator install/grants/recovery and the remaining offline/write MVP
      requirements remain open. No deployment or whole-release claim is made.

## Inherited main43 reconciliation · 2026-10-15

[PR43](https://github.com/IzignaMx/open-cycling-workshop/pull/43) is merged as
`d9381808c61b4682844666eb62967ccbf9afc5b9`, tree
`ac1e5985e7bb89a274755e9ab0bcb2d1ec35778a`. Inventory merge `bcde3c9e`
retains that real commit as its second parent. Every incoming quote source/test,
plan, ADR and evidence blob matches main43; only additive changelog/state conflicts
needed reconciliation, retaining both histories.

- [x] Exact-main [runtime/native/three-build gates](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/38695424876)
      and [security](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/38695424847)
      passed with independently verified artifacts. Native ARM64 took 0.264746s.
- [ ] Main43 CI review is still pending at this checkpoint; inherited results do
      not qualify the combined inventory candidate. The [QEMU diagnostic](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/38695424792)
      failed and remains non-qualifying. Physical/operator acceptance stays open.

## Inherited main41 reconciliation · 2026-10-15

[PR41](https://github.com/IzignaMx/open-cycling-workshop/pull/41) is merged as
`88ee267f2d9fa1e63836ca5c9a47e49f21882fd6`, tree
`aed0ecde7216f815fd5ac1127370bde08c6598d0`. The inventory branch reconciles this
actual merge, retaining the original cache rollback fences, finite offline
coalescer and offline/connected admission-completion regressions. Its two merge
conflicts were additive changelog/state sections; both histories were retained.

- [x] Exact-tree [premerge CI](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/38681739711)
      passed 63 direct and 63 aggregate browser cases with zero flaky/skipped cases,
      27 aggregate controls, 2,375 Python checks (14 explicit skips), 773 frontend
      checks and retry-free 20 sync/order, 9 cutover and 5 clock repetitions.
- [x] [Runtime](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/38681739626)
      passed 11 checks, named-volume restart/restore and two PostgreSQL 18
      asset-aware recovery scenarios. Native ARM64 execution passed in 0.265133s;
      all three builds passed. [Security](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/38681739673)
      passed with zero findings.
- [ ] Main41 postmerge gates are still pending at this checkpoint. Exact-tree
      premerge evidence is not relabelled as a completed postmerge run.
- [ ] [QEMU diagnostic](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/38681739693)
      failed at 2.011531s; original cause remains unproven and this remains
      explicitly non-qualifying. Physical/operator gates remain open.

These inherited results do not qualify the new inventory candidate. Earlier
main40/PR41 failures below remain historical evidence; they are not erased by the
later clean exact-tree premerge result.

## Inherited main40 evidence and current inventory boundary · 2026-10-15

Main40 is `22b32a9e29f5b9dca9d52c2e8d36ac1228047c54`, tree
`d715e514f437e88fa4a5199c7f1a5eaa6e13c5ea`. The unchecked branding candidate
section below is historical, not a statement that its automated gates never ran.
For that exact inherited tree:

- [x] [Postmerge CI](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/38670900575)
      completed 27 aggregate controls, 2,374 Python checks (14 explicit skips), 728
      frontend checks and 63 aggregate browser cases. The separate direct run had
      **62 first-pass cases and one administration clock retry**, zero unexpected
      failures/skips. That result is successful with a retained flake, **not clean**.
- [x] [Disposable runtime and recovery](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/38670900550)
      passed 11 checks, named-volume restart/restored-byte proof and both actual
      PostgreSQL 18 asset-aware recovery scenarios. Three ARM64 builds and actual
      native installed-decoder execution passed under unchanged production limits.
- [x] [Security](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/38670900506)
      passed with zero findings. The exact-tree premerge
      [qualification](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/38667921269)
      also passed 63 direct and 63 aggregate browser cases; bounded visual review
      examined 185 original captures (74 full-page plus 111 elements).
- [ ] [QEMU diagnostic](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/38670900548)
      failed at 2.011187 seconds; original cause remains unproven. It is explicitly
      non-qualifying and does not override the passed native execution criterion.
- [ ] [PR41](https://github.com/IzignaMx/open-cycling-workshop/pull/41) corrects the
      administration test clock and a separately reproduced branding-cache rollback
      boundary. Its first hosted core run failed; final corrected exact-source
      integration/evidence were pending at that historical checkpoint; see the
      later main41 reconciliation summary above.
- [ ] Real operator installation/grant adoption/recovery and physical Windows,
      Android, Raspberry, browser zoom/touch, screen-reader and glare gates remain
      open. Automated recovery does not claim client pending-mutation restoration.

The connected inventory candidate below is a separate change; none of those
inherited results qualify its new source.

## Connected inventory read · 2026-10-15 candidate gates

Latest observed checkpoint: [CI38698004328](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/38698004328),
head `b8d59c216f1d8654ab715bf9bbf7ab92299cbc18`, tree
`5295fd701afc61dbbf19e11580b56ee190729d2e`, passed the isolated kernel step,
43 actual PostgreSQL cases and both Caddy configurations. Independent artifact
review confirms the bounded database/edge proof; runtime/security/native ARM64
and three builds also passed for that tree. Its direct browser report contains
**78 first-attempt passes, one final failure and one retry-pass flake**, zero skips.
The preservation observer counted a legitimate POST delta read as a domain write;
the background-expiry fixture requested a response body after catalog readiness
and received a CDP body-unavailable error. No intervening navigation is recorded;
the error's generic navigation hint does not establish its cause. Those attempts
remain retained. A test-only correction now allows the exact delta-read POST and
consumes the scoped context body at arrival, retaining all original assertions.
Six focused and 877 frontend checks passed locally; 17 browser cases collected
without local execution. The separate aggregate finished with 79 first-attempt
browser passes, preservation failing both attempts and zero flakes/skips. Its
qualification is 25 controls passed and two failed: browser and a PostgreSQL
fixture teardown error after all 2,835 Python test bodies passed (14 skips).
The owned 20,001-product delete exceeded its statement budget while checking
foreign keys. A fixture-only bounded-batch correction preserves transaction
atomicity, scope, constraints and budgets; actual PostgreSQL confirmation remains
required. Independent pixels cover 41 native-resolution regions from 29 originals,
including all four inventory themes, but no post-reload preservation capture was
reached. The changed-head full hosted matrix and physical/operator gates remain
open. Final local Python passed 2,595 with 262 explicit skips and three warnings;
full Ruff/format, the 877 frontend checks and PWA build passed. Independent agent
reviews found no source blocker in the two narrow corrections. These results do
not execute the missing local PostgreSQL/browser gates. The earlier failures below
are historical evidence.

A separate source-bound expiry gate now requires the two existing journeys five
times each, one worker and zero retries under unchanged timeouts. Its own retained
artifact must contain ten fresh passes; failure, skip or incomplete evidence
blocks both the dedicated check and aggregate workflow step. Local collection
confirmed two titles/ten instances and 18 validator plus 25 repository tests passed;
no repetition executed locally. The previous full-Python result predates this
CI-only delta. Changed-head native repetition remains an open gate.

First PR42 [hosted CI](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/38686652539)
ran exact tree `b08a8c5b8267c0b906841d6c93635236eadeebe5`: 2,654 Python passes
(14 skips) and a separate 43-case actual PostgreSQL proof with verified source/plan
hashes. Its Caddy probe failed the first configuration's readiness assertion;
zero configurations completed and the startup cause remains unproven. A narrow
safe-diagnostic runner follow-up preserves all production checks and limits.
The always-run aggregate was 25 controls passed, one failed browser control and
one blocked benchmark; missing Chromium after skipped installation caused 159
BeforeHooks failures across 80 unexecuted journeys. No browser behavior or pixels
were qualified. Keep the exact changed-head gates below open.

Second [CI38689123352](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/38689123352)
retained the readiness failure with safe evidence: connection refused, exit 255,
no OOM, no startup hint and successful teardown (artifact 11951727637). A runner-only
candidate now builds the existing production web image and requires paired raw/
production binary-hash, file-capability and version-launch controls under identical
nonroot restrictions before the two unchanged config probes. The upstream-image
file capability is a concrete hypothesis; actual paired causal proof is still
pending. Local 46 focused and 493 operations passes (three explicit recovery skips)
do not satisfy the actual Caddy, native browser, pixel or physical/operator gates.

The later [CI38691900346](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/38691900346)
head `b3f5ac5ddbabe4fd361d1e743a3da4de749611d8` completed both Caddy configs
and all 43 PostgreSQL cases (verified artifact 11952507761). Equal Caddy binary
bytes launch with raw capability/exit126/EPERM versus production no-capability/
exit0 under the same restrictions. This establishes the tested incompatibility,
not the exact historical exit255 cause. Kernel-browser startup then failed;
local reproduction isolates the owned SQLite fixture calling the guarded
PostgreSQL seed helper. Its narrow correction preserves the guard and browser
assertions. The terminal log confirms that exact guard failure. The always-run
aggregate subsequently executed all 80 journeys: **77 passed and three failed on
both attempts**, zero flaky/skipped cases (artifact 11953836445). This differs
from the earlier missing-Chromium cascades: these were real browser executions.
The stale navigation count, nonexistent customer/delivery event assumption and
already-selected Banco radio focus assumption are corrected with stronger exact
navigation, pending/no-write, and focused Escape/closure assertions. All draft,
journal, geometry and accessibility checks remain. Corrected hosted kernel/direct/
repeat/aggregate and pixel gates stay open; local 871 core passes and 33 collected
affected browser cases are not a corrected browser execution result.
The reconciled local checkpoint subsequently passed 21 aggregate controls with
zero failures and five explicit environment blockers: 2,587 Python passes/262
skips, 871 frontend passes, static/contracts and current/pinned-old PWA builds.
Absent PostgreSQL/Docker/psql and unavailable browser prerequisites keep the
corrected exact-head hosted and physical/operator gates open.

The [bounded read ADR](docs/02-technical-architecture/2026-10-15-connected-inventory-read.md)
and [evidence matrix](docs/10-spec-development/2026-10-15-connected-inventory-read.md)
cover catalog, ledger-derived available quantity and one live movement page only.
SQL0011/local7/baseline-2, grants, commands and operational journals are unchanged.

- [x] Independent interface review before frontend work; independent backend and
      client source reviews, including reproduced and fixed stale-owner,
      account-generation, delayed-timer and metadata-directory recovery cases.
- [x] Local focused functional/strict-wire/privacy tests and actual Uvicorn canary
      output. These are not PostgreSQL lock/deadline or actual Caddy evidence.
- [x] Independent qualification-source review corrections: fail-closed runner
      completion, effective disposable-target guards, actual report-only HTML ZIP
      privacy regression, settled 503 capture and pre-existing local-only journal
      preservation assertions. Actual browser journeys remain unexecuted locally.
- [ ] Exact integrated final Python/frontend/static/contracts/PWA/security/runtime,
      recovery, native ARM64 and three-build qualification on the reconciled exact inventory source.
- [ ] Actual PostgreSQL 18: 43 non-skipped race/budget/cleanup cases and measured
      20,001-product/100,000-movement plans within 2s lock/5s statement/8s total limits.
      `scripts/ci/inventory_read_proof.py` rejects incomplete/stale/source-mismatched
      evidence. Current local result is blocked, not passed.
- [ ] Actual Caddy 2.11.7 local and LAN configs: successful query forwarding followed
      by upstream-unavailable runtime/error query-redaction proof with verified
      isolated CA, safe artifact and confirmed container cleanup.
- [ ] 17 authored native browser journeys with real synthetic API/PostgreSQL data:
      floor0/1 account-only users, partial permissions, paging/signs/private fields,
      scope/product/logout races, committed revocation, idle/background expiry,
      disconnected journal preservation and production service-worker exclusion.
- [ ] Four-theme desktop/tablet/320px/CSS200/forced-colors original screenshots and
      actual pixel review, including complete control words and focus. Collection
      and CSS enlargement are not browser execution or physical qualification.
- [ ] Offline inventory, writes/commands UI, inventory reconciliation and quote
      workflows remain separate future work. No inventory replica/cache/queue or
      production-ready/full-MVP claim is introduced.

## Shared workshop branding · 2026-10-14 candidate gates

The new increment starts from merged main39 `eef9559d8c3e528e79c99898360892188b23b55e`.
Its postmerge 27/27 aggregate controls, 43 direct/aggregate browser cases, runtime,
authenticated restore, security and three ARM64 builds passed. See the separate
[inherited evidence](docs/10-spec-development/2026-10-14-shared-workshop-branding.md#inherited-baseline).
Earlier qualification below does not qualify these new changes. Shared name,
curated palette, canonical logo, explicit inheritance and admitted offline cache
are implemented; exact integrated evidence remains pending. The published
`de5fa029` source passed 63 direct and 63 aggregate browser cases and actual native
ARM64 smoke, but pixel review of 74 original scenes found transparent-logo and
CSS-enlargement word defects. Those results remain tied to that earlier tree;
the corrected renderer and revised ARM criterion require a fresh exact run.

- [ ] Exact-head PostgreSQL0010→0011/migration/lock/revocation tests.
- [ ] Native authenticated schema6→7 preservation, first-admission preferences,
      scope/offline/reload/takeover and old-client regression.
- [ ] Four-theme desktop/tablet/320px and keyboard/zoom/forced-colors screenshots,
      followed by actual pixel review; source/collection is not execution.
- [ ] Same-snapshot database+assets restore into fresh targets, authenticated
      decoded-logo byte comparison, corrupt-latest refusal/earlier recovery and
      stale-token/checkpoint rejection, including mixed-floor operator safeguards.
- [ ] Docker private-volume API save/read, restart ownership/persistence and fresh
      restored byte proof and exact dependency audit.
- [ ] All three ARM64 cross-builds plus actual standard native ARM64 installed-
      decoder execution under unchanged production limits. Missing/skipped native
      execution cannot qualify. Separate QEMU diagnostics retain their true result
      and unproven failure cause; they do not qualify architecture execution.
      Hosted native smoke does not qualify physical Raspberry timing/memory,
      hostile worst-case inputs or installation behavior.
- [ ] Real deployment/content/grant adoption only after separate operator authority;
      no real account, credential, image or installation was changed by implementation.
- [ ] Physical Windows/Android, screen-reader/glare and realistic-capacity recovery
      gates remain open. Public contacts and profile interchange remain follow-on scope.

## Historical administration candidate summary · 2026-10-14

The authoritative inherited source baseline is main38
`79cb4055aeb34344f2182d77e244c8187e9bb71b`. Its authenticated client C **has
executed and passed** exact postmerge CI/browser/native qualification in
[38630382271](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/38630382271),
the eleven-check disposable runtime and isolated restore in
[38630382283](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/38630382283),
and security in
[38630382252](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/38630382252).
See `inherited_base_ci`, `inherited_base_runtime`, and `inherited_base_security`
in the [current administration evidence](docs/10-spec-development/2026-10-14-connected-administration-ui.md).

Earlier C source-checkpoint notes and unchecked hosted browser/restore items below
are historical requests for evidence, subsequently satisfied for this exact
baseline. They do not mean those main38 checks remain unexecuted. Actual
installation changes, real-operator recovery, physical Windows/Android and manual
screen-reader evidence remain open. Cross-built ARM64 images are not hardware
qualification. The new administration source is a separate candidate. Its fourth native run
passed 42 of 43 cases, including user creation/grants and four-theme reflow with
expanded-label focus. The isolated scene-matrix case stopped before its first
capture because a selected radio was asserted after its panel was hidden. The
fixture ordering correction retains all checks and awaits a new exact-tree full
native run and actual state-matrix pixel review. Earlier contaminated images
remain diagnostic, not complete visual-state qualification. No full MVP, production installation or release certification
is claimed.

> **Historical pre-main38 2026-10-14 update:** The historical summary below does not qualify new
> increments. The bounded access-administration API has separate exact-head
> PostgreSQL/upgrade and browser-isolation rollout gates in the
> [current operator section](#2026-10-14--local-account-administration-operator-gates).
> The [isolated identity-kernel rollout section](#2026-10-14--isolated-offline-identity-kernel-and-future-rollout)
> records historical browser/baseline and legacy-recovery gates. New C source
> integrates a distinct authenticated database; its exact-head hosted/browser
> and installation gates remain open in the C section below.
> Neither a complete MVP nor a production/release qualification is claimed.

# Open Cycling Workshop Platform · Manual Actions & Blockers Checklist

> **Resumen histórico de septiembre; no es un estado vigente de release.**
> No todos los gates están cerrados y lo físico no es el único bloqueador.

## 1 · Calificación física Tier 1 (pendiente, no cierre automático de release)

- Seguir el [protocolo seguro actual](docs/11-device-qualification/2026-10-31-safe-tier1-protocol.md)
  y registrar resultados reales en la [plantilla actual](docs/11-device-qualification/2026-10-31-safe-tier1-results.md).
- No ejecutar W1–W8/A1–A7 de agosto. Sus supuestos de credenciales, conectividad,
  reinstalación y presión han sido retirados como instrucciones operativas.
- No cierra R01-T035 automáticamente: requiere su propia evidencia 100,000 y
  baseline física además de los demás gates de recuperación y aceptación.

## 2 · Revisiones manuales de accesibilidad (P1, cierran gates de V0.1)

- Teclado-only sobre toda la UI V0.1+V0.2 (login, alta cliente/orden, acciones de orden, Conflict Center).
- Lector de pantalla: 1 ruta Windows + 1 ruta Android.
- Contraste (default + branding), reduced-motion cuando exista animación.
- Touch targets en la tablet (cubierto parcialmente por A3 del protocolo).

## 3 · Observación de almacenamiento (P0 pendiente parcial)

- Presión de cuota/evicción sigue pendiente con plan separado, límites y recuperación. No ejecutar el antiguo A6 ni llenar discos; revisar el comportamiento actual antes de decidir cambios de persistencia.

## 4 · Gobernanza (cuando aplique)

- **Segundo custodio** → entonces ajustar protección de `main` (1 aprobación, code-owner reviews, `enforce_admins=true`) y trabajar solo vía PR.
- Verificar rechazo DCO de un commit sin firmar en rama de prueba (gate hospedado).
- Revisar visibilidad/owners del repo y administradores de recuperación.
- Descripciones/topics del repo (sin llamarlo producción antes de V1).

## 5 · Operación (cuando exista el host de destino)

- **Compose fresh-install smoke en host Linux limpio** (primera topología real: LAN o Cloud).
- DNS real / TLS cuando se pruebe el borde de producción.
- Re-medir RPO/RTO del drill de backup con volumen realista.
- Backup encryption para la topología administrada (si aplica).
- Decidir y documentar rotación de credenciales/secretos del deploy.

## 6 · Limpieza local discrecional (sin urgencia)

- Ramas locales desechables (los permisos del agente bloquean `git branch -D`): `git branch -D feat/inc2-t1-t2-inventory feat/v02-* docs/* feat/e2e-conflict-path ...`
- Tag `archive/pre-consolidation-2026-08-30` borrable tras validar Actions.
- Contenedores Docker locales (`ocwp-pg-e2e`, `ocwp-dev-postgres-1`) apagables si no se sigue desarrollando.
- Ruta de drift: `apps/web/.tmp-*` y `test-results/` ya están gitignored.

> Detalle completo y evidencia histórica de cada ítem: secciones siguientes de este archivo.

### P0 · Restaurar el repositorio remoto desde el bundle autoritativo

> **Completado el 2026-08-30 por vía alternativa y verificada.** En lugar del bundle binario (cuyo fragmento subido a GitHub estaba truncado), se consolidó desde la carpeta local declarada autoritativa por el propietario, con auditoría previa del remoto (solo staging de rescate: 7 archivos, 0 artefactos, 0 releases, 0 tags; el helper ya estaba versionado localmente).

- [x] Consolidación a `main` desde entorno Git autenticado con DCO (commit `390241e`, 218 archivos).
- [x] Verificación de ida y vuelta: `git fetch` de vuelta y comparación de commit SHA + tree SHA (`390241ed…` / `91ea15cc…`) — idénticos.
- [x] Respaldo del estado pre-consolidación en el tag `archive/pre-consolidation-2026-08-30` (contiene también el histórico de `bootstrap/v0.1` como ancestro).
- [x] `bootstrap/v0.1` eliminada tras verificar que era ancestro del estado respaldado; solo queda `main`.
- [x] Confirmado que `_consolidation-probe.txt`, fragmentos `_repo_bundle/` y bootstrap temporales NO aparecen en el árbol final.
- [x] `REPOSITORY-RESTORE-REQUIRED.md` ya no aplica: el árbol completo reemplazó al bootstrap parcial.

> Este paso es manual únicamente cuando el entorno del agente no dispone de transporte Git autenticado capaz de subir el pack binario sin alterarlo. No sustituirlo por copiar archivos individualmente: la verificación de tree SHA es la garantía de integridad.

## How to use this checklist

- Check an item **only after evidence exists**. A command being expected to work is not evidence.
- Prefer attaching or linking evidence from GitHub Actions, release artifacts, screenshots, logs, device test records, restore reports, or ADR/RFC records.
- When a blocker is resolved, update both this checklist and `docs/10-spec-development/execution-state.yaml` in the same pull request/commit.
- Do not delete completed entries; mark them complete and add evidence so the history remains auditable.
- Never paste secrets, passwords, private keys, production tokens, customer PII, payment data, or backup encryption keys into this file.

## P0 · Repository integrity and GitHub governance

- [x] **Confirm `main` contains the complete authoritative repository tree.**
  - Evidence (2026-08-30): root commit `390241e` pushed from the audited local tree; remote fetched back and commit/tree SHAs verified identical; 218 tracked files.
- [x] **Confirm `bootstrap/v0.1` is either intentionally retained or removed after consolidation.**
  - Evidence: deleted 2026-08-30; it was an ancestor of the archived pre-consolidation state (tag `archive/pre-consolidation-2026-08-30`); `main` is the single canonical branch.
- [x] **Protect `main`.** (2026-08-31)
  - Pull requests required; required status checks `verify` (CI) and `security` (Security) on up-to-date branches; force-push and deletion blocked; conversation resolution required.
  - Bootstrap-phase policy: 0 approving reviews required and `enforce_admins` OFF — the Founding Maintainer remains the only custodian, so admin merge is the documented break-glass path until a second custodian exists. Tighten (1 approval, code-owner reviews, enforce for admins) when governance milestones add custodians.
- [x] **Configure CODEOWNERS enforcement for high-risk paths.**
  - Evidence: `.github/CODEOWNERS` versioned mapping auth/identity, sync (server + web), migrations, plugin SDK, CI/security/release tooling and the execution-state documents. Code-owner review _requirement_ stays OFF during the solo-custodian bootstrap (same break-glass rationale).
- [ ] **Enable GitHub security capabilities available to the repository/account.**
  - Dependabot alerts/updates where appropriate.
  - Secret scanning and push protection where available.
  - Code scanning / CodeQL or an equivalent SAST path.
- [ ] **Verify DCO enforcement on hosted CI.**
  - Evidence: a compliant PR passes and a deliberately unsigned test commit is rejected in a safe test branch/fixture workflow.
- [ ] **Review repository visibility, organization ownership and recovery administrators.**
  - At least two independent custodians before V1 where governance requires it.
- [ ] **Set repository description, topics and project links.**
  - Avoid calling the software production-ready before V1 release gates pass.

## P0 · Lockfiles and reproducible dependency installation

- [x] **Generate and commit `uv.lock` using a runner with PyPI access.**
  - Evidence (2026-08-30): generated via CI artifact then regenerated locally after adding `httpx`; `uv lock --check` clean; `uv sync --all-packages --group dev --locked` passes from scratch.
- [x] **Generate and commit `pnpm-lock.yaml` using the pinned pnpm/Corepack version.**
  - Evidence (2026-08-30): generated by the CI workflow artifact; `pnpm install --frozen-lockfile` passes from scratch locally (pnpm 11.17.0).
- [x] **Download the `v0.1-lockfiles` GitHub Actions artifact if CI generated the initial lockfiles.**
  - Evidence: downloaded, diffed against regenerated local locks, committed.
- [ ] **Run dependency vulnerability audits against committed locks.**
  - Python: `pip-audit`/approved equivalent through the pinned uv environment.
  - JS: the approved pnpm audit/dependency review path.
  - Document accepted exceptions with expiry dates and rationale.

## P0 · Python runtime and PostgreSQL 18.4 qualification

- [x] **Install/verify psycopg v3 in a clean supported Python 3.13 environment.**
  - Evidence (2026-08-30): real connections and transactions against local Docker `postgres:18.4-trixie`.
- [x] **Run the PostgreSQL integration suite against PostgreSQL 18.4.**
  - Evidence: `services/platform/tests/db/` 5/5 passed with `OCWP_TEST_DATABASE_URL` on the dedicated `ocwp_e2e` container (host port 5434).
- [x] **Run Alembic `0001 → HEAD` against an empty PostgreSQL 18.4 database.**
  - Evidence: `test_postgres_18_migrates_to_head_with_expected_v01_tables` passed; E2E seed script repeats the empty→head path on every run.
- [ ] **Run migration preservation tests from every supported prior schema snapshot once those snapshots exist.**
  - Partial evidence (2026-12-19): one starting point, schema 0004 to 0014 on synthetic data, in the [rehearsal receipt](docs/10-spec-development/2026-12-19-upgrade-rollback-rehearsal.md). This stays open until the supported snapshots are defined.
- [x] **Verify `postgresql://` and `postgres://` provider URIs are normalized to psycopg v3 and work end-to-end.**
  - Evidence: `tests/db/test_database_url.py` 3/3 green plus real psycopg connections through the normalized URL.
- [ ] **Verify tenant/location foreign-key invariants on PostgreSQL, not only SQLite surrogate tests.**
  - Partially evidenced 2026-08-30: a real FK violation surfaced and was fixed (users-before-tenancy ordering in the E2E seed and `ocwpctl bootstrap admin`); keep open until negative cross-tenant tests run against PostgreSQL explicitly.
- [ ] **Verify `FOR UPDATE SKIP LOCKED` job-claim semantics with concurrent PostgreSQL workers.**

## P0 · Full static analysis and formatting gates

- [x] **Run Ruff lint in the real uv environment.** — Evidence (2026-08-30): `ruff check` green after fixing 132 violations.
- [x] **Run Ruff format check.** — Evidence: green.
- [x] **Run mypy using the committed configuration.** — Evidence: 0 issues in 48 files.
- [x] **Run ESLint from the installed pnpm workspace.** — Evidence: green after globals/shim/exemption configuration.
- [x] **Run Prettier check from the installed pnpm workspace.** — Evidence: green after formatting and ignoring generated artifacts.
- [x] **Resolve every real error instead of weakening configuration to make CI green.**
  - All fixes are code-level; the only suppressions are the documented `static-shims.d.ts` exemption (ambient module declarations) and underscore omission pattern for rest siblings.
- [x] **Record any intentional suppression with a narrow scope and explanatory comment.** — See `eslint.config.mjs`.

## P0 · Production PWA build and browser E2E

- [x] **Build the real Vite PWA from committed lockfiles.**
  - Evidence (2026-08-30): `pnpm --filter @ocwp/web build` exits 0; `dist/sw.js` + workbox precache generated (5 entries).
- [x] **Inspect generated Service Worker and manifest.**
  - Evidence: generateSW with `navigateFallback: /index.html`; `preview.proxy` added so the production preview reaches the backend (previously missing).
- [x] **Run hosted Playwright + axe Golden Slice.**
  - Evidence (2026-08-30, local Windows, CI-mode against `vite preview` + PostgreSQL 18.4): login with persisted user; SW readiness; offline customer creation; offline reload persistence of customer and pending mutation; reconnect with exactly-once application; queue drains; second browser context converges; zero axe `serious`/`critical` violations. **Pending: repeat green on GitHub-hosted CI.**
- [x] **Persist Playwright traces/screenshots on failure in CI.** — Configured (`trace: retain-on-failure`, artifacts verified on failure).
- [x] **Confirm browser E2E uses production `vite preview`, not only the development server.** — Verified locally with `CI=1`; hosted confirmation pending the CI run.

## P0 · IndexedDB / Dexie qualification

- [x] **Run SPK-001 with at least 100,000 representative local records.**
  - Evidence (2026-08-31, desktop component): real Chromium 151 headless via Playwright — 100,000 records (256-byte payloads) in a single transaction: write **43,250 ms**, count+sample read **149.5 ms**, `status: pass`. The benchmark runner now drives the page through Playwright waiting for the page's real completion signal (`title === DONE`); the previous `--virtual-time-budget` + `--dump-dom` approach never completes on Windows Chromium because virtual time does not advance while IndexedDB IO is pending.
  - Remaining: repeat on Android tablet and on physical Windows hardware to close R01-T035.
- [x] **Run pending-mutation persistence across reload while offline.**
  - Evidence (2026-08-30): Golden Slice reload-while-offline step passed with customer + queued mutation intact. Browser/OS restart persistence still pending (P1 device tests).
- [x] **Prove Dexie migrations preserve queued mutations.**
  - Evidence (2026-08-31, hosted CI green on PR #4, run 33447612587): `e2e/dexie-migration-persistence.spec.ts` seeds a raw version-1 database (v1 store/index layout) with a pending create, the app upgrades the store to schema v2 in place and the preserved mutation syncs with the queue drained.
- [ ] **Test quota pressure and clear user-facing recovery behavior.**
- [ ] **Document Android storage-eviction behavior and recovery procedure.**
- [ ] **Never use “delete IndexedDB” as the normal migration/recovery strategy.**

## P0 · Tier 1 physical device qualification

> **Protocolo seguro vigente:** usar `docs/11-device-qualification/2026-10-31-safe-tier1-protocol.md` y `docs/11-device-qualification/2026-10-31-safe-tier1-results.md`. Los gates listados abajo siguen pendientes; conflicto, reinstalación y presión no se ejecutan mediante el ensayo básico T1–T8.

- [ ] **Windows Tier 1 test.**
  - Supported Chromium-based browser.
  - Install PWA.
  - Offline create/update.
  - Reload offline.
  - Reconnect/sync.
  - Conflict path.
  - Accessibility/keyboard smoke.
  - Update/reinstall behavior.
- [ ] **Android tablet Tier 1 test.**
  - Install PWA.
  - Touch targets and Workshop Mode usability.
  - Offline persistence across app/process restart.
  - Connectivity switching Wi‑Fi ↔ offline ↔ Wi‑Fi.
  - Storage pressure/eviction behavior.
  - Camera/file permission behavior when implemented.
- [ ] **Record actual models, OS versions, browser versions and results.**
- [ ] **Do not claim Tier 1 support from emulator-only evidence.**

## P0 · Docker Compose and server runtime

- [x] **Run `docker compose -f infra/compose/docker-compose.dev.yml config`.**
  - Evidence (2026-08-31): valid after fixing the postgres volume mount to the postgres-18+ layout (`/var/lib/postgresql` parent, not `.../data` — the 18.4 image refuses the old layout).
- [x] **Build API and worker images from scratch.**
  - Evidence: `docker compose up -d --build` — uv-based image build (python:3.13-slim-trixie), system user `ocwp`.
- [x] **Start PostgreSQL 18.4 + API + worker via Compose.**
  - Evidence: postgres `healthy`, api `healthy`, worker `Up`.
- [x] **Verify `/health/live` and `/health/ready` semantics.**
  - Evidence: live `{"status":"ok"}` (process) and ready `{"status":"ready","environment":"development"}` (alembic migrated + DB reachable).
- [x] **Verify only intended ports are exposed.**
  - Evidence: only `127.0.0.1:8000->8000` published; postgres `5432/tcp` internal only.
- [x] **Verify containers run non-root where specified.**
  - Evidence: api and worker run as `ocwp` (uid 10001, per Dockerfile); postgres uses the official image's root entrypoint (drops to the `postgres` user for the server process) — documented, image-standard.
- [x] **Verify secrets are provided through the documented mechanism and not committed.**
  - Evidence: `OCWP_AUTH_SECRET_FILE=/run/secrets/auth_secret`, file under gitignored `infra/compose/secrets/`, confirmed with `git check-ignore`.
- [x] **Run smoke after a full `down`/`up` cycle.**
  - Evidence (2026-08-31): full `down` → `up` → ready again, data persisted (organizations=1, users=1), login over HTTP succeeds. Also validated `ocwpctl bootstrap admin` on the fresh install against real PostgreSQL 18.4 (`created: true`) — this exercises the FK parent-flush fix from the consolidation session.
- [ ] **Fresh-install Compose smoke on a clean Linux host** (hosting target topology) — the Windows Docker evidence above covers the stack behavior; repeat on the first production-like host.

## P0 · Backup, restore and recovery evidence

- [x] **Run a real PostgreSQL backup with the repository tooling.**
  - Evidence (2026-08-31): `scripts/database/backup_postgres.py` via its runner indirection executing the official `pg_dump` (custom format, 19,350 bytes) inside the compose `postgres:18.4-trixie` container.
- [x] **Restore that backup into a clean PostgreSQL instance.**
  - Evidence: `pg_restore` into a fresh `postgres:18.4-trixie` container with an empty `ocwp` database.
- [x] **Run consistency/smoke checks against the restored database.**
  - Evidence: public-schema table set identical (9 tables incl. `alembic_version`); row counts identical (organizations/locations/users).
- [x] **Record measured RPO/RTO for the tested topology.**
  - Evidence: backup+verify 0.43 s, restore 0.42 s on the dev dataset (Windows/Docker); RPO equals the operator's backup schedule, dumps are point-in-time consistent. Re-measure on realistic data volume before production claims.
- [ ] **Verify backup encryption and key recovery procedures for managed deployments.** (applies when the managed topology exists)
- [x] **Test failure where the latest backup is corrupt/unavailable and document fallback.**
  - Evidence (2026-08-31): corrupt-generation drill — generation 2 truncated to 25% is rejected by the repository tooling (`pg_restore --list`: end-of-file, 0.19 s), fallback to generation 1 restores into a clean instance (0.29 s) with the generation-1 state and identical schema. Documented procedure: keep ≥2 generations, verify each with `pg_restore --list` after writing, fall back to the previous verified generation, restore into a clean instance and run consistency checks before declaring recovery.
- [x] **Do not mark backup support complete until restore is proven.** — proven for the dev topology above.

## P1 · GitHub Actions qualification artifacts

- [x] **Run `.github/workflows/ci.yml` manually once after repository consolidation.**
  - Evidence (2026-08-31): green on push `d60ed4e`, run 33356009981 — includes PostgreSQL 18.4 service, full static analysis, production PWA build, Playwright golden slice and the qualification verifier.
- [x] **Run `.github/workflows/security.yml` manually once after repository consolidation.**
  - Evidence: green on push `d60ed4e`, run 33356010020 — gitleaks (pinned image v8.30.1), REUSE 216/216, pip-audit, Trivy 0.63.0 with zero CRITICAL/HIGH.
  - Coverage qualification (2026-10-14): this preserves the historical workflow conclusion. PR38 later demonstrated that a green badge can conceal zero-history Gitleaks coverage and an audit without project input. Actual history/locked-project coverage requires separate current evidence; no assertion is made that the older run had the same specific failure.
- [x] **Download and inspect `v0.1-qualification.json`.**
  - Evidence: schema 2, `ci: true`, 26/26 checks pass, overall `partial` only on environment/manual gates (psql client, IndexedDB 100k benchmark, physical devices).
- [x] **Ensure the qualification artifact records the exact Git commit SHA and runtime versions.**
  - Evidence: `git_sha d60ed4e493c0827430e77a4c7f4b69c0349cf8b7` with Python/Node/platform metadata.
- [x] **Archive the successful V0.1 qualification artifact as release/checkpoint evidence.**
  - Evidence (2026-08-31): pre-release `v0.1.0-qualification.2026-08-31` on qualified commit `456c7bc` (CI run 33448325753) with `v0.1-qualification.json` attached (status `passed`, 27/27 checks, `ci: true`).
- [x] **Investigate flaky jobs rather than rerunning until green.**
  - Every failure in the loop was root-caused (trivy tag, gitleaks license, REUSE coverage, env-var override in the migration test, pnpm-from-Python tool resolution) and fixed at the cause.

## P1 · Security and privacy manual review

- [ ] **Review authentication/session lifecycle manually.**
  - disabled users
  - `session_version` revocation
  - expired JWT
  - tenant scope changes after token issuance
- [ ] **Run authorization abuse tests for cross-organization and cross-location access.**
- [ ] **Review logs for secrets/PII leakage.**
- [ ] **Review upload/file handling before exposing customer attachments publicly.**
- [ ] **Threat-model any new external integration before enabling it by default.**
- [ ] **Perform a dependency/supply-chain review before the first public stable release.**
- [ ] **Establish private security-reporting contact and test the handling process.**

## P1 · Accessibility manual qualification

- [ ] **Keyboard-only review of all V0.1 interactive UI.**
- [ ] **Visible focus review.**
- [ ] **Screen-reader smoke with at least one Windows and one Android-supported path before V1.**
- [ ] **Contrast review for default and white-label branding paths.**
- [ ] **Reduced-motion behavior review when animations are introduced.**
- [ ] **Touch-target review on physical Android tablet.**

## P1 · Sync chaos/recovery qualification

- [x] **Duplicate mutation delivery.**
  - Evidence (2026-08-31): service-level chaos baseline plus browser `e2e/sync-chaos.spec.ts` — the same mutation reaches the server three times (two out-of-band replays plus the app retry after a lost response) and applies exactly once: single change-feed entry, server version 1, queue drained.
- [x] **Out-of-order mutation delivery.**
  - Evidence: deterministic reorder coverage in `services/platform/tests/sync/test_chaos_baseline.py` (service level); the browser suite covers the delivery-duplication and retry paths end to end.
- [x] **Temporary 5xx/network failures with retry/backoff.**
  - Evidence (2026-08-31): new bounded exponential backoff policy (`apps/web/src/sync/retry-policy.ts`, core-tested: 2 s→30 s cap, 8 attempts, then stops) applied to both offline and error states; browser chaos spec injects two 503 responses and converges with the queue drained.
- [ ] **Permanent validation failure appears in Conflict Center.**
- [x] **Concurrent edit conflict from two devices.**
  - Evidence (2026-08-31): `e2e/conflict-path.spec.ts` — online create (v1), remote concurrent update via API while the device is offline, stale local edit queued (base_version 1), reconnect push yields a real server conflict; visible in Conflict Center, mutation leaves the retry queue, device converges to the winning edit and the incident persists across reload.
- [ ] **Cursor durability across restart.**
- [x] **Remote change with wrong tenant/location scope cannot advance local cursor.**
  - Evidence (2026-10-13): PR #21; 29 new core cases plus two production-PWA
    rollback/reload/recovery journeys. Hosted CI run 38380494341 passed all nine
    E2E tests and 27 qualification checks; exact head/merge/tree evidence is in
    `docs/10-spec-development/2026-10-13-sync-pull-scope-integrity.md`.
- [x] **Large reconnect batch does not lose valid operations when one mutation conflicts.**
  - Evidence (2026-08-31): service-level batch isolation test (`test_sync_api.py`) plus browser chaos — three queued mutations with a stale middle entry reconnect into one push; both independent valid creates apply, the conflict surfaces in the Conflict Center and the queue drains.

## P1 · GitHub/community administration

- [ ] **Publish/verify `SECURITY.md`, `GOVERNANCE.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `MAINTAINERS.md` and license files on `main`.**
- [ ] **Configure issue/PR templates and labels once the project opens to external contributions.**
- [ ] **Publish `TRADEMARKS.md` before V1 branding/certification is used publicly.**
- [ ] **Establish at least two custodians for release/security/domain/package assets per governance milestones.**
- [ ] **Decide when the Founding Maintainer bootstrap conditions are satisfied and record the transition.**

## P1 · Operational environment decisions that require a human/operator

- [ ] **Choose the first supported installation topology to qualify operationally:** LAN recommended for multi-user/no-WAN, or a controlled Cloud instance.
- [ ] **Provide real DNS/domain when testing TLS/production edge behavior.**
- [ ] **Provision backup storage owned/recoverable by the operator/customer.**
- [ ] **Choose email/WhatsApp/payment providers only when the implementation milestone actually requires them.**
- [ ] **Keep provider credentials outside Git and document rotation/revocation.**
- [ ] **Validate jurisdiction-specific fiscal/payment requirements with appropriate local professionals before selling them as compliant functionality.**

## P2 · Release/handoff readiness before declaring V0.1 complete

- [ ] `uv.lock` committed and frozen install proven.
- [ ] `pnpm-lock.yaml` committed and frozen install proven.
- [ ] All Python/TS static checks pass.
- [ ] PostgreSQL 18.4 integration passes.
- [ ] Production PWA build passes.
- [ ] Golden Slice browser E2E passes.
- [ ] IndexedDB 100k spike evidence recorded.
- [ ] Windows physical qualification recorded.
- [ ] Android tablet physical qualification recorded.
- [ ] Compose runtime smoke passes.
- [ ] Backup + restore drill passes.
- [ ] Security workflow passes or has explicitly accepted, time-bounded risk records.
- [ ] Accessibility gates for V0.1 scope pass.
- [ ] `v0.1-qualification.json` is tied to the exact release candidate SHA.
- [ ] `execution-state.yaml` contains no unresolved V0.1 blocker that is a release gate.
- [ ] Only then change V0.1 from `partial` to its completed/qualified state and begin V0.2 Workshop Core.

## Evidence log

Add durable evidence below instead of editing completed checklist history away.

| Date       | Item                                   | Evidence                                                                                                                                                                                                                     | Commit / artifact                                      | Notes                                                                                              |
| ---------- | -------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------ | -------------------------------------------------------------------------------------------------- |
| 2026-08-30 | Repository consolidation               | Remote audited (staging only, nothing unique); local tree pushed to `main`, round-trip SHA verified; pre-consolidation state archived in tag                                                                                 | `390241e` · tag `archive/pre-consolidation-2026-08-30` | GitHub canonical from this point                                                                   |
| 2026-08-30 | Lockfiles + frozen installs            | CI-generated, locally regenerated after `httpx`; `uv sync --locked` and `pnpm install --frozen-lockfile` green                                                                                                               | gate-fix commit                                        | unblocks reproducible installs                                                                     |
| 2026-08-30 | Full static analysis                   | Ruff (132 fixes), mypy (48 files), ESLint, Prettier all green locally                                                                                                                                                        | gate-fix commit                                        | no configuration weakened                                                                          |
| 2026-08-30 | PostgreSQL 18.4 integration            | Docker `postgres:18.4-trixie`; db tests 5/5; empty→head migrations; FK ordering bug found & fixed                                                                                                                            | gate-fix commit                                        | host port 5434 (5432/5433 occupied)                                                                |
| 2026-08-30 | Production PWA build                   | `vite build` green with SW + precache; `preview.proxy` added                                                                                                                                                                 | gate-fix commit                                        | build was never previously executable                                                              |
| 2026-08-30 | Golden Slice E2E                       | CI-mode `vite preview` + PG 18.4: offline create, reload persistence, exactly-once reconnect sync, two-browser convergence, axe zero critical/serious                                                                        | gate-fix commit                                        | browser `fetch` Illegal-invocation bug fixed; retry-while-offline added                            |
| 2026-08-31 | Compose fresh-install smoke            | Build from scratch; live/ready health; ports audit (only 127.0.0.1:8000); api+worker as `ocwp`; secrets gitignored; down/up cycle with persisted data and successful login; `ocwpctl bootstrap admin` on real PG 18.4        | runtime-gates commit                                   | postgres-18+ volume-mount fix (`/var/lib/postgresql`)                                              |
| 2026-08-31 | Backup + restore drill                 | Repository tooling → real `pg_dump`/`pg_restore` in postgres:18.4 containers; clean-instance restore; identical tables (9) and row counts; 0.43 s backup / 0.42 s restore (dev dataset)                                      | runtime-gates commit                                   | RPO = operator schedule; re-measure on production-like volume                                      |
| 2026-08-31 | IndexedDB 100k benchmark               | Real Chromium 151 via Playwright: 100k records, write 43,250 ms, count+sample 149.5 ms, status pass                                                                                                                          | runtime-gates commit                                   | `--virtual-time-budget` never completes with pending IDB IO; driver now waits for `title === DONE` |
| 2026-08-31 | `main` protection + CODEOWNERS         | PRs required, checks `verify`+`security` required, force-push/deletion blocked, conversation resolution; CODEOWNERS for high-risk paths                                                                                      | governance config + CODEOWNERS commit                  | solo-custodian bootstrap: 0 approvals, enforce_admins OFF (documented break-glass)                 |
| 2026-08-31 | V0.1 qualification artifact **passed** | Hosted run 33358054057 on `31518cc`: overall **passed** — IndexedDB 100k hosted (100k records, 39,412 ms write, 104.7 ms read, ubuntu) and browser E2E hosted green                                                          | `31518cc` artifact `v0.1-qualification`                | first overall-passed artifact in project history                                                   |
| 2026-08-31 | `main` protection active               | API PUT branches/main/protection: PRs required, checks `verify`+`security` required (strict), force-push/deletion blocked, conversation resolution required, `enforce_admins=false` (documented break-glass)                 | repository settings                                    | solo-custodian bootstrap policy recorded above                                                     |
| 2026-08-31 | R01-T021 browser conflict-path         | New `e2e/conflict-path.spec.ts` green locally with the golden slice (2/2, 9.7 s) and on hosted CI: real stale-base_version conflict → visible Conflict Center → queue drain → convergence → persistence after reload         | `feat/e2e-conflict-path` PR                            | first explicit hosted browser conflict evidence                                                    |
| 2026-08-31 | R01-T036 browser chaos                 | `e2e/sync-chaos.spec.ts`: triple delivery of one mutation → exactly once (1 feed entry, server v1, queue drained); two injected 503 → bounded backoff (retry-policy, core-tested) → convergence. Suite 4/4 in 19.9 s locally | PR `feat/sync-retry-backoff-browser-chaos`             | closes duplicate/out-of-order/5xx-retry chaos items                                                |
| 2026-08-31 | Dexie migration + batch isolation      | New `e2e/dexie-migration-persistence.spec.ts` (raw v1 DB → in-place upgrade → preserved queue entry syncs) and large-batch conflict isolation (service test + browser chaos). Local suite 6/6 in 26.7 s; pytest 100/100      | PR `feat/dexie-migration-and-batch-isolation`          | Dexie item flips to checked once this PR's hosted CI is green                                      |

## 2026-10-13 · Scoped pull integrity evidence

- [x] Hosted `sync-scope-integrity.spec.ts` journeys verified for PR #21.
      CI run 38380494341: 177 Python tests, 72 frontend tests, nine browser journeys,
      and 27 qualification checks passed. Both foreign-payload cases prove atomic
      rollback and durable client reload/recovery. Head, synthetic test merge, tree,
      and artifact IDs are recorded in the increment specification. The local
      Chromium policy block was respected. Physical-device qualification and
      TC-SYNC-003 server-restart evidence remain separate, unresolved gates.

## 2026-10-13 · Quote domain Task 4

- Quote arithmetic and immutable revisions have 106 focused tests passing locally;
  [Task 4 evidence](docs/10-spec-development/2026-10-13-quote-domain.md) tracks final
  qualification and hosted CI. This is a pure-domain increment, not a working
  quote workflow or a qualified release.
- No new operator action is required for the pure calculations. PostgreSQL,
  browser, physical-device and other existing manual release gates remain open
  where their own evidence is absent. Inventory API Task 3 was integrated through PR #22 on 2026-10-14.

## Inventory API · Migration 0007 operator boundary

- If migration 0007 reports duplicate reservation finalizations, stop inventory
  writes, take a verified backup, and review the conflicting RELEASE/CONSUME
  history before retrying. The migration deliberately blocks instead of
  deleting or rewriting movements. Do not bypass the guard by removing rows.
- Legacy standalone CONSUME entries are not automatically repaired: an existing
  physical-issue ADJUST may be unlinked. Reconciliation needs operator evidence
  and a reviewed history-preserving procedure.
- See `docs/02-technical-architecture/2026-10-13-inventory-command-atomicity.md`.
  This is a conditional operational boundary, not evidence that deployed data
  contains duplicates. Existing physical-device qualification remains open.

## Local workshop MVP / laptop-to-Raspberry (2026-10-14)

- [ ] Qualify the additive local Compose runtime on the actual laptop and Docker installation; hosted Linux results do not prove Docker Desktop permissions or host behavior.
- [ ] Identify Raspberry model, RAM, 64-bit OS, SSD/storage capacity, network and power resilience before promising suitability.
- [ ] Prepare secret-file ownership for the container identities on the destination; do not make credentials world-readable. Review Windows/Docker Desktop ACL behavior separately.
- [ ] Establish trusted LAN HTTPS before using PWA features from other devices; do not bypass browser certificate/security warnings.
- [ ] Execute clean-target restore and asset transfer with realistic data, verify identities/counts and business workflows, and measure RPO/RTO.
- [ ] Drain or preserve browser mutation queues before changing origins; a database dump does not include unsynchronized IndexedDB records.
- [ ] Establish encrypted off-device backup and verified retention; database-only tooling is not full installation recovery.

See [MVP acceptance plan](docs/10-spec-development/2026-10-14-local-workshop-mvp.md).
These entries do not close existing physical/manual V0.1 gates or authorize deployment.

## Effective identity/sync hardening: malformed legacy identities

- If a previously queued operation or stored receipt contains blank/whitespace
  identity fields, the hardened sync service returns a permanent conflict. Keep
  the queue, receipt and original business/event history intact for reviewed
  reconciliation. Do not clear IndexedDB, delete the receipt, substitute a
  normalized ID or retry under a new mutation ID as an automatic workaround.
- This is a conditional recovery boundary, not evidence that a real installation
  has malformed data or a new setup step for canonical IDs. See the
  [scope and evidence](docs/10-spec-development/2026-10-14-effective-identity-sync-authority.md).

## 2026-10-14 · Sync chaos setup regression

- [x] Verify the corrected large-batch setup and deterministic regression on
      hosted CI. PR #24 red run 38541165450 reproduces the legacy readiness
      helper resolving with a pending create. Green checkpoint 01f7c5e, run
      38542610878, passed all ten browser journeys, ten retry-free repetitions
      (five per affected journey), and a further ten-journey qualification pass.
      Artifact 11883580431 passed all 27 checks with zero blockers. Security and
      DCO passed. The exact-three conflict assertions remain intact. Subsequent
      base/evidence reconciliation commits require their own exact-head CI;
      see the dedicated sync-chaos setup document and current PR #24 checks.

## 2026-10-14 · Structural themes and personal presentation

- [ ] Review hosted screenshots for Banco, Plano, Ritmo and Noche at desktop,
      touch-tablet and 320px widths. Confirm the same data/actions remain
      accessible and that layout changes are structural, not only palette swaps.
- [ ] Run the existing physical Windows/Android and screen-reader protocols on
      the four themes, including 200% zoom, glare and touch use. Numeric palette
      checks and hosted Chromium/axe do not close these manual gates.
- Local implementation evidence and exact hosted/review status are tracked in
  `docs/10-spec-development/2026-10-14-structural-workshop-themes.md`.
- Shared organization/workshop branding is still pending; the current logo is an
  explicitly personal, device-local override. No operator should treat it as
  organization-wide branding or assume cross-device synchronization.

- Administrative rollout still needs offline-permission freshness and safe cache
  revocation/resnapshot with pending-mutation reconciliation. Presentation read
  gates preserve stored data and do not secure IndexedDB against a device owner.
- Legacy conflicts whose entity type was hardcoded remain stored with hidden details.
  Safe provenance reconciliation/recovery is pending; never infer their kind from
  the legacy customer label or discard the records as a shortcut.

## 2026-10-14 · Local account administration operator gates

Scope: server/API-only local users, role snapshots and locations. Design and
acceptance are recorded in the
[administration ADR](docs/02-technical-architecture/2026-10-14-access-administration.md)
and [increment specification](docs/10-spec-development/2026-10-14-access-administration.md).
These unchecked items are conditional installation/qualification work, not
evidence of a problem in a deployed database or authority to modify one.

### Integration and exact-head evidence

- [x] Verify the prerequisite PR #26 sync read-authorization fix is integrated:
      merged at `c1e2230` after all seven checks passed. The administration
      branch includes that main ancestry, merged runtime PR #25 (`0342799`)
      and migration target-isolation fixes; theme changes are independent.
- [x] Record the initial hosted PostgreSQL 18.4 proof at PR #27 head `0c37d46`:
      CI run `38550525461`, qualification artifact `11886836617`, 812 Python
      passed and three explained skips; all administration PostgreSQL cases ran.
      Runtime run `38550525483` and artifact `11885889541` passed all 11 checks,
      including PostgreSQL 18.4 backup/restore. See the increment specification
      for the exact merge-ref/tree match and browser/ARM64 evidence.
- [x] Repeat exact-head hosted PostgreSQL 18.x tests after the final main/evidence
      reconciliation: head `efe42eb7`, CI `38552076814`, artifact `11886948706`
      passed all 27 checks, 812 Python tests and 30 browser executions. Runtime
      `38552076701` / artifact `11886678534` passed 11 Docker checks and all three
      ARM64 image builds. Integrated at main `59ad7e9`. Coverage includes empty database → head and
      representative `0007` → `0008` preservation. Prove tenant FKs, audit
      UPDATE/DELETE/TRUNCATE rejection, mutation/audit rollback, first-owner and
      last-owner races, stale versions and actor revocation while waiting for
      the organization lock. Use only isolated `_test`/`_e2e` databases and
      record exact SHA, run/artifact link, versions, counts and failures/skips.
      Local SQLite evidence cannot close the PostgreSQL lock/migration gate;
      the current local execution environment has no server/Docker runtime.
- [x] Record local implementation static/full-test/OpenAPI/generated-client
      evidence and independent reconciliation review at `a077243`: 755 Python
      passed, 60 documented skips, 74 frontend core passed, 21 aggregate checks
      passed, zero failures and five environment blockers. The local branch
      was reconciled onto `833bf6e`; the final-head gate above records the later
      verified main/evidence reconciliation. See
      the increment specification for the historical checkpoint and review scope.

### Safe conditional upgrade to identity migration 0008

1. Confirm the selected installation, configured database and application image
   versions. Use the existing secret-injection mechanism; do not paste a
   credential-bearing database URL into commands, tickets or this checklist.
   Inspect current Alembic revision and verify a single chain:
   `0007 → 0008_identity_administration`. Future quote persistence is `0009`
   following `0008`; do not create an empty reservation or rewrite history.
2. Take a pre-upgrade backup with the supported tooling, verify it, and prove a
   restore into an isolated instance before relying on it. Record safe metadata
   and a recovery plan that accounts for changes after the backup.
3. Arrange a coordinated maintenance/read-only window for server writes and
   drain active writers before the migration. Preserve browser data and pending
   local mutations. This increment does not introduce a maintenance-mode switch
   or automate deployment; use the installation's supported operating process.
4. With the intended `OCWP_DATABASE_URL` already securely configured, run the
   migration from `services/platform`, using the pinned project environment:

   ```sh
   uv run alembic current
   uv run alembic upgrade head
   uv run alembic current
   ```

   Confirm the candidate's expected head and readiness before resuming writes.
   Do not accidentally use the example URL in `alembic.ini` or another project's
   database. Running with `--sql` is not proof of migration success.

5. If migration 0008 reports invalid legacy `session_version` values, keep
   server writes stopped, preserve the verified backup and investigate the
   affected identities. Review an explicit history-preserving reconciliation
   and session-revocation plan before retrying. Do not normalize versions
   blindly, delete users/audit/history, disable constraints/triggers or mark the
   revision applied without running it. Migration 0007's independent inventory
   guard remains in force.
6. Verify existing account IDs, organization/location, active state, grant
   snapshots, password hashes and session versions are unchanged by migration;
   new `is_owner` values are false and account `version` values are 1. Check the
   audit table/guards and owner-scope/positive-version constraints. Keep raw
   credentials and private account data out of evidence artifacts.

- [ ] Record backup/restore, maintenance window, migration and preservation
      evidence for the first actual supported installation upgrade.
- [ ] Record post-upgrade health, existing workshop-account login and API smoke
      results. No real-install migration is performed by this source increment.

Do not automatically downgrade schema 0008: removing the audit table/owner
metadata discards security history. Prefer a schema-compatible application
rollback or a separately reviewed forward fix/restore. Preserve audit and
post-backup work; do not bypass immutability guards to make rollback easier.

### Explicit first-owner setup, only when an operator elects to enable it

The migration does not promote the bootstrap user. The existing
`ocwpctl bootstrap admin` workflow remains unchanged and location-bound. After
the upgrade is qualified, an authorized local operator can create a separate
organization-wide owner using the existing installation configuration:

```text
ocwpctl access create-first-owner --organization-id ORGANIZATION_ID --username OWNER_USERNAME --display-name OWNER_DISPLAY_NAME --password-file PASSWORD_FILE
```

- Replace placeholders with the verified organization and a new unique account.
  Prepare the password file using an approved protected local mechanism; limit
  file access to the operator/runtime. Never place the password in shell
  arguments/history, command output, logs, tickets or repository files.
- The command creates a distinct account with `is_owner = true`, null location
  and all implemented concrete capabilities. It does not promote, rename,
  widen or reset the existing bootstrap account.
- It refuses if **any** owner record already exists in that organization, even
  inactive. A refusal is not permission to delete owner records, clear owner
  flags or rerun bootstrap. Existing owner credential loss requires a separately
  reviewed recovery path; this command is not recovery/rebootstrap.
- Verify one success audit and a new-owner API login without exposing secrets.
  Confirm an accidental repeat refuses and the original workshop account
  retains its scope. Handle the password file with the installation's approved
  secret-retention/disposal procedure after successful setup.
- [ ] Record explicit setup and API smoke evidence only if a real operator
      chooses to run this command. It has not been invoked against an actual
      installation by this source increment.

### End-user rollout gate: browser isolation and permission changes

- [ ] Isolate cached data by authenticated user, capability snapshot and scope;
      prove user switching and grant/scope contraction cannot expose another
      user's previously downloaded data. Server revocation alone is insufficient.
- [ ] Define and prove authorization-epoch cursor reset/resnapshot/backfill for
      grant/scope expansion so older newly permitted records are not skipped.
      Preserve and explicitly reconcile pending mutations across account,
      permission and location changes, offline/reload and reconnect. Never
      clear IndexedDB or discard pending writes as the normal recovery path.
- [ ] Implement and qualify the organization-wide workshop selector before
      offering owner navigation in the PWA. Until then, organization-wide
      owners are API-only. This increment changes no App/Dexie/Compose/theme
      behavior and is not a complete administration UI or full MVP.

Physical Windows/Android, accessibility, broader security/session and all other
unproven release gates above remain open on their own evidence.

### Authenticated context prerequisite qualification

- [x] First PR32 head passed all 16 PostgreSQL context lock-wait cases in CI
      `38562738320`, covering both organization/user barriers, persisted authority
      freshness and signed expiry. Exact tree and artifacts are in the context
      increment record; local SQLite tests did not establish this proof.
- [ ] Requalify the combined context/kernel/ordered-feed candidate after merging
      actual main31 `6ad6acc146ec47b7b6bd7bf82b6c850898fb5c0e`. First-head evidence
      is historical and does not substitute for exact integrated-tree checks.
- [ ] Before any production context adapter/activation, qualify authoritative
      baselines, verified endpoint realm binding, old-client/service-worker fencing,
      restore/session invalidation and user-switch isolation. Keep every original
      realm journal and pending mutation; never automatically retarget old work.
      This server-only increment advertises `snapshot_protocol: null` and does not
      close existing browser/device/accessibility/administration rollout gates.

## Ordered feed prerequisite · rollout and acceptance boundary

- [ ] Qualify the organization writer barrier against real PostgreSQL on the
      exact integrated candidate, including commit/rollback ordering, independent
      organizations, concurrent duplicate replay and authorization changes while
      writers wait. First published PR31 head passed all ten real-PostgreSQL
      cases in CI run 38561799721; final main30 combined-tree proof remains pending.
      SQLite functional tests are not concurrency evidence.
- [ ] Before relying on ordered continuity, drain/replace all old server writers;
      the existing numeric feed does not fence older binaries. Historical REST-only
      rows require the separately designed authoritative baseline.
- [ ] Keep multi-user cache activation gated on baseline and a real mixed-client
      writer fence. Old browser bundles can reopen newer IndexedDB and write legacy
      stores; schema version increments alone do not establish safe rollout.
- See `docs/02-technical-architecture/2026-10-14-ordered-change-feed.md`.

## 2026-10-14 · Isolated offline identity kernel and future rollout

Scope: additive isolated Dexie v5 factory/kernel only. Production `App`, the
default singleton and Golden Slice remain on v4. New isolated contexts stop at
`BASELINE_REQUIRED`; authentication-context and authoritative complete-baseline
integration are not implemented. The live UI remains unqualified for shared
browser multi-user isolation. See the
[ADR](docs/02-technical-architecture/2026-10-14-isolated-offline-identity-kernel.md)
and [evidence record](docs/10-spec-development/2026-10-14-isolated-offline-identity-kernel.md).
These open items do not authorize deployment or imply an actual installation has
been migrated. Existing checked evidence remains historical.

- [x] Record the first reviewed tree `22ef13dd` / published head `668a18f5`:
      independent 60/60 focused tests; hosted CI `38559830979` passed 27 checks,
      eight isolated native cases, 23 production PWA cases twice and ten sync
      repetitions. Artifact links/digests and all explicit skips are in the
      evidence record; fake IndexedDB coverage remains identified separately.
- [ ] Requalify the exact combined source after true-merging actual main #29
      `f8720515`. First-head evidence above is not proof of the later server
      prerequisite integration. Preserve the existing Golden Slice.
- [ ] Before production activation, integrate effective authenticated context,
      bounded offline eligibility, reconnect revalidation and a complete
      authorized baseline with ordered handoff. Include historical direct-REST
      data, grant expansion/backfill and contraction. Prove writer commit-order
      and revocation races on real PostgreSQL; a zero-cursor replay is not a
      complete baseline.
- [ ] Qualify production PWA migration, old-bundle/service-worker and versionchange
      behavior, same-workshop A/B switching, two-tab stale commits/ACKs,
      offline/reload/reconnect, quota pressure and accessible held/recovery UX.
      Replace production auth/repositories/sync and the singleton together only
      after that evidence exists; retain compatible rollback/forward repair.
- [ ] Explicitly review the remaining server receipt actor/payload-binding risk
      and any required migration/legacy policy. Browser ownership metadata is
      not proof of historical authorship. Keep the administration UI and
      organization-wide owner navigation gated on integration and a qualified
      concrete-workshop selector.
- [ ] For a future installation with legacy pending work, use a reviewed,
      authorized preservation/reconciliation procedure. Keep all original rows
      and unknown fields. Do not infer an author from a login, actor field,
      matching workshop or conflict-type marker. No automatic claim/replay or
      bulk relabelling is provided. Separate possibly-applied work from
      never-sent work; a new actor's deliberate resubmission is a new audited
      action linked to the preserved original.
- [ ] Before any actual upgrade/recovery/origin change, account for browser
      queues separately from the verified server backup. A server dump does not
      contain local journal/IndexedDB data. Never clear IndexedDB, uninstall the
      PWA, force a schema downgrade or delete ambiguous history as a shortcut.
      Stop affected dispatch on uncertainty; preserve originals for compatible
      forward repair. Any private recovery export requires its own access and
      recipient/security design.

- [ ] Resolve the demonstrated old-bundle compatibility blocker before activation:
      Dexie 4.4.4 with both emulated and native Chromium IndexedDB lets a v4-only
      constructor open native50 and write the legacy queue. Hosted run
      `38559830979` confirmed this blocker. Qualify explicit old-bundle/client-protocol fencing
      and a no-mixed-writers procedure. A lower schema declaration is not a fence.
      A separate database name is a design option awaiting reviewed integration,
      not protection implemented here.

All eight existing stores, personal appearance and device-local logos pass the
exact-value emulator migrations; the first-head native cases additionally prove
queue/preferences preservation. Actual installation and broader native failure/
device qualification remain pending. Future quote
stores reserve v6 after the isolated v5 kernel; no v6 migration is implemented.
PostgreSQL administration `0008` and quote reservation `0009` remain unchanged.
No credentials, new server/wire contracts, physical-device evidence or actual
installation activation are supplied by this increment. Physical Windows,
Android, screen-reader, broader security and existing release gates stay open.

## 2026-10-14 · Bounded authoritative server baseline gates

- [ ] Obtain exact-head PostgreSQL 18.4 evidence for migration 0008→0009 and
      empty→head, ordered lock/revocation/expiry races, cross-worker replay and
      capacity, and EXPLAIN ANALYZE/BUFFERS of large hidden-only feeds. SQLite
      passes and locally skipped PostgreSQL cases do not close this gate.
- [ ] Before advertising baseline-v1, qualify every server path and reconcile
      independent review; context currently remains snapshot_protocol=null.
- [ ] Before any installation upgrade, preserve/verify backup and restore in an
      isolated target, establish no mixed old server writers, and review the
      schema-compatible rollback. Migration 0009 has not run on an installation.
- [ ] Before production client activation, separately qualify durable pre-start
      identity/resume, staged page transactions, full post-commit partition
      fencing, old-client/server write floor and restore/session invalidation.
      Preserve all original local journals/legacy work. Server validation does
      not prove durable browser receipt or authorize replay of unknown work.

Current SQL reservation: bounded baselines implement 0009 after 0008; unimplemented
quote persistence moves to 0010 after 0009. Earlier reservation notes remain
historical. Existing physical Windows/Android, accessibility and recovery gates
remain open. No source increment is installation or rollout evidence.

## 2026-10-14 · Isolated bounded baseline consumer gates

- [ ] Record independent review and exact-final-head hosted Chromium qualification
      for the new actual-FastAPI isolated journey. Local fake IndexedDB and
      type/build results do not establish native browser behavior; local
      Chromium launch is blocked by the execution sandbox.
- [ ] Before ordinary supported-protocol activation, separately qualify genuine
      server advertisement, generated contracts and epoch-consistent context,
      start and activation responses. The server still advertises null; ordinary
      clients remain BASELINE_REQUIRED with zero baseline requests.
- [ ] Before production integration, combine initial baseline, ongoing deltas and
      offline-reload admission with production auth/repositories and existing
      Golden Slice preservation. Keep old-writer/service-worker cutover,
      restore/session invalidation, history-preserving recovery, accessibility
      and physical-device gates open on their own evidence.

No database migration, oldDB deletion, legacy author inference, installation or
production activation is authorized or performed by this source increment. See
[the increment record](docs/10-spec-development/2026-10-14-isolated-baseline-client.md).

## 2026-10-14 · Inventory authority correction qualification

- [ ] Obtain exact-candidate PostgreSQL evidence for inventory product and
      movement authority changes while waiting, rollback, reverse write/revoke
      ordering, independent organizations and the updated two-edge stock/replay
      contention tests. Local functional RED/GREEN is not PostgreSQL proof.
- [ ] Before an actual authorized server update, use the reviewed backup/restore
      and drained-writer upgrade process. No installation was changed; this fix
      has no schema migration and does not fence old server binaries.
- Existing client activation, physical-device and accessibility gates remain
  unchanged. The narrow no-store correction does not qualify an administration
  UI or erase any stored client data. See the
  [scope and evidence](docs/10-spec-development/2026-10-14-inventory-authority-barrier.md).

## 2026-10-14 · Server cutover B qualification

- [ ] Obtain exact integrated-head PostgreSQL artifacts for forward migration and
      unconditional downgrade refusal, two-process organization-barrier ordering,
      cross-org receipt collision/savepoint preservation, operator CAS/rollback
      and restored-counter collision. Local skips and SQLite are not PG evidence.
- [ ] Obtain native Chromium evidence for the separate genuinely enabled floor1
      ordinary adapter/coordinator case, retaining the real floor0/null refusal.
- [ ] Complete C production integration and exact old-bundle/service-worker
      queue preservation before claiming the authenticated production workflow.
      Production App remains v4; no real activation has occurred.
- [ ] For any separately authorized installation: preserve pending journals and
      verified backup, drain/replace every pre-B writer, migrate forward, opt in
      explicitly, and rotate incarnation on isolated restored targets before
      reopening API/edge. Never lower the floor or increment restored counters
      as a substitute for incarnation invalidation.

See [server scope/evidence](docs/10-spec-development/2026-10-14-server-cutover-contract.md)
and [operator procedure](docs/07-operations/2026-10-14-server-cutover.md). Physical
device, screen-reader, real restore and broader product-scope gates are unchanged.

## 2026-10-14 · Authenticated workshop client C gates

- [ ] Qualify the exact integrated tree with genuine PostgreSQL/browser login,
      complete baseline, ongoing checkpoint chain, offline reload, captured
      push/ACK races, account/workshop switching and all four themes/accessibility.
- [ ] Run the pinned real old App/SW journey: legacy-session 401, fresh-login old
      transport 409, offline reload, actual SW update, preserved raw old data and
      late old-tab edits. Reproducible built assets alone do not close this gate.
- [ ] Inspect actual hosted selector/session-held and recovery UI captures at
      desktop and 320px across all four existing themes. Passing test badges or
      collected screenshot assertions alone do not establish visual readiness.
- [ ] Run all eleven disposable runtime checks with floor1 backup/restore,
      stopped writers, expected-incarnation rotation before restored API reopen,
      stale session/checkpoint refusal and preserved pending recovery holds.
- [ ] Before a separately authorized installation change, preserve local work
      from every browser profile and verify backup/isolated restore; replace all
      old server writers, opt in explicitly, and use forward-compatible recovery.
      Never clear IndexedDB, infer authors, replay unknown legacy data or lower
      compatibility floors. Normal Compose still defaults to disabled cutover.

C uses the distinct `ocwp-authenticated-v1` database with additive schema6
lookup indices. Future unimplemented quote-local stores reserve **v7**; prior
v6 notes remain historical. Local emulator/unit/build evidence is not hosted
SW/PG/restore or physical-device evidence. User/role CRUD administration UI and
new domain breadth remain later increments. See the
[C scope and evidence](docs/10-spec-development/2026-10-14-authenticated-workshop-client.md).

## 2026-10-14 · Audited Python dependency remediation

- [ ] Complete independent review and exact integrated-head hosted Security/CI
      with both the project-graph scanner correction and the dependency patch.
      Local pip-audit is clean for all 40 active Linux/Python 3.13 packages;
      all 42 registry packages are represented in the hashed export. This is
      not full-history/image, Windows or deployment qualification.
- [ ] Retain the existing PostgreSQL, native browser/service-worker, restore,
      physical-device and accessibility gates until their own evidence passes.
      The dependency patch changes no production installation or credentials.

The [applicability and evidence record](docs/03-security-privacy/2026-10-14-python-dependency-remediation.md)
accounts for all original 19 advisories, the bounded compatible upgrade and
the advisory with an unset patched-version field. No finding was suppressed.

## 2026-10-14 · Connected administration UI qualification

- [ ] Obtain exact integrated-head CI for the connected account/runtime facade,
      users/permissions/locations/self-session UI and all existing offline/probe
      regressions. Unit/emulator checks do not qualify native storage or sessions.
- [ ] Execute the actual-production administration browser journeys against
      disposable floor1 PostgreSQL; keep direct, repeat and aggregate artifacts
      separate. Verify zero-location/no-sync accounts and unconfirmed commands.
- [ ] Inspect actual four-theme administration screenshots and prove mounted
      drafts/focus, synchronous credential cleanup, keyboard/reflow/zoom/forced
      colors. Source regex checks and axe are partial accessibility evidence.
- [ ] Keep the pinned old-client/service-worker preservation and eleven-check
      runtime/restore gates on their own exact-tree evidence. Never clear local
      work, infer authors or replay ambiguous commands as a qualification shortcut.

No real accounts, passwords, first-owner command, installation update or deployment
was performed. Existing physical-device, screen-reader and operator recovery gates
remain open. See the [evidence record](docs/10-spec-development/2026-10-14-connected-administration-ui.md).

## 2026-10-15 · Administration probe-clock qualification

- [ ] Obtain exact-candidate direct/aggregate browser results and the separate
      five-run administration-clock repetition with zero retries. The main40
      direct artifact records 62 first-pass cases and one retry pass; its
      pre-secret clock exception is retained as evidence, not a clean first pass.
- Installed-Playwright VM RED/GREEN proves the bounded fixture correction, not
  real browser/API/lease-expiry behavior. See the
  [clock evidence record](docs/10-spec-development/2026-10-15-administration-probe-clock.md).
  Existing physical-device, screen-reader and installation gates remain open;
  no new operator action is required to change the test fixture.
- PR41's first hosted run passed all four clock regressions but failed the
  existing branding cache rollback assertion before browser setup. The later
  aggregate core pass does not supersede that failure; direct/repetition browser
  phases were skipped, and aggregate browser launch lacked the skipped Chromium
  installation. See the [bounded production cache correction](docs/10-spec-development/2026-10-15-branding-cache-clock-rollback.md).
- [ ] Obtain fresh exact-head hosted core, native cache/offline/takeover journeys,
      direct/aggregate browser and retry-free clock repetition after the cache
      correction. Local Node 22.16 deterministic/fake-IDB evidence is not native
      browser storage or real installation qualification.
- The next published tree `a57c700a` passed 741 core cases but failed the offline
  branding journey in direct and aggregate browser execution (62/63 each). Both
  direct attempts failed; no flaky pass occurred and repetition phases were
  skipped. These failures remain retained. The [offline refresh correction](docs/10-spec-development/2026-10-15-offline-branding-refresh.md)
  adds finite coalescing of the existing forced request without relaxing cache
  rollback checks. The exact changed-head gates above remain open.

- The next PR41 candidate `93b9b30e09fa90c9dffc78105b8ef5fbc172852d`
  also has a retained 62/63 direct-browser failure in CI38678325955. Both attempts
  now pass the before-reload verified-copy assertion, then fail the saved-brand
  identity after reload at branding.spec.ts494. The [startup completion correction](docs/10-spec-development/2026-10-15-offline-branding-refresh.md#offline-reload-startup-completion-follow-up)
  adds a current-source request after initial operational reads; it does not
  change cache admission or retry budgets. This new local composition evidence
  does not qualify the browser journey. Exact changed-head direct/aggregate and
  retry-free repetition gates remain open.

- CI38678325955's aggregate subsequently finished: 26/27 controls, 2375 Python
  passes / 14 skips and 752 frontend passes. Browser: **60 first-pass, two flaky
  retry passes, one final failure**. Besides the retained offline reload failure,
  connected relogin and connected v1-preference reload first rendered OCWP instead
  of the current saved brand. Their retries passed; this does not erase either
  first failure. The [connected startup correction](docs/10-spec-development/2026-10-15-connected-branding-refresh.md)
  adds one current-admission completion request after the first settled sync.
  New exact-head direct/aggregate and retry-free gates remain required before
  integration; earlier local or hosted results do not qualify this combined tree.

## 2026-10-15 · Pure quote decision-domain boundary

- [ ] Obtain exact integrated-head hosted CI/Security/DCO for this bounded
      domain increment. Local arithmetic/evidence tests do not qualify durable
      timelines, PostgreSQL concurrency, native offline drafts or a live approval.
- [ ] Review persistence/API authority, atomic quote/order association and stock
      command preconditions separately before exposing customer decisions.
      Existing order transitions are not newly quote-gated by this increment.
- No new operator action is required for the pure in-memory module. No migration,
  grants, sync entity or UI is added. Superseded-revision evidence edits remain
  unsupported; immutable historical receipts and exact replay are retained.
  Physical-device, recovery and accessibility gates remain open. See the
  [scope and evidence](docs/10-spec-development/2026-10-15-quote-decision-domain.md).

## 2026-10-15 · Inactive quote request input contracts

- No new operator action is needed for the pure decoders. Before activation,
  separately prove the actual HTTP streaming/encoding/no-store/correlation
  boundary, locked scoped admission and every legacy-write fence. Do not treat
  decoded input as authorized or financially admitted.
- Existing maximum-history capacity, hosted, recovery and physical-device gates
  remain open. No capacity trial, limit change or deployment was performed. See
  the [scope and evidence](docs/10-spec-development/2026-10-15-quote-request-contracts.md).

## 2026-10-15 · Request/read/catalog normal integration

- PR46 and PR47 are merged. Preserve their source-bound evidence and require
  PR47 postmerge acceptance plus fresh combined PR48 hosted acceptance before
  the separately authorized PR48 merge. Earlier checkpoint statements remain
  historical and do not qualify this new tree.
- Capacity review remains held; no maximum-history specimen or harness change
  was run. HTTP streaming, scoped authority, all mutation-ingress fences and
  physical/operator activation gates remain separate and open. See the
  [reconciliation record](docs/10-spec-development/2026-10-15-quote-request-contracts.md#reconciliation-with-merged-read-and-catalog-prerequisites).

## 2026-10-16 · Bounded API restart diagnostics

- [ ] Preserve main48 Runtime 38827236201's failed third restart and unknown
      cause. Earlier successful runs and new local capturer tests do not erase
      that failure or qualify downstream restore/persistence checks.
- [ ] Obtain separately authorized exact-candidate hosted evidence for the new
      bounded inspect/event observations before claiming runtime qualification.
      No workflow rerun or speculative startup correction is included.
- No new operator action is needed for this test-only instrumentation. Existing
  maximum quote capacity, recovery, physical-device and activation gates remain
  open. See the [diagnostic scope and evidence](docs/10-spec-development/2026-10-16-bounded-restart-diagnostics.md).

## Contained service preparation (2026-10-17)

Unexecuted local preparation. Do not publish the fixed service-trigger branch until its independent guard prerequisite and exact service tree are accepted: a push launches the workload immediately. Do not open a PR merely to store the package, because ordinary CI also runs. A consumed/skipped first run stops without renaming or counter changes.

Do not combine frozen service writes with schema 0013 unchanged: explicit effect-version write/replay handling is required. Real PostgreSQL migration, restore and resource evidence remain pending. SQLite service passes would establish only the named functional cases, not capacity, safe activation or physical readiness.

## 2026-10-27 · Public documentation publication gate

- [ ] Before enabling GitHub Pages or adding `pages: write` / `id-token: write`,
      obtain specific authorization for the protected documentation-only
      deployment. Build/test/artifact preparation may proceed with read-only
      permissions. Never deploy the operational PWA, API, credentials or workshop
      data as the public presentation. Verify the actual returned URL and source
      SHA before calling the presentation live. See the
      [plan](docs/superpowers/plans/2026-10-27-public-project-presentation.md).
- Physical/device, real installation, quote activation and capacity gates remain
  unchanged; publishing documentation does not close them.

## 2026-10-28 · Authorized manual static Pages publication

- [x] Specific authority received for the static-only manual workflow, Pages
      Actions source, main-only github-pages environment and one first publication.
- [ ] Existing maintainer login must configure Pages Source GitHub Actions and
      github-pages environment with selected Branch main only, no tags. Available
      connector lacks administration operations and cloud browser is logged out;
      no setting was changed and no new credential is needed.
- [ ] Qualify the exact workflow source and fresh merged main before dispatch;
      verify artifact identity, returned URL, deployed bytes and actual browser
      proof before calling the presentation live. See the
      [bounded record](docs/10-spec-development/2026-10-28-manual-public-pages.md).
- Earlier permission checkbox is historical; this authorization does not permit
  application deployment, customer data, module execution, grants or new secrets.

## Inert capture custody prototype · 2026-11-17

- [ ] Accept a production transition ADR before real export/import or promotion.
      The test-only [custody prototype](docs/10-spec-development/2026-11-17-capture-custody-prototype.md)
      retains a complete v1 draft but cannot grant exclusive ownership, restore or submit.
- [ ] Define authenticated identity/scope/dataset admission and retention/logout of
      temporary copies. Synthetic owner checks are not authentication.
- [ ] Define newer-source-edit reconciliation and pending/PROTECTED/unknown history
      handling. This prototype refuses all history, including applied records.
- [ ] Qualify real browser cross-origin transfer, interruption and durable recovery;
      process-local witnesses and fake IndexedDB reopen do not prove those properties.
      Preserve original TTL and source bytes. G1–G6 remain open; selector remains off.

## Native inert custody qualification · 2026-11-17

- [ ] Inspect source-bound hosted native custody results for the two loopback origins:
      exact package/TTL, reload without reseed, source second-tab edit, native transaction
      abort and identity/corruption/collision refusals. Local collection is not execution.
- [ ] Preserve separate limits: test-driver transfer is not authenticated handover;
      browser page reload is not process restart or physical durability.
      See [native custody scope](docs/10-spec-development/2026-11-17-capture-custody-native.md).
- [ ] Retain G1–G6 and proposed-ADR gates before operational restore, real-data transfer
      or selector activation. No production admission/retention policy is implemented here.

## 2026-11-18 · Source-work observation before transition

- [ ] Decide protected entry point/coexistence/authentication/privacy in the proposed
      transition ADR; the test-only bounded diagnostic does not grant readiness.
- [ ] Rehearse resolving prior work at source and beginning genuinely new work at
      destination without promoting custody or duplicating unknown commands.
- [ ] Complete physical platform/backup/restore and pilot acceptance. Empty local
      action lists never close these gates or exclude returning offline clients.

## 2026-11-18 · Native source diagnostic rehearsal

- [ ] Qualify the one additional native case in the existing custody harness on the
      exact candidate: readonly pending/inflight/applied observations, original TTL
      under an explicit injected clock, and second-tab ticket fencing.
- [ ] Keep synthetic results distinct from authentication, real sync, physical
      LIBERTAD acceptance and migration readiness. No selector or deployment here.
