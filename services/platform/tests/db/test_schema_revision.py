"""The schema revision a build needs matches its migrations, and the check reads it correctly."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory
from cycling_workshop.db.schema_revision import MINIMUM_SCHEMA_REVISION, schema_revision_problem
from sqlalchemy import create_engine, text

SERVICE_ROOT = Path(__file__).resolve().parents[2]


def _script() -> ScriptDirectory:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "migrations"))
    return ScriptDirectory.from_config(config)


def test_minimum_schema_revision_is_the_migration_head() -> None:
    assert _script().get_heads() == [MINIMUM_SCHEMA_REVISION], (
        "raise MINIMUM_SCHEMA_REVISION in cycling_workshop/db/schema_revision.py "
        "together with every new migration"
    )


def test_revision_ids_are_four_digits_so_string_order_is_revision_order() -> None:
    revisions = [revision.revision for revision in _script().walk_revisions()]
    assert revisions
    assert all(re.fullmatch(r"\d{4}", revision) for revision in revisions)
    # walk_revisions goes from the head to the base.
    assert revisions == sorted(revisions, reverse=True)


def _problem(tmp_path: Path, revisions: list[str] | None) -> tuple[str, tuple[str, ...]] | None:
    engine = create_engine(f"sqlite+pysqlite:///{(tmp_path / 'schema.sqlite').as_posix()}")
    try:
        if revisions is not None:
            with engine.begin() as connection:
                connection.execute(
                    text("CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL)")
                )
                for revision in revisions:
                    connection.execute(
                        text("INSERT INTO alembic_version (version_num) VALUES (:revision)"),
                        {"revision": revision},
                    )
        with engine.connect() as connection:
            problem = schema_revision_problem(connection)
        return None if problem is None else (problem.code, problem.found)
    finally:
        engine.dispose()


@pytest.mark.parametrize(
    "revisions",
    [
        pytest.param(None, id="sqlite-surrogate-built-from-metadata"),
        pytest.param([MINIMUM_SCHEMA_REVISION], id="at-the-minimum"),
        pytest.param(["9999"], id="newer-schema"),
    ],
)
def test_schema_that_can_serve_this_build_has_no_problem(
    tmp_path: Path, revisions: list[str] | None
) -> None:
    assert _problem(tmp_path, revisions) is None


@pytest.mark.parametrize(
    ("revisions", "expected"),
    [
        pytest.param([], ("schema_revision_missing", ()), id="empty-version-table"),
        pytest.param(["0004"], ("schema_behind", ("0004",)), id="behind"),
        pytest.param(["abcd"], ("schema_revision_unrecognized", ("abcd",)), id="unrecognized"),
        pytest.param(["12345"], ("schema_revision_unrecognized", ("12345",)), id="too-long"),
        pytest.param(
            ["\u0660\u0660\u0661\u0664"],
            ("schema_revision_unrecognized", ("\u0660\u0660\u0661\u0664",)),
            id="non-ascii-digits",
        ),
        pytest.param(
            [MINIMUM_SCHEMA_REVISION, "0004"],
            ("schema_behind", ("0004",)),
            id="any-row-behind",
        ),
    ],
)
def test_schema_that_cannot_serve_this_build_names_the_reason(
    tmp_path: Path, revisions: list[str], expected: tuple[str, tuple[str, ...]]
) -> None:
    assert _problem(tmp_path, revisions) == expected
