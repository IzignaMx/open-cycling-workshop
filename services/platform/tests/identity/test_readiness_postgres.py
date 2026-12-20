"""Readiness and the doctor follow the real PostgreSQL schema revision.

Needs the guarded PostgreSQL database; without it the fixture skips these tests.
"""

import logging

import pytest
from cycling_workshop.cli import doctor_report
from fastapi.testclient import TestClient
from sqlalchemy import text
from test_administration_postgres import administration_postgres as administration_postgres


def _ready(db) -> int:
    with TestClient(db.app, raise_server_exceptions=False) as client:
        return client.get("/health/ready").status_code


def _set_revision(db, revision: str) -> None:
    with db.engine.begin() as connection:
        connection.execute(
            text("UPDATE alembic_version SET version_num = :revision"), {"revision": revision}
        )


def test_postgres_readiness_follows_the_schema_revision(administration_postgres):
    db = administration_postgres

    # Migrated to head by the fixture.
    assert _ready(db) == 200

    # A pre-upgrade snapshot restored under this build: connected, but unable to serve it.
    _set_revision(db, "0004")
    assert _ready(db) == 503

    # A newer recorded revision stays ready by policy, not as a compatibility proof.
    _set_revision(db, "9999")
    assert _ready(db) == 200

    # A PostgreSQL database that was never migrated has no version table at all.
    with db.engine.begin() as connection:
        connection.execute(text("DROP TABLE alembic_version"))
    assert _ready(db) == 503


def test_postgres_doctor_follows_the_schema_revision(administration_postgres):
    db = administration_postgres
    settings = db.app.state.settings

    report = doctor_report(settings)
    assert report["ok"] is True
    assert report["checks"]["schema"] == "ok"

    _set_revision(db, "0004")
    report = doctor_report(settings)
    assert report["ok"] is False
    assert report["checks"]["database"] == "ok"
    assert report["checks"]["schema"] == "error:schema_behind"

    _set_revision(db, "9999")
    assert doctor_report(settings)["checks"]["schema"] == "ok"

    with db.engine.begin() as connection:
        connection.execute(text("DROP TABLE alembic_version"))
    assert doctor_report(settings)["checks"]["schema"] == "error:schema_not_migrated"


def test_postgres_readiness_and_doctor_name_the_exception_when_the_version_table_is_unreadable(
    administration_postgres, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
):
    db = administration_postgres
    # The fixture migrates in process, which disables existing application loggers.
    monkeypatch.setattr(logging.getLogger("cycling_workshop.app"), "disabled", False)
    with db.engine.begin() as connection:
        connection.execute(text("ALTER TABLE alembic_version RENAME COLUMN version_num TO moved"))

    with caplog.at_level(logging.WARNING):
        status = _ready(db)
    report = doctor_report(db.app.state.settings)

    assert status == 503
    records = [
        record
        for record in caplog.records
        if record.name == "cycling_workshop.app" and record.levelno >= logging.WARNING
    ]
    assert [record.getMessage() for record in records] == ["readiness failed: ProgrammingError"]
    assert "version_num" not in caplog.text
    assert report["ok"] is False
    assert report["checks"]["database"] == "error:ProgrammingError"
    assert report["checks"]["schema"] == "unchecked"
