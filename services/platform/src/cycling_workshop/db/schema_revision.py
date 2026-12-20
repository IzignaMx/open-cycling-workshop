"""The schema revision this build needs, and how readiness and the doctor check it."""

from __future__ import annotations

import re
from dataclasses import dataclass

from sqlalchemy import inspect, text
from sqlalchemy.engine import Connection

# Alembic revision the code was written against (its migration head). A database behind it is
# refused. One at or past it is accepted by policy: Phase 7 expands migrations before the new
# build starts, but nothing here proves that this build works on a newer schema.
# tests/db/test_schema_revision.py fails when a migration is added without raising this value.
MINIMUM_SCHEMA_REVISION = "0014"

_REVISION_ID = re.compile(r"[0-9]{4}")


@dataclass(frozen=True, slots=True)
class SchemaProblem:
    """Why the connected database cannot serve this build, without any connection detail."""

    code: str
    found: tuple[str, ...] = ()


def schema_revision_problem(connection: Connection) -> SchemaProblem | None:
    """Return the reason the schema cannot serve this build, or None when the policy accepts it.

    Revision ids are four digits, so comparing them as strings orders them. A newer schema is
    accepted by policy (migrations are expand-first); this check does not show that an older
    build works on it. A SQLite database built from metadata has no version table and is
    accepted; a PostgreSQL database without one was never migrated.
    """
    if not inspect(connection).has_table("alembic_version"):
        if connection.dialect.name == "postgresql":
            return SchemaProblem("schema_not_migrated")
        return None
    found = tuple(
        str(revision)
        for revision in connection.execute(
            text("SELECT version_num FROM alembic_version")
        ).scalars()
    )
    if not found:
        return SchemaProblem("schema_revision_missing")
    if not all(_REVISION_ID.fullmatch(revision) for revision in found):
        return SchemaProblem("schema_revision_unrecognized", found)
    behind = tuple(revision for revision in found if revision < MINIMUM_SCHEMA_REVISION)
    if behind:
        return SchemaProblem("schema_behind", behind)
    return None
