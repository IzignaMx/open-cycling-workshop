#!/usr/bin/env python3
"""Fail-closed security coverage for the exact hosted checkout and locked graph."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tomllib
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import NamedTuple

# Digest observed for the existing v8.30.1 image in Security job 116015794692.
GITLEAKS_IMAGE = (
    "zricethezav/gitleaks:v8.30.1"
    "@sha256:c00b6bd0aeb3071cbcb79009cb16a60dd9e0a7c60e2be9ab65d25e6bc8abbb7f"
)
PIP_AUDIT = "pip-audit==2.9.0"
# Exact, expiring exceptions for advisories that have no fixed release yet. Relative to the root.
EXCEPTIONS_FILE = Path("scripts/ci/dependency-advisory-exceptions.toml")
MAX_EXCEPTION_DAYS = 45
EXCEPTION_KEYS = (
    "advisory",
    "aliases",
    "package",
    "versions",
    "added",
    "expires",
    "approved_by",
    "reason",
    "removal",
)
ADVISORY_ID = re.compile(r"GHSA-[0-9a-z]{4}-[0-9a-z]{4}-[0-9a-z]{4}")
ALIAS_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
CANONICAL_PACKAGE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
EXACT_VERSION = re.compile(
    r"[0-9]+(?:\.[0-9]+)*(?:(?:a|b|rc)[0-9]+)?(?:\.post[0-9]+)?(?:\.dev[0-9]+)?"
)
ISO_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
# Text taken from a pip-audit report is only ever printed when it is this plain.
REPORT_TEXT = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+!:-]{0,127}")
# Include detached PR merge HEAD and merge-only additions, not only branch tips.
GIT_LOG_OPTIONS = "--full-history --all HEAD -m --no-ext-diff"
ANSI = re.compile(r"\x1b\[[0-9;]*m")


class CoverageError(RuntimeError):
    """A scan has not established the intended coverage."""


@dataclass(frozen=True)
class AdvisoryException:
    """An owner-approved, exact and expiring exception for one advisory."""

    advisory: str
    aliases: tuple[str, ...]
    package: str
    versions: tuple[str, ...]
    added: date
    expires: date
    approved_by: str
    reason: str
    removal: str


class AuditResult(NamedTuple):
    audited: int
    findings: int
    applied: list[dict[str, object]]


def utc_today() -> date:
    return datetime.now(UTC).date()


def execute(command: list[str], root: Path, log_path: Path) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        command, cwd=root, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=900
    )
    log_path.write_text(result.stdout, encoding="utf-8")
    print(result.stdout, end="", flush=True)
    return result


def require_success(result: subprocess.CompletedProcess[str], operation: str) -> None:
    if result.returncode != 0:
        raise CoverageError(f"{operation} failed with exit code {result.returncode}")


def container_command(root: Path, entrypoint: str, arguments: list[str]) -> list[str]:
    return [
        "docker",
        "run",
        "--rm",
        "--read-only",
        "--network",
        "none",
        "--user",
        f"{os.getuid()}:{os.getgid()}",
        "--mount",
        f"type=bind,src={root},dst=/repo,readonly",
        "--workdir",
        "/repo",
        # Do not inherit the image's wildcard trust config, runner credentials,
        # HOME or Docker socket. Matching ownership makes exceptions unnecessary.
        "--env",
        "GIT_CONFIG_GLOBAL=/dev/null",
        "--env",
        "GIT_CONFIG_NOSYSTEM=1",
        "--entrypoint",
        entrypoint,
        GITLEAKS_IMAGE,
        *arguments,
    ]


def validate_gitleaks(output: str, exit_code: int) -> dict[str, int]:
    text = ANSI.sub("", output)
    if exit_code != 0 or re.search(r"\b(?:ERR|FTL)\b|fatal:", text):
        raise CoverageError(
            "Gitleaks failed or logged an error; success/clean text is insufficient"
        )
    commits = re.findall(r"\b(\d+) commits? scanned\.", text)
    scanned_bytes = re.findall(r"\bscanned ~(\d+) bytes \([^\n)]+\) in\b", text)
    if len(commits) != 1 or len(scanned_bytes) != 1:
        raise CoverageError("Gitleaks did not report unambiguous commit and byte coverage")
    if int(commits[0]) <= 0 or int(scanned_bytes[0]) <= 0:
        raise CoverageError("Gitleaks scanned no commits or bytes")
    return {"commits_scanned": int(commits[0]), "bytes_scanned": int(scanned_bytes[0])}


def scan_secrets(root: Path, output: Path) -> dict[str, object]:
    if not (root / ".git").is_dir():
        raise CoverageError(
            "Secret scanning requires a standalone full checkout, not a linked worktree"
        )
    output.mkdir(parents=True, exist_ok=True)
    pull = execute(["docker", "pull", GITLEAKS_IMAGE], root, output / "gitleaks-image.log")
    require_success(pull, "Gitleaks image pull")
    # Traverse the same patches before scanning. Never print patch contents.
    # This catches missing objects, shallow history, unreadable Git ownership,
    # and Git failures even if Gitleaks itself later returns a misleading zero.
    preflight = (
        'test "$(git rev-parse --is-shallow-repository)" = false; '
        "git rev-parse --verify HEAD; git rev-list --count --all HEAD; "
        f"git log -p -U0 {GIT_LOG_OPTIONS} > /dev/null"
    )
    checked = execute(
        container_command(root, "sh", ["-eu", "-c", preflight]),
        root,
        output / "gitleaks-preflight.log",
    )
    require_success(checked, "Full-history Git preflight")
    lines = checked.stdout.strip().splitlines()
    if len(lines) != 2 or not re.fullmatch(r"[0-9a-f]{40}", lines[0]):
        raise CoverageError("Git preflight did not identify the exact checkout")
    if not lines[1].isdigit() or int(lines[1]) <= 0:
        raise CoverageError("Git preflight found no reachable commits")
    result, findings = execute_gitleaks(
        container_command(
            root,
            "gitleaks",
            [
                "git",
                "/repo",
                f"--log-opts={GIT_LOG_OPTIONS}",
                "--exit-code=1",
                "--no-banner",
                "--no-color",
            ],
        ),
        root,
        output,
    )
    coverage = validate_gitleaks(result.stdout, result.returncode)
    if findings:
        raise CoverageError("Gitleaks reported findings despite a successful exit")
    return {
        "git_sha": lines[0],
        "image": GITLEAKS_IMAGE,
        "scope": GIT_LOG_OPTIONS,
        "reachable_commits": int(lines[1]),
        **coverage,
        "findings_count": len(findings),
    }


def safe_gitleaks_findings(raw: str) -> list[dict[str, object]]:
    """Whitelist metadata; never retain report match/secret/context or author fields."""
    if len(raw) > 16 * 1024 * 1024:
        raise CoverageError("Gitleaks report exceeds the bounded metadata parser limit")
    try:
        report = json.loads(raw)
    except ValueError:
        raise CoverageError("Gitleaks did not produce a valid JSON report") from None
    if not isinstance(report, list):
        raise CoverageError("Gitleaks report is not a findings array")
    findings = []
    for finding in report:
        if not isinstance(finding, dict):
            raise CoverageError("Gitleaks finding metadata is malformed")
        path = finding.get("File")
        rule = finding.get("RuleID")
        commit = finding.get("Commit", "")
        start = finding.get("StartLine")
        end = finding.get("EndLine")
        if (
            not isinstance(path, str)
            or not path
            or len(path) > 4096
            or any(ord(char) < 32 for char in path)
            or Path(path).is_absolute()
            or ".." in Path(path).parts
            or not isinstance(rule, str)
            or not re.fullmatch(r"[a-z0-9-]{1,100}", rule)
            or not isinstance(commit, str)
            or not re.fullmatch(r"(?:[a-f0-9]{40})?", commit)
            or type(start) is not int
            or type(end) is not int
            or start < 1
            or end < start
        ):
            raise CoverageError("Gitleaks finding metadata failed validation")
        prefix = f"{commit}:" if commit else ""
        findings.append(
            {
                "rule": rule,
                "path": path,
                "start_line": start,
                "end_line": end,
                "commit": commit,
                "fingerprint": f"{prefix}{path}:{rule}:{start}",
            }
        )
    return findings


def execute_gitleaks(
    command: list[str], root: Path, output: Path
) -> tuple[subprocess.CompletedProcess[str], list[dict[str, object]]]:
    # JSON is captured privately, never merged into log stdout or saved raw.
    # --redact is defense in depth, not permission to retain contextual fields.
    result = subprocess.run(
        [*command, "--redact=100", "--report-format=json", "--report-path=-"],
        cwd=root,
        text=True,
        capture_output=True,
        timeout=900,
    )
    (output / "gitleaks.log").write_text(result.stderr, encoding="utf-8")
    print(result.stderr, end="", flush=True)
    findings = safe_gitleaks_findings(result.stdout)
    (output / "gitleaks-findings.json").write_text(
        json.dumps(findings, indent=2) + "\n", encoding="utf-8"
    )
    # Return only the redacted log, so callers cannot accidentally emit raw JSON.
    return subprocess.CompletedProcess(result.args, result.returncode, result.stderr), findings


def canonical_name(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def validate_export(lock: Path, exported: str) -> tuple[set[tuple[str, str]], set[tuple[str, str]]]:
    """Prove lock export completeness and select every environment-active dependency."""
    from packaging.requirements import Requirement

    packages = tomllib.loads(lock.read_text(encoding="utf-8"))["package"]
    locked = set()
    for package in packages:
        source = package["source"]
        if "registry" in source:
            locked.add((canonical_name(package["name"]), package["version"]))
        elif not ("editable" in source or "virtual" in source):
            raise CoverageError(
                "Non-registry dependency requires an explicit audit coverage design"
            )
    exported_packages: set[tuple[str, str]] = set()
    active: set[tuple[str, str]] = set()
    for raw in exported.splitlines():
        line = raw.strip().removesuffix("\\").strip()
        if not line or line.startswith(("#", "--hash=")):
            continue
        requirement = Requirement(line)
        specifiers = list(requirement.specifier)
        if requirement.url or len(specifiers) != 1 or specifiers[0].operator != "==":
            raise CoverageError("Export contains an unpinned or unsupported dependency")
        dependency = (canonical_name(requirement.name), specifiers[0].version)
        exported_packages.add(dependency)
        if requirement.marker is None or requirement.marker.evaluate():
            active.add(dependency)
    if not locked or exported_packages != locked:
        raise CoverageError("Export does not exactly cover the locked third-party package versions")
    return exported_packages, active


def parse_exception(table: dict[str, object], number: int) -> AdvisoryException:
    where = f"Advisory exception policy entry {number}"

    def reject(key: str, problem: str) -> CoverageError:
        return CoverageError(f"{where}: {key} {problem}")

    unknown = sorted(set(table) - set(EXCEPTION_KEYS))
    if unknown:
        raise CoverageError(f"{where}: unknown key {unknown[0]!r}")
    missing = [key for key in EXCEPTION_KEYS if key not in table]
    if missing:
        raise CoverageError(f"{where}: missing key {missing[0]!r}")
    advisory = table["advisory"]
    if not isinstance(advisory, str) or not ADVISORY_ID.fullmatch(advisory):
        raise reject("advisory", "must be a GitHub advisory id such as GHSA-xxxx-xxxx-xxxx")
    aliases = table["aliases"]
    if (
        not isinstance(aliases, list)
        or not all(isinstance(alias, str) and ALIAS_ID.fullmatch(alias) for alias in aliases)
        or len(set(aliases)) != len(aliases)
    ):
        raise reject("aliases", "must be a list of distinct advisory ids")
    package = table["package"]
    if not isinstance(package, str) or not CANONICAL_PACKAGE.fullmatch(package):
        raise reject("package", "must be a canonical package name (lowercase, hyphens)")
    versions = table["versions"]
    if (
        not isinstance(versions, list)
        or not versions
        or not all(
            isinstance(version, str) and EXACT_VERSION.fullmatch(version) for version in versions
        )
        or len(set(versions)) != len(versions)
    ):
        raise reject("versions", "must be a non-empty list of distinct exact versions (no ranges)")
    added = parse_policy_date(table["added"])
    if added is None:
        raise reject("added", 'must be a quoted YYYY-MM-DD date such as "2026-12-24"')
    expires = parse_policy_date(table["expires"])
    if expires is None:
        raise reject("expires", 'must be a quoted YYYY-MM-DD date such as "2027-01-31"')
    if expires <= added:
        raise reject("expires", "must be after added")
    if (expires - added).days > MAX_EXCEPTION_DAYS:
        raise reject("expires", f"must be at most {MAX_EXCEPTION_DAYS} days after added")
    for key in ("approved_by", "reason", "removal"):
        text = table[key]
        if not isinstance(text, str) or not text.strip():
            raise reject(key, "must be non-empty text")
    return AdvisoryException(
        advisory=advisory,
        aliases=tuple(aliases),
        package=package,
        versions=tuple(versions),
        added=added,
        expires=expires,
        approved_by=str(table["approved_by"]),
        reason=str(table["reason"]),
        removal=str(table["removal"]),
    )


def parse_policy_date(value: object) -> date | None:
    if not isinstance(value, str) or not ISO_DATE.fullmatch(value):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def load_exceptions(path: Path) -> list[AdvisoryException]:
    """Parse the exception policy strictly; an absent file means there are no exceptions."""
    if not path.exists():
        return []
    try:
        document = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as error:
        raise CoverageError(f"Advisory exception policy is not valid TOML: {error}") from None
    except (OSError, ValueError) as error:
        raise CoverageError(
            f"Advisory exception policy could not be read: {type(error).__name__}"
        ) from None
    schema = document.get("schema")
    if type(schema) is not int or schema != 1:
        raise CoverageError("Advisory exception policy: schema must be the integer 1")
    unknown = sorted(set(document) - {"schema", "exception"})
    if unknown:
        raise CoverageError(f"Advisory exception policy: unknown top-level key {unknown[0]!r}")
    tables = document.get("exception", [])
    if not isinstance(tables, list) or not all(isinstance(table, dict) for table in tables):
        raise CoverageError(
            "Advisory exception policy: exception must be an array of [[exception]] tables"
        )
    exceptions = [parse_exception(table, number) for number, table in enumerate(tables, start=1)]
    seen: set[str] = set()
    for item in exceptions:
        if item.advisory in seen:
            raise CoverageError(f"Advisory exception policy: duplicate advisory {item.advisory}")
        seen.add(item.advisory)
    return exceptions


def check_exception_policy(
    exceptions: Iterable[AdvisoryException], exported: set[tuple[str, str]], today: date
) -> None:
    """Fail on any entry that is expired, not yet effective or no longer matches the lock."""
    problems = []
    for item in exceptions:
        label = f"{item.advisory} ({item.package})"
        if today > item.expires:
            problems.append(f"{label} expired on {item.expires.isoformat()}")
        if today < item.added:
            problems.append(f"{label} is not yet effective (added {item.added.isoformat()})")
        problems.extend(
            f"{label} names {item.package}=={version}, which is not in uv.lock"
            for version in item.versions
            if (item.package, version) not in exported
        )
    if problems:
        raise CoverageError(
            "Advisory exception policy is not current: "
            + "; ".join(problems)
            + ". To fix this, delete each such entry from "
            + EXCEPTIONS_FILE.as_posix()
            + ", or renew it only with the repository owner's approval."
        )


def exception_applies(
    item: AdvisoryException,
    package: str,
    version: str,
    advisory: str,
    fix_versions: list[str] | None,
    today: date,
) -> bool:
    """Every condition must hold; any other package, version, advisory or day is not excepted."""
    return (
        package == item.package
        and version in item.versions
        and advisory == item.advisory
        and item.added <= today <= item.expires
        and fix_versions == []
    )


def validate_audit(
    report: dict[str, object],
    exported: set[tuple[str, str]],
    active: set[tuple[str, str]],
    exceptions: Sequence[AdvisoryException] = (),
    today: date | None = None,
) -> AuditResult:
    if not isinstance(report, dict):
        raise CoverageError("pip-audit report is not a JSON object")
    dependencies = report.get("dependencies")
    if not isinstance(dependencies, list) or not dependencies:
        raise CoverageError("pip-audit did not audit any project dependencies")
    day = utc_today() if today is None else today
    audited = set()
    findings: list[tuple[str, str, str, list[str] | None]] = []
    for dependency in dependencies:
        if not isinstance(dependency, dict):
            raise CoverageError("pip-audit dependency entry is malformed")
        if not isinstance(dependency.get("name"), str) or not isinstance(
            dependency.get("version"), str
        ):
            raise CoverageError("pip-audit dependency name/version is missing")
        # Only an absent, null or empty skip reason means "not skipped". Any other value is a skip
        # pip-audit reported, whatever its type, and must not pass on truthiness alone.
        skip = dependency.get("skip_reason")
        if not (skip is None or skip == ""):
            raise CoverageError("pip-audit skipped a dependency")
        vulns = dependency.get("vulns")
        if not isinstance(vulns, list):
            raise CoverageError("pip-audit dependency vulnerability list is missing or malformed")
        package = canonical_name(dependency["name"])
        audited.add((package, dependency["version"]))
        for vuln in vulns:
            advisory = vuln.get("id") if isinstance(vuln, dict) else None
            if not isinstance(advisory, str) or not REPORT_TEXT.fullmatch(advisory):
                raise CoverageError("pip-audit vulnerability entry is malformed")
            fixes = vuln.get("fix_versions")
            known = (
                fixes
                if isinstance(fixes, list)
                and all(isinstance(fix, str) and REPORT_TEXT.fullmatch(fix) for fix in fixes)
                else None
            )
            findings.append((package, dependency["version"], advisory, known))
    if audited != active or not audited <= exported:
        raise CoverageError(
            "pip-audit report is incomplete or differs from the exported project graph"
        )
    uncovered = []
    applied: dict[tuple[str, str, str], dict[str, object]] = {}
    for package, version, advisory, fixes in findings:
        covering = next(
            (
                item
                for item in exceptions
                if exception_applies(item, package, version, advisory, fixes, day)
            ),
            None,
        )
        if covering is None:
            uncovered.append((package, version, advisory, fixes))
        else:
            applied[(package, version, advisory)] = {
                "package": package,
                "version": version,
                "advisory": advisory,
                "aliases": list(covering.aliases),
                "expires": covering.expires.isoformat(),
            }
    if uncovered:
        listing = "; ".join(
            f"{package}=={version} {advisory}"
            + (f" (fixed in {', '.join(fixes)})" if fixes else "")
            for package, version, advisory, fixes in sorted(uncovered, key=lambda found: found[:3])
        )
        raise CoverageError(
            f"pip-audit found vulnerabilities that no advisory exception covers: {listing}. "
            "Upgrade the package. Only while pip-audit reports no fixed release may the repository "
            f"owner approve an exact, expiring entry in {EXCEPTIONS_FILE.as_posix()}."
        )
    return AuditResult(len(audited), len(findings), [applied[key] for key in sorted(applied)])


def read_audit_report(report: Path) -> dict[str, object]:
    try:
        return json.loads(report.read_text(encoding="utf-8"))
    except RecursionError:
        # A report nested beyond the decoder's limit is unreadable too; keep the gate's one-line
        # failure and its evidence file instead of a traceback.
        raise CoverageError("pip-audit did not produce a readable JSON report") from None
    except (OSError, ValueError):
        raise CoverageError("pip-audit did not produce a readable JSON report") from None


def audit_dependencies(root: Path, output: Path, today: date | None = None) -> dict[str, object]:
    from packaging.markers import default_environment

    day = utc_today() if today is None else today
    output.mkdir(parents=True, exist_ok=True)
    requirements = output / "python-requirements.txt"
    report = output / "pip-audit.json"
    lock = root / "uv.lock"
    lock_hash = hashlib.sha256(lock.read_bytes()).hexdigest()
    export = execute(
        [
            "uv",
            "export",
            "--locked",
            "--all-packages",
            "--all-groups",
            "--all-extras",
            "--no-emit-workspace",
            "--format",
            "requirements-txt",
            "--no-header",
            "--output-file",
            str(requirements),
        ],
        root,
        output / "python-export.log",
    )
    require_success(export, "Locked workspace export")
    if hashlib.sha256(lock.read_bytes()).hexdigest() != lock_hash:
        raise CoverageError("Dependency audit changed uv.lock")
    exported, active = validate_export(lock, requirements.read_text(encoding="utf-8"))
    inputs = {
        "tool": PIP_AUDIT,
        "uv_lock_sha256": lock_hash,
        "requirements_sha256": hashlib.sha256(requirements.read_bytes()).hexdigest(),
        "locked_packages": len(exported),
        "expected_active_package_versions": [
            f"{name}=={version}" for name, version in sorted(active)
        ],
        "marker_excluded_package_versions": [
            f"{name}=={version}" for name, version in sorted(exported - active)
        ],
        "marker_environment": default_environment(),
        "scope": "all workspace packages, groups and extras; current Python/platform markers",
        "python": sys.version.split()[0],
        "platform": sys.platform,
    }
    # Keep intended coverage even when the real audit finds vulnerabilities.
    (output / "dependency-input.json").write_text(
        json.dumps(inputs, indent=2) + "\n", encoding="utf-8"
    )
    exceptions = load_exceptions(root / EXCEPTIONS_FILE)
    check_exception_policy(exceptions, exported, day)
    # Only a report written by this run may decide the gate. pip-audit also exits 1 on its own
    # fatal errors, and a report left behind by an earlier run must never stand in for it.
    report.unlink(missing_ok=True)
    audit = execute(
        [
            "uvx",
            "--python",
            sys.executable,
            "--from",
            PIP_AUDIT,
            "pip-audit",
            "--requirement",
            str(requirements),
            "--require-hashes",
            "--disable-pip",
            "--strict",
            "--format",
            "json",
            "--output",
            str(report),
        ],
        root,
        output / "pip-audit.log",
    )
    # pip-audit exits 1 when it finds vulnerabilities. Any other status, and a status
    # that disagrees with the report, means the tool did not do what the gate relies on.
    if audit.returncode not in (0, 1):
        raise CoverageError(f"Project dependency audit failed with exit code {audit.returncode}")
    result = validate_audit(read_audit_report(report), exported, active, exceptions, day)
    if (audit.returncode == 1) != (result.findings > 0):
        raise CoverageError(
            f"pip-audit exited with status {audit.returncode} but its report lists "
            + ("vulnerabilities" if result.findings else "no vulnerabilities")
            + "; treating the run as a tool failure"
        )
    if hashlib.sha256(lock.read_bytes()).hexdigest() != lock_hash:
        raise CoverageError("Dependency audit changed uv.lock")
    for item in result.applied:
        print(
            f"Advisory exception applied: {item['package']}=={item['version']} "
            f"{item['advisory']} (aliases: {', '.join(item['aliases']) or 'none'}); "
            f"no fixed release reported; expires {item['expires']}",
            flush=True,
        )
    return {
        **inputs,
        "audited_packages": result.audited,
        "audited_package_versions": [f"{name}=={version}" for name, version in sorted(active)],
        "applied_advisory_exceptions": result.applied,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scan", choices=("secrets", "dependencies"))
    args = parser.parse_args()
    root = Path.cwd().resolve()
    output = root / "artifacts" / "security"
    output.mkdir(parents=True, exist_ok=True)
    evidence: dict[str, object] = {"status": "failed", "scan": args.scan}
    try:
        scan = scan_secrets if args.scan == "secrets" else audit_dependencies
        evidence.update(scan(root, output))
        evidence["status"] = "passed"
    except (CoverageError, OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        evidence["error"] = str(error)
        print(f"Security coverage failed: {error}", file=sys.stderr)
    (output / f"{args.scan}-coverage.json").write_text(
        json.dumps(evidence, indent=2) + "\n", encoding="utf-8"
    )
    return 0 if evidence["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
