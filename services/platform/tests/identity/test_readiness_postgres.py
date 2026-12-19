"""Readiness and the doctor follow the real PostgreSQL schema revision.

Needs the guarded PostgreSQL database; without it the fixture skips these tests.
"""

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
