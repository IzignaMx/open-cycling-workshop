# Dependency advisory exceptions · 2026-12-24

## Status and scope

Partial development evidence from a Windows 11 development host, natively and in its Linux worker image, plus a read-only lookup of public sources on 2026-12-24. The hosted checks and the independent reviews of the merged head are recorded in the last section; nothing that happened after 2026-12-24 changes the rest of this document. It is not a security audit, a release or a pilot acceptance. Base: `main` at `b4f3255`.

## Why this exists

The required check `security` failed on every pull request from 2026-12-22 at the step `Dependency audit with pip-audit`. pip-audit 2.9.0 reported exactly one finding: Pillow 13.0.0, [`GHSA-rr9w-vmjp-9cg9`](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) (alias `CVE-2026-137940`, severity medium, published 2026-12-22). The advisory lists every release up to and including 13.0.0 and names no patched version, and pip-audit reports no fixed version for it. Pillow 13.0.0 (2026-10-16) is the newest release on PyPI and on GitHub as of 2026-12-24. The upstream fix, [Pillow pull request 10641](https://github.com/python-pillow/Pillow/pull/10641) (merge commit `f1d7ae17507a9131ee5f7599dd045a6ef4d40e08`, merged 2026-11-27), is not in any release.

The advisory concerns ImageMath's integer divide and modulo on a mode-`I` image: `INT32_MIN` divided by `-1` raises a hardware exception. The advisory's impact text names applications that perform an ImageMath divide or modulo on such pixels. The gate had no way to record a reasoned, temporary deferral. On 2026-12-24 the repository owner (Edgar Zorrilla) approved, in chat, a narrowly scoped and expiring exception for this one advisory instead of waiting for the release. This document records the mechanism and that single entry.

## When an exception may exist

All of these must hold. The gate enforces the mechanical ones; the maintainers answer for the others.

1. The advisory has **no fixed release**: pip-audit reports an empty `fix_versions`. When a fixed release exists the dependency is upgraded, never excepted.
2. A reachability argument over this repository's code explains why the vulnerable path is not used. It is written in `reason`, and it says that it is an argument over the code and not a proof about the interpreter or the library.
3. The repository owner approved it and `approved_by` says so. A renewal needs a new approval.
4. It names the exact package versions that `uv.lock` pins. No ranges and no wildcards.
5. It expires at most 45 days after it was added.
6. `removal` says what removes it.

An entry never applies to another advisory, another package, another version, a day before `added` or a day after `expires`. It also stops applying by itself on the first run in which pip-audit reports a fixed version, which forces the upgrade.

## File format

`scripts/ci/dependency-advisory-exceptions.toml` holds `schema = 1` and zero or more `[[exception]]` tables with exactly these keys. A missing file means no exceptions.

| Key           | Type             | Rule                                                                                  |
| ------------- | ---------------- | ------------------------------------------------------------------------------------- |
| `advisory`    | string           | A GitHub advisory id, `GHSA-xxxx-xxxx-xxxx` in lowercase. Unique across the file.     |
| `aliases`     | list of strings  | Other ids of the same advisory, distinct. Informational: they are never matched.      |
| `package`     | string           | The canonical package name (lowercase, hyphens).                                      |
| `versions`    | list of strings  | Non-empty, distinct, exact versions such as `13.0.0`. A range, operator or `*` fails. |
| `added`       | quoted string    | `YYYY-MM-DD`, UTC. A TOML date literal is rejected.                                   |
| `expires`     | quoted string    | `YYYY-MM-DD`, after `added` and at most 45 days after it.                             |
| `approved_by` | non-empty string | Who approved it and when.                                                             |
| `reason`      | non-empty string | The reachability argument.                                                            |
| `removal`     | non-empty string | What removes the entry.                                                               |

Any unknown or missing key, wrong type, malformed id or date, duplicate advisory id, unreadable file or invalid TOML fails the gate with a `CoverageError` that names the entry and the key.

## What the gate does

`python scripts/ci/security_scan.py dependencies` keeps its export, lock and coverage checks. The exception is evaluated by this script. It is not passed to pip-audit, which still runs with `--strict` and without any ignore option.

1. After the lock export it loads the policy and fails when an entry is **expired**, **not yet effective** or names a package and version that the exported lock does not contain (**stale**, for example after a bump). The message tells the maintainer to delete the entry or to renew it with the owner's approval. This runs on every run, also when the audit finds nothing.
2. pip-audit exits 1 when it finds vulnerabilities. Exit 0 is accepted only with a report that lists none, and exit 1 only with a report that lists at least one finding. Exit 1 with no finding, exit 0 with a finding, any other exit status, a missing or unreadable report and a skipped dependency fail the gate as tool failures. The report must also be the one this run wrote: pip-audit 2.9.0 exits 1 as well in its fatal-error paths (a dependency source error, a failed connection to the vulnerability service, a skipped dependency under `--strict`), and it does so before it writes any report. The gate therefore deletes a report that an earlier run left at the output path before it starts pip-audit.
3. A finding is excepted only when the canonical package name equals the entry's, the exact locked version is listed, the finding's `id` equals `advisory`, today (UTC) is on or between `added` and `expires`, and the finding reports an empty list of fixed versions. Aliases are not consulted.
4. Any other finding fails the gate with `package==version advisory-id` (and the fixed versions, when pip-audit lists them) and the way forward. The advisory text is never printed. An advisory id that is not a plain token fails as malformed instead of being echoed, and a fixed version that is not a plain token is left out of the message and keeps the finding unexcepted.
5. The evidence file `artifacts/security/dependencies-coverage.json` gains `applied_advisory_exceptions`: one object per applied exception with `package`, `version`, `advisory`, `aliases` and `expires`, or an empty list. The log prints one line per applied exception:

```text
Advisory exception applied: pillow==13.0.0 GHSA-rr9w-vmjp-9cg9 (aliases: CVE-2026-137940); no fixed release reported; expires 2027-01-31
```

`uv.lock`, the dependency pins, the workflows and the secrets scan are unchanged. The path `scripts/ci/` is owned by `@CripterHack` in `CODEOWNERS`, so a change to the policy file is a change to an owned path.

## The Pillow entry

| Field       | Value                                                                    |
| ----------- | ------------------------------------------------------------------------ |
| Advisory    | `GHSA-rr9w-vmjp-9cg9` (`CVE-2026-137940`), medium, ImageMath             |
| Package     | `pillow`, exactly `13.0.0`, pinned in `services/platform/pyproject.toml` |
| Added       | 2026-12-24                                                               |
| Expires     | 2027-01-31 (38 days)                                                     |
| Approved by | Edgar Zorrilla, repository owner, in chat on 2026-12-24                  |

Evidence for the reachability argument, from the source at `b4f3255`:

- The only runtime use of Pillow is `_worker_main` in `services/platform/src/cycling_workshop/branding/images.py`. It opens the bytes with `Image.open(io.BytesIO(data), formats=("PNG",))` and then only calls `load`, `convert`, `Image.frombytes` and `save(format="PNG")`.
- In the Pillow 13.0.0 wheel inspected (Windows, CPython 3.13, installed in the worktree environment), `PIL/ImageMath.py` is the only Python module that imports the native `_imagingmath` module (a text search). The independent review repeated the search on the Linux wheel of the same version and found the same single import.
- No tracked Python file uses `ImageMath`. The other Pillow users are the development tool `apps/web/tools/generate-pwa-icons.py` and tests. The branding document already says that ImageMath is not an input path (see [branding image storage](2026-10-14-branding-image-storage.md)); that sentence still holds, because this exception does not waive an update that exists.
- `tests/ci/test_advisory_exceptions.py` pins this premise: `images.py` keeps `formats=("PNG",)`, no other `.py` file in the checkout mentions `ImageMath` (the test names it in strings and leaves itself out of the scan), and the checked-in policy is exactly the entry above.
- As of 2026-12-24 PyPI and the upstream tags list no release after 13.0.0. The recent releases are 12.1.0 (2026-01-02), 12.1.1 (2026-02-11), 12.2.0 (2026-04-01), 12.3.0 (2026-07-01) and 13.0.0 (2026-10-16); the quarterly feature releases suggest, but do not prove, a release around the start of January 2027.

This is an argument over this repository's code. It does not prove that a crafted file cannot reach the interpreter's ImageMath through another route, and it says nothing about other Pillow advisories: a different advisory on Pillow fails the gate like any other.

## At expiry, or when a fix appears

1. Replace the Pillow pin in `services/platform/pyproject.toml` with a release that contains the upstream fix, refresh `uv.lock`, and read the new pip-audit result.
2. Delete the entry from the policy file and delete the four tests that pin it: `test_checked_in_policy_is_exactly_the_owner_approved_pillow_exception`, `test_pillow_exception_premise_holds_in_this_checkout`, `test_the_captured_report_is_excepted_by_the_checked_in_policy` and `test_checked_in_policy_is_not_valid_after_its_expiry_or_for_another_pin`. Three of them read the checked-in policy and fail once the entry is gone; the fourth, the premise test, never reads the policy and keeps passing, so delete it in the same change.
3. If no fixed release exists by 2027-01-31, the gate fails on the expired entry. Either keep waiting for a release and renew the entry with the owner's new approval (a new `added` and `expires`, again at most 45 days apart, a reason that still holds), or find another remedy. Do not edit the dates without the approval.
4. A bump of Pillow without deleting the entry fails the gate as stale, and a release with a fix fails it as an advisory that now has a fixed version.

## Local evidence

Windows 11, Python 3.13.11, `uv run` and pip-audit 2.9.0 through `uvx`, on a worktree of `b4f3255` plus this change. None of it is a hosted result.

- **RED.** The new test file `tests/ci/test_advisory_exceptions.py` was written first. Against the unchanged `security_scan.py` it gave 209 failed and 2 passed (211 collected). Every failure was a missing function or attribute, an unexpected `today` argument, or the old message that names no advisory id. The two that passed pin facts that already held: the fixture shape and the Pillow premise above. After the implementation 211 passed. Tests added while reviewing which mutants survived brought the file to 213, and two cases added after the last run before this one (see Mutations) bring it to 215. The two cases of the next bullet bring it to 217. The independent review ran that final file against a clean export of the base and counted 215 failed and 2 passed; the first figure above belongs to the earlier, shorter file.
- **A report left behind by an earlier run.** A review of the fail-closed paths found that, when pip-audit wrote no report, the gate read whatever `pip-audit.json` an earlier run had left in the evidence directory. The base was not exposed, because it accepted only exit 0; accepting exit 1 for excepted findings opened the path, since pip-audit 2.9.0 also exits 1 in its fatal-error paths (`pip_audit/_cli.py`: `_fatal` ends in `sys.exit(1)`, and the report is written only after the audit). A fresh checkout, as in a hosted job, has no earlier report; a local run, or a runner that keeps its workspace, can. Two cases, exit 1 with a left-behind report that holds the excepted finding and exit 0 with a left-behind clean report, were written first and failed with `DID NOT RAISE CoverageError`; deleting the report before the audit made them pass. On the real tool, on scratch exports of this tree: the real gate passed and left its report, a marker key was added to that report, and the gate was run again with one fault injected, the pip-audit command pointed at a requirements file without hashes. Real pip-audit 2.9.0 printed `requirement pillow==13.0.0 does not contain a hash` and exited 1 without writing a report (run directly, it also left an existing output file byte-identical). With the deletion the gate failed with `pip-audit did not produce a readable JSON report`. With that one line removed it passed, on the marked report from the earlier run, and recorded the Pillow exception from it. An earlier attempt to reach the fatal path by blocking pip-audit's network was not usable evidence: pip-audit answered from its own HTTP cache.
- **The real gate, base.** The real command on a clean export of `b4f3255` failed with `Project dependency audit failed with exit code 1`. Its saved report held exactly one finding: pillow 13.0.0, `GHSA-rr9w-vmjp-9cg9`, empty `fix_versions`, alias `CVE-2026-137940`.
- **The real gate, candidate.** The same command on an export of the candidate files exited 0, printed the exception line shown above and recorded one object in `applied_advisory_exceptions`. The gate files of that export (`security_scan.py`, the policy file, `uv.lock`, the Pillow pin and the workflow) are byte-identical to the final tree.
- **Negative controls on scratch copies of that export**, each of which made the real gate exit 1 with a message that names the cause:
  - `expires` set to 2026-12-23 with `added` unchanged: `expires must be after added`.
  - `added` 2026-12-01 and `expires` 2026-12-23, an entry that is expired today: `GHSA-rr9w-vmjp-9cg9 (pillow) expired on 2026-12-23` followed by the delete or renew advice.
  - `versions` set to `["13.0.1"]`: `names pillow==13.0.1, which is not in uv.lock`.
  - `package` set to `pillow-heif`: `names pillow-heif==13.0.0, which is not in uv.lock`.
  - `advisory` set to another id: `pip-audit found vulnerabilities that no advisory exception covers: pillow==13.0.0 GHSA-rr9w-vmjp-9cg9`.
  - The policy file deleted: the finding is not excepted, with the same message as for another advisory id.
- **Mutations.** Seventy-two one-at-a-time mutants of the policy and report logic ran against the new tests on a scratch copy: all 72 killed, none survived, none invalid. The control passed (217) before and after, and the mutated file and the whole copy were restored byte for byte. One of the 72 removes the deletion of a left-behind report; the cases written for it kill it. Earlier runs, on earlier test bytes, left survivors that the tests were then corrected for: dropping the package comparison, which a test with another package at the excepted version now kills, and widening the date pattern to non-ASCII digits. The second looked equivalent, because CPython's C `date.fromisoformat` rejects those digits itself (checked on 3.13.11 on Windows and 3.13.14 in the Linux image). It is not equivalent in general: the pure-Python implementation accepts them. Two cases that swap that implementation in now pin the ASCII pattern, and they kill the mutant.
- **Review follow-up.** The independent review of head `79f6d43` found five of its own mutants alive in the 217 tests: a version or advisory id that merely extends the approved one, a package name that extends or shortens the excepted one, two excepted advisories on one package version recorded as one, and the set of locked packages used to decide that an entry is stale. The code was right in each case; the tests did not pin it. Seven tests proposed by the reviewer close those gaps: re-run against the 229 tests, all five mutants are killed, and so are a mutant that returns the skip check to truthiness and one that stops hiding the decoder's error on an unreadable report. Four more cases make the skip check strict (a skip reason of `0`, `false`, an empty list or an empty mapping fails the gate instead of passing on truthiness), and one covers a report nested past the decoder's limit, which now ends in the gate's one-line failure and its evidence file instead of a traceback. The file holds 229 tests after this follow-up.
- **Suites.** `tests/ci` on this Windows host, with the host's global commit signing switched off for the test process only (one test commits in a temporary repository): 580 passed, 14 skipped and 20 failed on the candidate, against 363 passed, 14 skipped and 20 failed on a clean export of `b4f3255`, with the same 20 failing node ids (the tracebacks show missing POSIX attributes and the Windows marker environment); the 217 new tests are the difference. Those first figures belong to the 217-test file; the delta review of the final head counted 592 passed on this host, the 229 tests being the difference. `tests/ci` in the Linux worker image `ocwp-full-python:hermes-20261202` (2 CPUs, no network, source mounted read-only, an export of the final tree): 609 passed, 5 skipped (the Gitleaks canaries, which only the hosted workflow runs) and 0 failed, including the unchanged `test_security_scan.py`. `tests/repository` on this host: 222 passed and 20 failed on the candidate, against 222 passed and 20 failed on the clean export of `b4f3255` with the same launcher and interpreter, and the same 20 failing node ids on both. In the Linux worker image the same `tests/repository`, run on the final tree, gives 242 passed and 0 failed, so those 20 failures are limits of this Windows host and not defects of this change.
- **No test depends on the wall clock.** `tests/ci/test_advisory_exceptions.py` (in its 217-test version, before the twelve tests of the review follow-up were added) and the unchanged `tests/ci/test_security_scan.py` were run under the real clock and under a clock pinned to 2026-12-01 (before `added`) and to 2027-03-01 (after `expires`). The same 4 tests of the existing file fail on this Windows host in all three runs (they fail on the base too), and no test of the new file fails in any of them. A deliberately clock-dependent control test fails under the post-expiry clock and passes on 2027-01-31, so the method can see such a dependence. The gate itself depends on the date by design: after 2027-01-31 it fails on the entry until the entry is deleted or renewed.
- **Static.** `ruff check` and `ruff format --check` on the two Python files, `prettier --check` on the touched documents and the fixture, `reuse lint` (1194 of 1194 files with license information), `scripts/ci/verify_repository.py`, `git diff --check` and a strict YAML load of the ledger (no duplicate key, `current_checkpoint` unchanged) pass.

## Limits

- Review is the control for a new or changed entry: any pull request can edit the file, and the gate cannot tell an approved entry from an unapproved one except through the 45-day cap, the exact matching and the owner of the path. As checked on 2026-12-24, branch protection on `main` requires no reviews, does not enforce them for administrators and has no code-owner review, so a pull request that edits only the policy file is stopped only by the tests that pin the checked-in entry.
- An entry that no finding uses (for example because the advisory was withdrawn) is not reported until it expires or goes stale.
- The Trivy step of the same workflow is unchanged. It is configured for `CRITICAL,HIGH` findings with `--ignore-unfixed`, and the advisory is medium and unfixed. It ran in the hosted job of this pull request at head `79f6d43`, after the audit passed, and reported no finding at those levels.
- The real gate was run on a Windows host, where pip-audit audited 43 dependencies because the markers of `colorama` and `tzdata` are active. The hosted run is on Linux, where the 2026-12-22 report audited 41.
- Dates are UTC. A maintainer who writes today's local date east of UTC can be one day ahead of the hosted clock, and the entry is then not yet effective until the UTC date catches up.

## Closed and pending

Closed on 2026-12-25:

- Hosted checks on the exact final head: `37ce6b0` passed 12 of 12 and the change merged as `b4c9622`.
- Independent reviews of the exact heads `79f6d43` and `37ce6b0`: both approve with nits, no blocker. Two test gaps they named (a whitespace-only skip reason, the traceback chaining of an unreadable report) are closed by the test-gap change of 2026-12-25: `tests/ci/test_advisory_exceptions.py` gained the row `skip-reason-blank`, and its recursion test also asserts `__cause__ is None`.

Still pending:

- The replacement of the Pillow pin and the deletion of the entry, before 2027-01-31.
