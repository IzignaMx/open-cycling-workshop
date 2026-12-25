"""Exact, expiring advisory exceptions for the dependency audit gate."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import UTC, date, datetime, timedelta, timezone, tzinfo
from pathlib import Path

import pytest

from scripts.ci import security_scan

ROOT = Path(__file__).resolve().parents[2]
POLICY_FILE = ROOT / "scripts" / "ci" / "dependency-advisory-exceptions.toml"
# Copy of the pip-audit report of failing Security run 51673642128 without advisory prose.
REAL_REPORT = Path(__file__).with_name("fixtures") / "pip-audit-pillow-13.0.0.json"
TODAY = date(2026, 12, 24)  # Tests never read the real clock.
ADVISORY = "GHSA-rr9w-vmjp-9cg9"
ALIAS = "CVE-2026-137940"
OTHER_ADVISORY = "GHSA-2222-3333-4444"
PROSE = "SYNTHETIC ADVISORY PROSE THAT MUST NEVER REACH A LOG"
POLICY_RELATIVE = Path("scripts/ci/dependency-advisory-exceptions.toml")


class Raw(str):
    """TOML source inserted as written, for values Python cannot express as a string."""


class Missing:
    """Marks a key that a helper must leave out."""


MISSING = Missing()


def toml_value(value: object) -> str:
    if isinstance(value, Raw):
        return str(value)
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int | float):
        return repr(value)
    if isinstance(value, str):
        return json.dumps(value)
    if isinstance(value, list):
        return "[" + ", ".join(toml_value(item) for item in value) + "]"
    raise TypeError(value)


def policy_text(*entries: dict[str, object], schema: object = 1, extra: str = "") -> str:
    lines = [] if schema is MISSING else [f"schema = {toml_value(schema)}"]
    if extra:
        lines.append(extra)
    for item in entries:
        lines += ["", "[[exception]]"]
        lines += [f"{key} = {toml_value(value)}" for key, value in item.items()]
    return "\n".join(lines) + "\n"


def write_policy(directory: Path, *entries: dict[str, object], **options: object) -> Path:
    path = directory / "policy.toml"
    path.write_text(policy_text(*entries, **options), encoding="utf-8")  # type: ignore[arg-type]
    return path


ENTRY: dict[str, object] = {
    "advisory": ADVISORY,
    "aliases": [ALIAS],
    "package": "pillow",
    "versions": ["13.0.0"],
    "added": "2026-12-24",
    "expires": "2027-01-31",
    "approved_by": "Synthetic Owner, chat approval of 2026-12-24",
    "reason": "Synthetic reachability argument for the tests.",
    "removal": "Replace the pin with a fixed release, then delete this entry.",
}


def entry(**changes: object) -> dict[str, object]:
    return {**ENTRY, **changes}


def entry_without(key: str) -> dict[str, object]:
    return {name: value for name, value in ENTRY.items() if name != key}


def load(directory: Path, *entries: dict[str, object], **options: object) -> list:
    return security_scan.load_exceptions(write_policy(directory, *entries, **options))


# ---------------------------------------------------------------------------
# Loader: strict shape, exact values, bounded lifetime.
# ---------------------------------------------------------------------------


def test_loader_returns_the_exact_values_of_a_complete_entry(tmp_path: Path) -> None:
    (loaded,) = load(tmp_path, ENTRY)
    assert loaded.advisory == ADVISORY
    assert loaded.aliases == (ALIAS,)
    assert loaded.package == "pillow"
    assert loaded.versions == ("13.0.0",)
    assert loaded.added == date(2026, 12, 24)
    assert loaded.expires == date(2027, 1, 31)
    assert loaded.approved_by == ENTRY["approved_by"]
    assert loaded.reason == ENTRY["reason"]
    assert loaded.removal == ENTRY["removal"]


def test_missing_policy_file_means_no_exceptions(tmp_path: Path) -> None:
    assert security_scan.load_exceptions(tmp_path / "absent.toml") == []


def test_policy_without_entries_means_no_exceptions(tmp_path: Path) -> None:
    assert load(tmp_path) == []


def test_loader_accepts_aliases_that_are_empty(tmp_path: Path) -> None:
    (loaded,) = load(tmp_path, entry(aliases=[]))
    assert loaded.aliases == ()


def test_loader_accepts_several_entries_and_several_exact_versions(tmp_path: Path) -> None:
    second = entry(advisory=OTHER_ADVISORY, package="typing-extensions", versions=["4.16.0"])
    loaded = load(tmp_path, entry(versions=["13.0.0", "13.0.1rc1"]), second)
    assert [item.advisory for item in loaded] == [ADVISORY, OTHER_ADVISORY]
    assert loaded[0].versions == ("13.0.0", "13.0.1rc1")


MALFORMED_ENTRIES = [
    pytest.param(entry(severity="medium"), "unknown key 'severity'", id="unknown-key"),
    *[
        pytest.param(entry_without(key), f"missing key '{key}'", id=f"missing-{key}")
        for key in ENTRY
    ],
    pytest.param(
        entry(advisory="CVE-2026-137940"), "entry 1: advisory must", id="advisory-is-a-cve"
    ),
    pytest.param(
        entry(advisory="ghsa-rr9w-vmjp-9cg9"),
        "entry 1: advisory must",
        id="advisory-lowercase-prefix",
    ),
    pytest.param(
        entry(advisory="GHSA-RR9W-VMJP-9CG9"),
        "entry 1: advisory must",
        id="advisory-uppercase-body",
    ),
    pytest.param(
        entry(advisory="GHSA-rr9w-vmjp"), "entry 1: advisory must", id="advisory-two-groups"
    ),
    pytest.param(
        entry(advisory="GHSA-rr9w-vmjp-9cg"), "entry 1: advisory must", id="advisory-short-group"
    ),
    pytest.param(
        entry(advisory="GHSA-rr9w-vmjp-9cg9-rr9w"),
        "entry 1: advisory must",
        id="advisory-four-groups",
    ),
    pytest.param(
        entry(advisory="GHSA-rr9w-vmjp-9cg9\n"), "entry 1: advisory must", id="advisory-newline"
    ),
    pytest.param(
        entry(advisory=" GHSA-rr9w-vmjp-9cg9"), "entry 1: advisory must", id="advisory-space"
    ),
    pytest.param(entry(advisory=""), "entry 1: advisory must", id="advisory-empty"),
    pytest.param(entry(advisory=7), "entry 1: advisory must", id="advisory-integer"),
    pytest.param(entry(advisory=[ADVISORY]), "entry 1: advisory must", id="advisory-list"),
    pytest.param(entry(aliases=ALIAS), "entry 1: aliases must", id="aliases-string"),
    pytest.param(entry(aliases=[7]), "entry 1: aliases must", id="aliases-integer-item"),
    pytest.param(entry(aliases=[""]), "entry 1: aliases must", id="aliases-empty-item"),
    pytest.param(entry(aliases=["CVE 2026"]), "entry 1: aliases must", id="aliases-space-item"),
    pytest.param(entry(aliases=[ALIAS + "\n"]), "entry 1: aliases must", id="aliases-newline-item"),
    pytest.param(entry(aliases=[ALIAS, ALIAS]), "entry 1: aliases must", id="aliases-duplicate"),
    pytest.param(entry(package="Pillow"), "entry 1: package must", id="package-not-canonical-case"),
    pytest.param(
        entry(package="pil_low"), "entry 1: package must", id="package-not-canonical-underscore"
    ),
    pytest.param(entry(package="pil.low"), "entry 1: package must", id="package-not-canonical-dot"),
    pytest.param(entry(package="pillow "), "entry 1: package must", id="package-trailing-space"),
    pytest.param(entry(package="pillow>=13"), "entry 1: package must", id="package-specifier"),
    pytest.param(entry(package=""), "entry 1: package must", id="package-empty"),
    pytest.param(entry(package=["pillow"]), "entry 1: package must", id="package-list"),
    pytest.param(entry(versions=[]), "entry 1: versions must", id="versions-empty"),
    pytest.param(entry(versions="13.0.0"), "entry 1: versions must", id="versions-string"),
    pytest.param(entry(versions=[13]), "entry 1: versions must", id="versions-integer-item"),
    pytest.param(entry(versions=["13.*"]), "entry 1: versions must", id="versions-wildcard-suffix"),
    pytest.param(entry(versions=["*"]), "entry 1: versions must", id="versions-wildcard"),
    pytest.param(
        entry(versions=["13.0.0", "*"]), "entry 1: versions must", id="versions-wildcard-second"
    ),
    pytest.param(entry(versions=[">=13.0.0"]), "entry 1: versions must", id="versions-lower-bound"),
    pytest.param(entry(versions=["<13.0.1"]), "entry 1: versions must", id="versions-upper-bound"),
    pytest.param(entry(versions=["==13.0.0"]), "entry 1: versions must", id="versions-operator"),
    pytest.param(
        entry(versions=["~=13.0"]), "entry 1: versions must", id="versions-compatible-release"
    ),
    pytest.param(
        entry(versions=["13.0.0,13.0.1"]), "entry 1: versions must", id="versions-comma-list"
    ),
    pytest.param(
        entry(versions=[" 13.0.0"]), "entry 1: versions must", id="versions-leading-space"
    ),
    pytest.param(
        entry(versions=["13.0.0 "]), "entry 1: versions must", id="versions-trailing-space"
    ),
    pytest.param(entry(versions=["13.0.0\n"]), "entry 1: versions must", id="versions-newline"),
    pytest.param(entry(versions=["v13.0.0"]), "entry 1: versions must", id="versions-v-prefix"),
    pytest.param(entry(versions=["latest"]), "entry 1: versions must", id="versions-word"),
    pytest.param(entry(versions=[""]), "entry 1: versions must", id="versions-empty-item"),
    pytest.param(entry(versions=["13..0"]), "entry 1: versions must", id="versions-empty-segment"),
    pytest.param(
        entry(versions=["13.0.0+local"]), "entry 1: versions must", id="versions-local-segment"
    ),
    pytest.param(
        entry(versions=["13.0.0", "13.0.0"]), "entry 1: versions must", id="versions-duplicate"
    ),
    pytest.param(entry(added="2026-12-4"), "entry 1: added must be a quoted", id="added-unpadded"),
    pytest.param(
        entry(added="24-12-2026"), "entry 1: added must be a quoted", id="added-day-first"
    ),
    pytest.param(entry(added="2026/12/24"), "entry 1: added must be a quoted", id="added-slashes"),
    pytest.param(entry(added="20261224"), "entry 1: added must be a quoted", id="added-compact"),
    pytest.param(
        entry(added="2026-12-24T00:00:00Z"), "entry 1: added must be a quoted", id="added-timestamp"
    ),
    pytest.param(
        entry(added="2026-W52-4"), "entry 1: added must be a quoted", id="added-week-date"
    ),
    pytest.param(
        entry(added="2026-02-30"), "entry 1: added must be a quoted", id="added-impossible-day"
    ),
    pytest.param(
        entry(added="2026-13-01"), "entry 1: added must be a quoted", id="added-impossible-month"
    ),
    pytest.param(
        entry(added="2026-12-24\n"), "entry 1: added must be a quoted", id="added-newline"
    ),
    pytest.param(
        entry(added="\u0662\u0660\u0662\u0666-12-24"),
        "entry 1: added must be a quoted",
        id="added-unicode-digits",
    ),
    pytest.param(entry(added=""), "entry 1: added must be a quoted", id="added-empty"),
    pytest.param(entry(added=20261224), "entry 1: added must be a quoted", id="added-integer"),
    pytest.param(
        entry(added=Raw("2026-12-24")),
        "entry 1: added must be a quoted",
        id="added-native-toml-date",
    ),
    pytest.param(
        entry(added=Raw("2026-12-24T00:00:00Z")),
        "entry 1: added must be a quoted",
        id="added-native-timestamp",
    ),
    pytest.param(
        entry(expires="2027-1-31"), "entry 1: expires must be a quoted", id="expires-unpadded"
    ),
    pytest.param(
        entry(expires="2027-02-30"),
        "entry 1: expires must be a quoted",
        id="expires-impossible-day",
    ),
    pytest.param(
        entry(expires="2027-01-31T00:00:00"),
        "entry 1: expires must be a quoted",
        id="expires-timestamp",
    ),
    pytest.param(entry(expires=True), "entry 1: expires must be a quoted", id="expires-boolean"),
    pytest.param(
        entry(expires=Raw("2027-01-31")),
        "entry 1: expires must be a quoted",
        id="expires-native-toml-date",
    ),
    pytest.param(
        entry(expires="2026-12-24"),
        "entry 1: expires must be after added",
        id="expires-equals-added",
    ),
    pytest.param(
        entry(expires="2026-12-23"),
        "entry 1: expires must be after added",
        id="expires-before-added",
    ),
    pytest.param(
        entry(expires="2027-02-08"),
        "entry 1: expires must be at most 45 days after added",
        id="lifetime-46-days",
    ),
    pytest.param(
        entry(expires="2027-12-31"),
        "entry 1: expires must be at most 45 days after added",
        id="lifetime-one-year",
    ),
    pytest.param(
        entry(approved_by=""), "entry 1: approved_by must be non-empty", id="approved-by-empty"
    ),
    pytest.param(
        entry(approved_by=" \t "), "entry 1: approved_by must be non-empty", id="approved-by-blank"
    ),
    pytest.param(
        entry(approved_by=7), "entry 1: approved_by must be non-empty", id="approved-by-integer"
    ),
    pytest.param(entry(reason=""), "entry 1: reason must be non-empty", id="reason-empty"),
    pytest.param(entry(reason="  "), "entry 1: reason must be non-empty", id="reason-blank"),
    pytest.param(entry(reason=["because"]), "entry 1: reason must be non-empty", id="reason-list"),
    pytest.param(entry(removal=""), "entry 1: removal must be non-empty", id="removal-empty"),
    pytest.param(entry(removal="\n"), "entry 1: removal must be non-empty", id="removal-blank"),
    pytest.param(entry(removal=3.5), "entry 1: removal must be non-empty", id="removal-float"),
]


@pytest.mark.parametrize(("bad", "fragment"), MALFORMED_ENTRIES)
def test_loader_rejects_each_malformed_entry_and_names_the_key(
    tmp_path: Path, bad: dict[str, object], fragment: str
) -> None:
    load(tmp_path, ENTRY)  # The unmodified entry is valid, so only the one change can fail.
    with pytest.raises(security_scan.CoverageError, match=fragment):
        load(tmp_path, bad)


NON_ASCII_DATES = [
    pytest.param("\u0662\u0660\u0662\u0666-\u0661\u0662-\u0662\u0664", id="arabic-indic"),
    pytest.param("\uff12\uff10\uff12\uff16-\uff11\uff12-\uff12\uff14", id="fullwidth"),
]


@pytest.mark.parametrize("digits", NON_ASCII_DATES)
def test_dates_stay_ascii_even_when_the_date_parser_would_accept_other_digits(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, digits: str
) -> None:
    """The ASCII pattern, not the parser, keeps other decimal digits out of a date.

    CPython's C `date.fromisoformat` rejects them on its own, but the pure-Python implementation
    that other interpreters use accepts them, so the pattern must hold without the parser.
    """
    pure = pytest.importorskip("_pydatetime")
    try:
        pure.date.fromisoformat(digits)
    except ValueError:
        pytest.skip("this interpreter's pure-Python date parser already rejects these digits")
    monkeypatch.setattr(security_scan, "date", pure.date)
    (loaded,) = load(tmp_path, ENTRY)  # Control: the swapped-in parser still loads a valid entry.
    assert loaded.added.isoformat() == "2026-12-24"
    with pytest.raises(security_scan.CoverageError, match="entry 1: added must be a quoted"):
        load(tmp_path, entry(added=digits))
    with pytest.raises(security_scan.CoverageError, match="entry 1: expires must be a quoted"):
        load(tmp_path, entry(expires=digits))


@pytest.mark.parametrize(
    ("days", "accepted"),
    [(1, True), (44, True), (45, True), (46, False), (90, False), (0, False), (-1, False)],
)
def test_lifetime_is_positive_and_at_most_45_days(
    tmp_path: Path, days: int, accepted: bool
) -> None:
    expires = (date(2026, 12, 24) + timedelta(days=days)).isoformat()
    if accepted:
        (loaded,) = load(tmp_path, entry(expires=expires))
        assert (loaded.expires - loaded.added).days == days
    else:
        fragment = "must be after added" if days <= 0 else "must be at most 45 days after added"
        with pytest.raises(security_scan.CoverageError, match=f"entry 1: expires {fragment}"):
            load(tmp_path, entry(expires=expires))


def test_loader_rejects_duplicate_advisory_ids_even_for_different_packages(
    tmp_path: Path,
) -> None:
    twin = entry(package="pillow-heif", versions=["1.0.0"])
    with pytest.raises(security_scan.CoverageError, match=f"duplicate advisory {ADVISORY}"):
        load(tmp_path, ENTRY, twin)


@pytest.mark.parametrize(
    ("text", "fragment"),
    [
        pytest.param(
            policy_text(ENTRY, schema=MISSING), "schema must be the integer 1", id="schema-missing"
        ),
        pytest.param(policy_text(ENTRY, schema=2), "schema must be the integer 1", id="schema-two"),
        pytest.param(
            policy_text(ENTRY, schema="1"), "schema must be the integer 1", id="schema-string"
        ),
        pytest.param(
            policy_text(ENTRY, schema=True), "schema must be the integer 1", id="schema-boolean"
        ),
        pytest.param(
            policy_text(ENTRY, schema=1.0), "schema must be the integer 1", id="schema-float"
        ),
        pytest.param(
            policy_text(ENTRY, extra="owner = 'x'"),
            "unknown top-level key 'owner'",
            id="top-unknown",
        ),
        pytest.param("schema = 1\nexception = 1\n", "must be an array", id="exception-integer"),
        pytest.param("schema = 1\nexception = ['x']\n", "must be an array", id="exception-strings"),
        pytest.param(
            "schema = 1\n[exception]\nadvisory = 'x'\n", "must be an array", id="exception-table"
        ),
        pytest.param("schema = 1\nthis is not toml\n", "valid TOML", id="syntax-error"),
        pytest.param("schema = 1\nschema = 1\n", "valid TOML", id="duplicate-toml-key"),
    ],
)
def test_loader_rejects_malformed_policy_files(tmp_path: Path, text: str, fragment: str) -> None:
    path = tmp_path / "policy.toml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(security_scan.CoverageError, match=fragment):
        security_scan.load_exceptions(path)


def test_loader_rejects_a_file_that_is_not_utf8_text(tmp_path: Path) -> None:
    path = tmp_path / "policy.toml"
    path.write_bytes(b"schema = 1\n# \xff\xfe\n")
    with pytest.raises(security_scan.CoverageError, match="could not be read"):
        security_scan.load_exceptions(path)


def test_loader_rejects_a_policy_path_that_cannot_be_read(tmp_path: Path) -> None:
    with pytest.raises(security_scan.CoverageError, match="could not be read"):
        security_scan.load_exceptions(tmp_path)


# ---------------------------------------------------------------------------
# Policy currency: expired, not yet effective or stale entries fail the gate.
# ---------------------------------------------------------------------------

LOCKED = {("fastapi", "1.0.0"), ("pillow", "13.0.0"), ("colorama", "0.4.6")}


def test_current_entry_in_the_lock_passes_the_policy_check(tmp_path: Path) -> None:
    security_scan.check_exception_policy(load(tmp_path, ENTRY), LOCKED, TODAY)


def test_policy_check_with_no_entries_passes() -> None:
    security_scan.check_exception_policy([], LOCKED, TODAY)


@pytest.mark.parametrize("today", [date(2026, 12, 24), date(2027, 1, 30), date(2027, 1, 31)])
def test_entry_is_current_from_the_day_it_was_added_through_its_expiry_day(
    tmp_path: Path, today: date
) -> None:
    security_scan.check_exception_policy(load(tmp_path, ENTRY), LOCKED, today)


@pytest.mark.parametrize("today", [date(2027, 2, 1), date(2027, 6, 1)])
def test_expired_entry_fails_and_tells_the_maintainer_to_delete_or_renew(
    tmp_path: Path, today: date
) -> None:
    with pytest.raises(security_scan.CoverageError) as failure:
        security_scan.check_exception_policy(load(tmp_path, ENTRY), LOCKED, today)
    message = str(failure.value)
    assert "expired" in message
    assert "2027-01-31" in message
    assert ADVISORY in message
    assert "pillow" in message
    assert "delete" in message
    assert "renew" in message
    assert "owner" in message


def test_entry_that_is_not_yet_effective_fails(tmp_path: Path) -> None:
    with pytest.raises(security_scan.CoverageError, match=r"not yet.*2026-12-24"):
        security_scan.check_exception_policy(load(tmp_path, ENTRY), LOCKED, date(2026, 12, 23))


@pytest.mark.parametrize(
    "locked",
    [
        pytest.param({("pillow", "13.0.1")}, id="version-bumped"),
        pytest.param({("pillow", "12.9.0")}, id="version-rolled-back"),
        pytest.param({("fastapi", "1.0.0")}, id="package-removed"),
        pytest.param({("pillow-heif", "13.0.0")}, id="other-package-same-version"),
        pytest.param(set(), id="empty-lock"),
    ],
)
def test_stale_entry_fails_and_tells_the_maintainer_to_delete_or_renew(
    tmp_path: Path, locked: set[tuple[str, str]]
) -> None:
    with pytest.raises(security_scan.CoverageError) as failure:
        security_scan.check_exception_policy(load(tmp_path, ENTRY), locked, TODAY)
    message = str(failure.value)
    assert "pillow==13.0.0" in message
    assert ADVISORY in message
    assert "uv.lock" in message
    assert "delete" in message
    assert "renew" in message
    assert "owner" in message


def test_every_listed_version_must_still_be_in_the_lock(tmp_path: Path) -> None:
    both = load(tmp_path, entry(versions=["13.0.0", "13.0.1"]))
    with pytest.raises(security_scan.CoverageError, match=r"pillow==13\.0\.1"):
        security_scan.check_exception_policy(both, LOCKED, TODAY)


def test_policy_check_reports_every_problem_not_only_the_first(tmp_path: Path) -> None:
    entries = load(
        tmp_path,
        entry(versions=["13.0.1"]),
        entry(advisory=OTHER_ADVISORY, package="fastapi", versions=["1.0.0"], expires="2027-01-01"),
    )
    with pytest.raises(security_scan.CoverageError) as failure:
        security_scan.check_exception_policy(entries, LOCKED, date(2027, 1, 15))
    message = str(failure.value)
    assert "pillow==13.0.1" in message
    assert ADVISORY in message
    assert OTHER_ADVISORY in message
    assert "expired" in message


# ---------------------------------------------------------------------------
# Matching: a finding is excepted only when every condition holds.
# ---------------------------------------------------------------------------


def dependency(name: str, version: str, *vulns: dict[str, object], **extra: object) -> dict:
    return {"name": name, "version": version, "vulns": list(vulns), **extra}


def finding(**changes: object) -> dict[str, object]:
    base: dict[str, object] = {
        "id": ADVISORY,
        "fix_versions": [],
        "aliases": [ALIAS],
        "description": PROSE,
    }
    merged = {**base, **changes}
    return {key: value for key, value in merged.items() if value is not MISSING}


def graph(version: str = "13.0.0") -> tuple[set[tuple[str, str]], set[tuple[str, str]]]:
    active = {("fastapi", "1.0.0"), ("pillow", version)}
    return active | {("colorama", "0.4.6")}, active


def pillow_report(*vulns: dict[str, object], version: str = "13.0.0") -> dict[str, object]:
    return {
        "dependencies": [dependency("fastapi", "1.0.0"), dependency("pillow", version, *vulns)],
        "fixes": [],
    }


def audit(
    report: dict[str, object],
    exceptions: list,
    *,
    today: date = TODAY,
    version: str = "13.0.0",
):
    exported, active = graph(version)
    return security_scan.validate_audit(report, exported, active, exceptions, today)


APPLIED = {
    "package": "pillow",
    "version": "13.0.0",
    "advisory": ADVISORY,
    "aliases": [ALIAS],
    "expires": "2027-01-31",
}


def test_the_exact_pillow_finding_is_excepted_and_recorded(tmp_path: Path) -> None:
    result = audit(pillow_report(finding()), load(tmp_path, ENTRY))
    assert result.audited == 2
    assert result.findings == 1
    assert result.applied == [APPLIED]


def test_a_report_without_findings_records_an_empty_list(tmp_path: Path) -> None:
    result = audit(pillow_report(), load(tmp_path, ENTRY))
    assert result.audited == 2
    assert result.findings == 0
    assert result.applied == []


def test_the_same_finding_listed_twice_is_recorded_once(tmp_path: Path) -> None:
    result = audit(pillow_report(finding(), finding()), load(tmp_path, ENTRY))
    assert result.findings == 2
    assert result.applied == [APPLIED]


def test_aliases_are_informational_only(tmp_path: Path) -> None:
    approved = entry(aliases=["CVE-2026-999999"])
    result = audit(pillow_report(finding(aliases=[])), load(tmp_path, approved))
    assert result.applied == [{**APPLIED, "aliases": ["CVE-2026-999999"]}]


def test_each_listed_version_is_excepted(tmp_path: Path) -> None:
    approved = load(tmp_path, entry(versions=["13.0.0", "13.0.1"]))
    result = audit(pillow_report(finding(), version="13.0.1"), approved, version="13.0.1")
    assert result.applied == [{**APPLIED, "version": "13.0.1"}]


def test_package_names_are_compared_in_canonical_form(tmp_path: Path) -> None:
    approved = load(tmp_path, entry(package="zope-interface", versions=["7.2"]))
    report = {"dependencies": [dependency("Zope.Interface", "7.2", finding())]}
    active = {("zope-interface", "7.2")}
    result = security_scan.validate_audit(report, active, active, approved, TODAY)
    assert result.applied == [{**APPLIED, "package": "zope-interface", "version": "7.2"}]


def test_the_last_day_of_validity_still_applies_and_the_next_day_does_not(tmp_path: Path) -> None:
    approved = load(tmp_path, ENTRY)
    assert audit(pillow_report(finding()), approved, today=date(2027, 1, 31)).applied
    with pytest.raises(security_scan.CoverageError, match=r"pillow==13\.0\.0"):
        audit(pillow_report(finding()), approved, today=date(2027, 2, 1))


def test_the_first_day_of_validity_applies_and_the_day_before_does_not(tmp_path: Path) -> None:
    approved = load(tmp_path, ENTRY)
    assert audit(pillow_report(finding()), approved, today=date(2026, 12, 24)).applied
    with pytest.raises(security_scan.CoverageError, match=r"pillow==13\.0\.0"):
        audit(pillow_report(finding()), approved, today=date(2026, 12, 23))


NOT_EXCEPTED = [
    pytest.param({}, "13.0.1", TODAY, id="another-version"),
    pytest.param({}, "12.9.0", TODAY, id="an-older-version"),
    pytest.param({"id": OTHER_ADVISORY}, "13.0.0", TODAY, id="another-advisory"),
    pytest.param(
        {"id": OTHER_ADVISORY, "aliases": [ADVISORY, ALIAS]},
        "13.0.0",
        TODAY,
        id="approved-advisory-only-listed-as-an-alias",
    ),
    pytest.param({"id": ALIAS}, "13.0.0", TODAY, id="approved-alias-reported-as-the-id"),
    pytest.param({}, "13.0.0", date(2027, 2, 1), id="after-expiry"),
    pytest.param({}, "13.0.0", date(2026, 12, 23), id="before-added"),
    pytest.param({"fix_versions": ["13.0.1"]}, "13.0.0", TODAY, id="fix-available"),
    pytest.param({"fix_versions": ["13.0.1", "13.1.0"]}, "13.0.0", TODAY, id="fixes-available"),
    pytest.param({"fix_versions": MISSING}, "13.0.0", TODAY, id="fix-versions-missing"),
    pytest.param({"fix_versions": None}, "13.0.0", TODAY, id="fix-versions-null"),
    pytest.param({"fix_versions": ""}, "13.0.0", TODAY, id="fix-versions-empty-string"),
    pytest.param({"fix_versions": "13.0.1"}, "13.0.0", TODAY, id="fix-versions-string"),
    pytest.param({"fix_versions": [""]}, "13.0.0", TODAY, id="fix-versions-blank-item"),
    pytest.param({"fix_versions": [13]}, "13.0.0", TODAY, id="fix-versions-integer-item"),
    pytest.param({}, "13.0.0.post1", TODAY, id="version-that-extends-the-approved-one"),
    pytest.param({"id": f"{ADVISORY}.1"}, "13.0.0", TODAY, id="id-that-extends-the-approved-id"),
    pytest.param({"id": f"X{ADVISORY}"}, "13.0.0", TODAY, id="id-that-contains-the-approved-id"),
]


@pytest.mark.parametrize(("changes", "version", "today"), NOT_EXCEPTED)
def test_finding_outside_the_exact_exception_fails_naming_package_version_and_id(
    tmp_path: Path, changes: dict[str, object], version: str, today: date
) -> None:
    approved = load(tmp_path, ENTRY)
    report = pillow_report(finding(**changes), version=version)
    with pytest.raises(security_scan.CoverageError) as failure:
        audit(report, approved, today=today, version=version)
    message = str(failure.value)
    assert f"pillow=={version}" in message
    assert str(changes.get("id", ADVISORY)) in message
    assert PROSE not in message


def test_a_finding_in_another_package_at_the_excepted_version_is_not_excepted(
    tmp_path: Path,
) -> None:
    report = {
        "dependencies": [dependency("fastapi", "13.0.0", finding()), dependency("pillow", "13.0.0")]
    }
    both = {("fastapi", "13.0.0"), ("pillow", "13.0.0")}
    with pytest.raises(security_scan.CoverageError, match=rf"fastapi==13\.0\.0 {ADVISORY}"):
        security_scan.validate_audit(report, both, both, load(tmp_path, ENTRY), TODAY)


@pytest.mark.parametrize("other", ["pillow-heif", "pill"])
def test_a_package_whose_name_extends_or_shortens_the_excepted_one_is_not_excepted(
    tmp_path: Path, other: str
) -> None:
    report = {
        "dependencies": [dependency("pillow", "13.0.0"), dependency(other, "13.0.0", finding())]
    }
    both = {("pillow", "13.0.0"), (other, "13.0.0")}
    with pytest.raises(security_scan.CoverageError, match=rf"{other}==13\.0\.0 {ADVISORY}"):
        security_scan.validate_audit(report, both, both, load(tmp_path, ENTRY), TODAY)


def test_an_excepted_finding_does_not_hide_an_unexcepted_one_in_another_package(
    tmp_path: Path,
) -> None:
    report = pillow_report(finding())
    report["dependencies"][0]["vulns"] = [finding(id=OTHER_ADVISORY)]  # type: ignore[index]
    with pytest.raises(security_scan.CoverageError) as failure:
        audit(report, load(tmp_path, ENTRY))
    message = str(failure.value)
    assert f"fastapi==1.0.0 {OTHER_ADVISORY}" in message
    assert ADVISORY not in message


def test_an_excepted_finding_does_not_hide_an_unexcepted_one_in_the_same_package(
    tmp_path: Path,
) -> None:
    report = pillow_report(finding(), finding(id=OTHER_ADVISORY))
    with pytest.raises(security_scan.CoverageError) as failure:
        audit(report, load(tmp_path, ENTRY))
    message = str(failure.value)
    assert f"pillow==13.0.0 {OTHER_ADVISORY}" in message
    assert ADVISORY not in message


def test_every_unexcepted_finding_is_named_in_a_stable_order() -> None:
    report = pillow_report(finding(id="GHSA-3333-4444-5555"), finding(id=OTHER_ADVISORY))
    report["dependencies"].reverse()  # type: ignore[attr-defined]  # Report order is not sorted.
    report["dependencies"][1]["vulns"] = [finding(id="PYSEC-2026-1")]  # type: ignore[index]
    with pytest.raises(security_scan.CoverageError) as failure:
        audit(report, [])
    message = str(failure.value)
    ordered = ["fastapi==1.0.0 PYSEC-2026-1", f"pillow==13.0.0 {OTHER_ADVISORY}", "GHSA-3333-4444"]
    positions = [message.index(part) for part in ordered]
    assert positions == sorted(positions)


def test_applied_exceptions_are_recorded_in_a_stable_order(tmp_path: Path) -> None:
    second = entry(advisory=OTHER_ADVISORY, package="fastapi", versions=["1.0.0"])
    report = pillow_report(finding())
    report["dependencies"].reverse()  # type: ignore[attr-defined]  # Report order is not sorted.
    report["dependencies"][1]["vulns"] = [finding(id=OTHER_ADVISORY)]  # type: ignore[index]
    result = audit(report, load(tmp_path, ENTRY, second))
    assert [(item["package"], item["advisory"]) for item in result.applied] == [
        ("fastapi", OTHER_ADVISORY),
        ("pillow", ADVISORY),
    ]


def test_two_excepted_advisories_on_one_package_version_are_both_recorded(tmp_path: Path) -> None:
    second = entry(advisory=OTHER_ADVISORY, aliases=[])
    report = pillow_report(finding(), finding(id=OTHER_ADVISORY))
    result = audit(report, load(tmp_path, ENTRY, second))
    assert result.findings == 2
    assert [item["advisory"] for item in result.applied] == sorted([ADVISORY, OTHER_ADVISORY])


def test_the_message_offers_the_fixed_release_but_never_the_advisory_prose(
    tmp_path: Path,
) -> None:
    with pytest.raises(security_scan.CoverageError) as failure:
        audit(pillow_report(finding(fix_versions=["13.0.1"])), load(tmp_path, ENTRY))
    message = str(failure.value)
    assert "13.0.1" in message
    assert PROSE not in message
    assert "description" not in message


def test_an_unsafe_fixed_version_is_never_printed(tmp_path: Path) -> None:
    with pytest.raises(security_scan.CoverageError) as failure:
        audit(pillow_report(finding(fix_versions=["1.0\n::error::forged"])), load(tmp_path, ENTRY))
    message = str(failure.value)
    assert f"pillow==13.0.0 {ADVISORY}" in message
    assert "forged" not in message
    assert "\n" not in message


def test_without_any_exception_a_finding_still_fails() -> None:
    with pytest.raises(security_scan.CoverageError, match=rf"pillow==13\.0\.0 {ADVISORY}"):
        audit(pillow_report(finding()), [])


def test_validate_audit_without_exception_arguments_keeps_failing_on_findings() -> None:
    exported, active = graph()
    with pytest.raises(security_scan.CoverageError, match=ADVISORY):
        security_scan.validate_audit(pillow_report(finding()), exported, active)


@pytest.mark.parametrize(
    "extra",
    [
        pytest.param({"skip_reason": "synthetic skip"}, id="skip-reason-text"),
        pytest.param({"skip_reason": " "}, id="skip-reason-blank"),
        pytest.param({"skip_reason": True}, id="skip-reason-flag"),
        pytest.param({"skip_reason": 0}, id="skip-reason-zero"),
        pytest.param({"skip_reason": False}, id="skip-reason-false"),
        pytest.param({"skip_reason": []}, id="skip-reason-empty-list"),
        pytest.param({"skip_reason": {}}, id="skip-reason-empty-mapping"),
    ],
)
def test_a_skipped_dependency_still_fails_when_an_exception_exists(
    tmp_path: Path, extra: dict[str, object]
) -> None:
    approved = load(tmp_path, ENTRY)
    clean_but_skipped = pillow_report(finding())
    clean_but_skipped["dependencies"][0].update(extra)  # type: ignore[index]
    with pytest.raises(security_scan.CoverageError, match="skipped"):
        audit(clean_but_skipped, approved)
    excepted_but_skipped = pillow_report(finding())
    excepted_but_skipped["dependencies"][1].update(extra)  # type: ignore[index]
    with pytest.raises(security_scan.CoverageError, match="skipped"):
        audit(excepted_but_skipped, approved)


@pytest.mark.parametrize(
    "bad_vulns",
    [None, "none", {"id": ADVISORY}, [None], ["GHSA"], [{"fix_versions": []}], [{"id": 7}]],
)
def test_malformed_vulnerability_lists_fail_even_with_an_exception(
    tmp_path: Path, bad_vulns: object
) -> None:
    report = pillow_report(finding())
    report["dependencies"][1]["vulns"] = bad_vulns  # type: ignore[index]
    with pytest.raises(security_scan.CoverageError):
        audit(report, load(tmp_path, ENTRY))


def test_a_missing_vulnerability_list_fails_even_with_an_exception(tmp_path: Path) -> None:
    report = pillow_report(finding())
    del report["dependencies"][1]["vulns"]  # type: ignore[attr-defined,index]
    with pytest.raises(security_scan.CoverageError):
        audit(report, load(tmp_path, ENTRY))


@pytest.mark.parametrize("identifier", ["", "GHSA 1", "GHSA-1\nFAKE", "::error::x", "x" * 200])
def test_an_advisory_id_that_is_unsafe_to_print_fails_as_malformed(
    tmp_path: Path, identifier: str
) -> None:
    with pytest.raises(security_scan.CoverageError, match="malformed") as failure:
        audit(pillow_report(finding(id=identifier)), load(tmp_path, ENTRY))
    assert identifier not in str(failure.value) or identifier == ""


def test_graph_checks_still_apply_when_every_finding_is_excepted(tmp_path: Path) -> None:
    approved = load(tmp_path, ENTRY)
    report = pillow_report(finding())
    exported, active = graph()
    with pytest.raises(security_scan.CoverageError, match="incomplete"):
        security_scan.validate_audit(report, exported, active | {("extra", "1")}, approved, TODAY)
    report["dependencies"].pop(0)  # type: ignore[attr-defined]
    with pytest.raises(security_scan.CoverageError, match="incomplete"):
        security_scan.validate_audit(report, exported, active, approved, TODAY)


def test_the_captured_report_is_excepted_by_the_checked_in_policy() -> None:
    report = json.loads(REAL_REPORT.read_text(encoding="utf-8"))
    names = {
        (security_scan.canonical_name(d["name"]), d["version"]) for d in report["dependencies"]
    }
    exported = names | {("colorama", "0.4.6"), ("tzdata", "2026.3")}
    result = security_scan.validate_audit(
        report, exported, names, security_scan.load_exceptions(POLICY_FILE), TODAY
    )
    assert (result.audited, result.findings) == (41, 1)
    assert result.applied == [APPLIED]
    with pytest.raises(security_scan.CoverageError) as failure:
        security_scan.validate_audit(report, exported, names, [], TODAY)
    assert f"pillow==13.0.0 {ADVISORY}" in str(failure.value)


def test_the_captured_report_fixture_keeps_one_finding_and_no_advisory_prose() -> None:
    text = REAL_REPORT.read_text(encoding="utf-8")
    report = json.loads(text)
    findings = [v for d in report["dependencies"] for v in d["vulns"]]
    assert [(v["id"], v["fix_versions"], v["aliases"]) for v in findings] == [
        (ADVISORY, [], [ALIAS])
    ]
    assert len(text) < 6000


# ---------------------------------------------------------------------------
# The gate end to end: exit status, evidence, log lines and the CLI.
# ---------------------------------------------------------------------------

LOCK = (
    '[[package]]\nname = "fastapi"\nversion = "1.0.0"\n'
    'source = { registry = "https://pypi.org/simple" }\n'
    '[[package]]\nname = "pillow"\nversion = "13.0.0"\n'
    'source = { registry = "https://pypi.org/simple" }\n'
    '[[package]]\nname = "local-project"\nversion = "0.1.0"\n'
    'source = { editable = "services/platform" }\n'
)
EXPORT = "fastapi==1.0.0 \\\n    --hash=sha256:abc\npillow==13.0.0 \\\n    --hash=sha256:def\n"
LINE = "Advisory exception applied:"


def project(root: Path, *entries: dict[str, object]) -> None:
    (root / "uv.lock").write_text(LOCK, encoding="utf-8")
    if entries:
        target = root / POLICY_RELATIVE
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(policy_text(*entries), encoding="utf-8")


def fake_tools(
    monkeypatch: pytest.MonkeyPatch,
    *,
    exit_code: int,
    report: object = None,
    raw: str | None = None,
) -> list[list[str]]:
    commands: list[list[str]] = []

    def run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        commands.append(command)
        if command[0] == "uv":
            Path(command[command.index("--output-file") + 1]).write_text(EXPORT)
            return subprocess.CompletedProcess(command, 0, "")
        target = Path(command[command.index("--output") + 1])
        if raw is not None:
            target.write_text(raw)
        elif report is not None:
            target.write_text(json.dumps(report))
        return subprocess.CompletedProcess(command, exit_code, "Found 1 known vulnerability\n")

    monkeypatch.setattr(security_scan.subprocess, "run", run)
    return commands


def run_gate(root: Path, today: date = TODAY) -> dict[str, object]:
    return security_scan.audit_dependencies(root, root / "evidence", today=today)


def test_excepted_finding_passes_the_gate_records_it_and_prints_one_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    project(tmp_path, ENTRY)
    commands = fake_tools(monkeypatch, exit_code=1, report=pillow_report(finding()))
    evidence = run_gate(tmp_path)
    assert evidence["applied_advisory_exceptions"] == [APPLIED]
    assert evidence["audited_packages"] == 2
    assert evidence["audited_package_versions"] == ["fastapi==1.0.0", "pillow==13.0.0"]
    lines = [line for line in capsys.readouterr().out.splitlines() if line.startswith(LINE)]
    assert len(lines) == 1
    for part in ("pillow==13.0.0", ADVISORY, ALIAS, "2027-01-31", "no fixed release"):
        assert part in lines[0]
    assert PROSE not in lines[0]
    assert not any("--ignore-vuln" in command for command in commands)


def test_run_without_findings_records_an_empty_list_and_prints_no_exception_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    project(tmp_path, ENTRY)
    fake_tools(monkeypatch, exit_code=0, report=pillow_report())
    evidence = run_gate(tmp_path)
    assert evidence["applied_advisory_exceptions"] == []
    assert LINE not in capsys.readouterr().out


def test_run_without_a_policy_file_records_an_empty_list(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project(tmp_path)
    fake_tools(monkeypatch, exit_code=0, report=pillow_report())
    assert run_gate(tmp_path)["applied_advisory_exceptions"] == []


def test_an_entry_for_a_locked_package_that_no_platform_activates_is_not_stale(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    inactive = entry(advisory=OTHER_ADVISORY, aliases=[], package="winonly", versions=["1.0.0"])
    project(tmp_path, inactive)
    # A lock whose third package no platform marker activates (the default lock is replaced).
    (tmp_path / "uv.lock").write_text(
        '[[package]]\nname = "pillow"\nversion = "13.0.0"\n'
        'source = { registry = "https://pypi.org/simple" }\n'
        '[[package]]\nname = "winonly"\nversion = "1.0.0"\n'
        'source = { registry = "https://pypi.org/simple" }\n',
        encoding="utf-8",
    )
    # The fake exporter reads the module-level EXPORT. A lock entry that no marker
    # activates is exported (so it is not stale) but stays out of the active set.
    monkeypatch.setitem(
        globals(),
        "EXPORT",
        "pillow==13.0.0 \\\n    --hash=sha256:abc\n"
        "winonly==1.0.0 ; python_version < '2' \\\n    --hash=sha256:def\n",
    )
    # Only the platform-active packages are audited, so the report lists pillow alone.
    clean = {"dependencies": [dependency("pillow", "13.0.0")], "fixes": []}
    fake_tools(monkeypatch, exit_code=0, report=clean)
    evidence = run_gate(tmp_path)
    assert evidence["marker_excluded_package_versions"] == ["winonly==1.0.0"]


def test_findings_without_a_policy_file_fail(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project(tmp_path)
    fake_tools(monkeypatch, exit_code=1, report=pillow_report(finding()))
    with pytest.raises(security_scan.CoverageError, match=rf"pillow==13\.0\.0 {ADVISORY}"):
        run_gate(tmp_path)


def test_exit_status_one_without_any_finding_is_a_tool_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project(tmp_path, ENTRY)
    fake_tools(monkeypatch, exit_code=1, report=pillow_report())
    with pytest.raises(security_scan.CoverageError, match=r"exit.*1.*no vulnerabilit"):
        run_gate(tmp_path)


def test_exit_status_zero_with_a_finding_is_a_tool_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project(tmp_path, ENTRY)
    fake_tools(monkeypatch, exit_code=0, report=pillow_report(finding()))
    with pytest.raises(security_scan.CoverageError, match=r"exit.*0.*vulnerabilit"):
        run_gate(tmp_path)


@pytest.mark.parametrize("exit_code", [2, 3, 126, 127, 137, -9, 255])
def test_any_exit_status_other_than_zero_or_one_fails_even_with_an_excepted_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, exit_code: int
) -> None:
    project(tmp_path, ENTRY)
    fake_tools(monkeypatch, exit_code=exit_code, report=pillow_report(finding()))
    with pytest.raises(security_scan.CoverageError, match=f"exit code {exit_code}"):
        run_gate(tmp_path)


@pytest.mark.parametrize("exit_code", [0, 1, 2])
def test_a_missing_report_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, exit_code: int
) -> None:
    project(tmp_path, ENTRY)
    fake_tools(monkeypatch, exit_code=exit_code)
    with pytest.raises(security_scan.CoverageError):
        run_gate(tmp_path)


@pytest.mark.parametrize(
    ("exit_code", "left_behind"),
    [
        pytest.param(1, pillow_report(finding()), id="exit-1-with-the-excepted-finding"),
        pytest.param(0, pillow_report(), id="exit-0-with-a-clean-report"),
    ],
)
def test_a_report_left_by_an_earlier_run_is_never_read_as_this_runs_result(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    exit_code: int,
    left_behind: dict[str, object],
) -> None:
    project(tmp_path, ENTRY)
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    (evidence / "pip-audit.json").write_text(json.dumps(left_behind))
    fake_tools(monkeypatch, exit_code=exit_code)  # The tool writes no report in this run.
    with pytest.raises(security_scan.CoverageError, match="did not produce a readable JSON report"):
        run_gate(tmp_path)


def test_a_report_nested_beyond_the_decoder_limit_is_unreadable(tmp_path: Path) -> None:
    report = tmp_path / "pip-audit.json"
    report.write_text("[" * 100_000 + "]" * 100_000, encoding="utf-8")
    with pytest.raises(
        security_scan.CoverageError, match="did not produce a readable JSON report"
    ) as failure:
        security_scan.read_audit_report(report)
    assert failure.value.__suppress_context__ is True
    assert failure.value.__cause__ is None


@pytest.mark.parametrize(
    "raw",
    ["", "not json", "[]", "null", '{"dependencies": []}', '{"dependencies": "x"}', '{"x": 1}'],
)
def test_an_empty_or_malformed_report_fails_even_when_the_exit_status_is_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, raw: str
) -> None:
    project(tmp_path, ENTRY)
    fake_tools(monkeypatch, exit_code=1, raw=raw)
    with pytest.raises(security_scan.CoverageError):
        run_gate(tmp_path)


def test_unexcepted_finding_fails_the_gate_with_an_actionable_message(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project(tmp_path, ENTRY)
    report = pillow_report(finding(id=OTHER_ADVISORY, fix_versions=["13.0.1"]))
    fake_tools(monkeypatch, exit_code=1, report=report)
    with pytest.raises(security_scan.CoverageError) as failure:
        run_gate(tmp_path)
    message = str(failure.value)
    assert f"pillow==13.0.0 {OTHER_ADVISORY}" in message
    assert "13.0.1" in message
    assert "dependency-advisory-exceptions.toml" in message
    assert PROSE not in message


def test_expired_entry_fails_the_gate_even_when_the_report_is_clean(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project(tmp_path, ENTRY)
    fake_tools(monkeypatch, exit_code=0, report=pillow_report())
    with pytest.raises(security_scan.CoverageError, match=r"expired.*delete.*renew"):
        run_gate(tmp_path, today=date(2027, 2, 1))


def test_stale_entry_fails_the_gate_even_when_the_report_is_clean(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project(tmp_path, entry(versions=["13.0.1"]))
    fake_tools(monkeypatch, exit_code=0, report=pillow_report())
    with pytest.raises(security_scan.CoverageError, match=r"pillow==13\.0\.1.*uv\.lock.*renew"):
        run_gate(tmp_path)


def test_a_malformed_policy_file_fails_the_gate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project(tmp_path, entry(versions=["*"]))
    fake_tools(monkeypatch, exit_code=0, report=pillow_report())
    with pytest.raises(security_scan.CoverageError, match="versions"):
        run_gate(tmp_path)


def test_skipped_dependency_fails_the_gate_even_with_an_excepted_finding(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project(tmp_path, ENTRY)
    report = pillow_report(finding())
    report["dependencies"][0]["skip_reason"] = "synthetic"  # type: ignore[index]
    fake_tools(monkeypatch, exit_code=1, report=report)
    with pytest.raises(security_scan.CoverageError, match="skipped"):
        run_gate(tmp_path)


def test_default_date_is_the_utc_calendar_date_not_the_local_one(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    instant = datetime(2026, 12, 25, 5, 30, tzinfo=UTC)  # 23:30 on 2026-12-24 at UTC-06:00

    class FrozenClock(datetime):
        @classmethod
        def now(cls, tz: tzinfo | None = None) -> datetime:  # type: ignore[override]
            if tz is None:
                return instant.astimezone(timezone(timedelta(hours=-6))).replace(tzinfo=None)
            return instant.astimezone(tz)

    monkeypatch.setattr(security_scan, "datetime", FrozenClock)
    today = security_scan.utc_today()
    assert type(today) is date
    assert today == date(2026, 12, 25)


def test_audit_uses_the_injected_utc_clock_when_no_date_is_given(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project(tmp_path, ENTRY)
    fake_tools(monkeypatch, exit_code=0, report=pillow_report())
    monkeypatch.setattr(security_scan, "utc_today", lambda: date(2027, 2, 1))
    with pytest.raises(security_scan.CoverageError, match="expired"):
        security_scan.audit_dependencies(tmp_path, tmp_path / "evidence")
    monkeypatch.setattr(security_scan, "utc_today", lambda: TODAY)
    assert security_scan.audit_dependencies(tmp_path, tmp_path / "evidence")["audited_packages"]


def test_main_passes_and_saves_the_applied_exception_in_the_evidence_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    project(tmp_path, ENTRY)
    fake_tools(monkeypatch, exit_code=1, report=pillow_report(finding()))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["security_scan.py", "dependencies"])
    monkeypatch.setattr(security_scan, "utc_today", lambda: TODAY)
    assert security_scan.main() == 0
    evidence = json.loads(
        (tmp_path / "artifacts" / "security" / "dependencies-coverage.json").read_text()
    )
    assert evidence["status"] == "passed"
    assert evidence["scan"] == "dependencies"
    assert evidence["applied_advisory_exceptions"] == [APPLIED]
    assert evidence["audited_package_versions"] == ["fastapi==1.0.0", "pillow==13.0.0"]
    assert sum(line.startswith(LINE) for line in capsys.readouterr().out.splitlines()) == 1


def test_main_fails_with_a_clear_message_for_an_unexcepted_finding(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    project(tmp_path, ENTRY)
    fake_tools(monkeypatch, exit_code=1, report=pillow_report(finding(id=OTHER_ADVISORY)))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["security_scan.py", "dependencies"])
    monkeypatch.setattr(security_scan, "utc_today", lambda: TODAY)
    assert security_scan.main() == 1
    evidence = json.loads(
        (tmp_path / "artifacts" / "security" / "dependencies-coverage.json").read_text()
    )
    assert evidence["status"] == "failed"
    assert f"pillow==13.0.0 {OTHER_ADVISORY}" in evidence["error"]
    assert "applied_advisory_exceptions" not in evidence
    assert PROSE not in evidence["error"]
    assert f"Security coverage failed: {evidence['error']}" in capsys.readouterr().err


def test_main_fails_for_an_expired_entry_even_without_findings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project(tmp_path, ENTRY)
    fake_tools(monkeypatch, exit_code=0, report=pillow_report())
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["security_scan.py", "dependencies"])
    monkeypatch.setattr(security_scan, "utc_today", lambda: date(2027, 2, 1))
    assert security_scan.main() == 1
    evidence = json.loads(
        (tmp_path / "artifacts" / "security" / "dependencies-coverage.json").read_text()
    )
    assert evidence["status"] == "failed"
    assert "expired" in evidence["error"]


# ---------------------------------------------------------------------------
# The checked-in policy: exactly the exception the owner approved on 2026-12-24.
# ---------------------------------------------------------------------------

PRUNED = {
    ".git",
    ".venv",
    "node_modules",
    "artifacts",
    "__pycache__",
    ".mypy_cache",
    ".ruff_cache",
    ".pytest_cache",
    "dist",
    "coverage",
    ".pnpm-store",
    "playwright-report",
    "test-results",
}


def python_sources() -> list[Path]:
    found: list[Path] = []
    for directory, names, files in os.walk(ROOT):
        names[:] = [name for name in names if name not in PRUNED and not name.startswith(".tmp-")]
        found += [Path(directory, name) for name in files if name.endswith(".py")]
    return found


def test_checked_in_policy_is_exactly_the_owner_approved_pillow_exception() -> None:
    entries = security_scan.load_exceptions(POLICY_FILE)
    assert [
        (e.advisory, e.aliases, e.package, e.versions, e.added, e.expires) for e in entries
    ] == [(ADVISORY, (ALIAS,), "pillow", ("13.0.0",), date(2026, 12, 24), date(2027, 1, 31))]
    (approved,) = entries
    assert "2026-12-24" in approved.approved_by
    assert "owner" in approved.approved_by.lower()
    assert "chat" in approved.approved_by.lower()
    assert "images.py" in approved.reason
    assert 'formats=("PNG",)' in approved.reason
    assert "ImageMath" in approved.reason
    assert "not a proof" in approved.reason
    # The reason states what was checked and no more: the advisory's own impact text, the one
    # module of the inspected wheel that reaches the native code, and the one test that names it.
    assert (
        "impact text names applications that perform an ImageMath divide or modulo"
        in approved.reason
    )
    assert "only PIL/ImageMath.py imports the native _imagingmath module" in approved.reason
    assert "No Python file in this repository uses ImageMath" in approved.reason
    assert "only names it in strings" in approved.reason
    assert "no tracked Python file references ImageMath" not in approved.reason
    assert "so only an application" not in approved.reason
    assert "pin" in approved.removal
    assert "delete" in approved.removal
    assert (
        "test_checked_in_policy_is_exactly_the_owner_approved_pillow_exception" in approved.removal
    )
    security_scan.check_exception_policy(entries, {("pillow", "13.0.0")}, TODAY)


def test_checked_in_policy_is_not_valid_after_its_expiry_or_for_another_pin() -> None:
    entries = security_scan.load_exceptions(POLICY_FILE)
    with pytest.raises(security_scan.CoverageError, match="expired"):
        security_scan.check_exception_policy(entries, {("pillow", "13.0.0")}, date(2027, 2, 1))
    with pytest.raises(security_scan.CoverageError, match=r"uv\.lock"):
        security_scan.check_exception_policy(entries, {("pillow", "13.0.1")}, TODAY)


def test_pillow_exception_premise_holds_in_this_checkout() -> None:
    # A reachability argument over this repository's code, not a proof about the interpreter.
    images = ROOT / "services" / "platform" / "src" / "cycling_workshop" / "branding" / "images.py"
    assert 'formats=("PNG",)' in images.read_text(encoding="utf-8")
    me = Path(__file__).resolve()
    users = [
        path.relative_to(ROOT).as_posix()
        for path in python_sources()
        if path.resolve() != me and "ImageMath" in path.read_text(encoding="utf-8", errors="ignore")
    ]
    assert users == [], "ImageMath is used, so the Pillow advisory exception no longer applies"
