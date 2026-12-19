from pathlib import Path

from cycling_workshop.cli import doctor_report
from cycling_workshop.db.schema_revision import MINIMUM_SCHEMA_REVISION
from cycling_workshop.settings import Settings
from sqlalchemy import create_engine, text


def test_doctor_report_checks_database_and_runtime() -> None:
    settings = Settings(
        environment="test",
        database_url="sqlite+pysqlite:///:memory:",
        log_level="WARNING",
        auth_secret="test-secret-that-is-long-enough-for-tests",
    )

    report = doctor_report(settings)

    assert report["ok"] is True
    assert report["environment"] == "test"
    assert report["checks"]["database"] == "ok"
    assert report["checks"]["auth_secret"] == "ok"
    assert report["checks"]["schema"] == "ok"


def _sqlite_settings(path: Path) -> Settings:
    return Settings(
        environment="test",
        database_url=f"sqlite+pysqlite:///{path.as_posix()}",
        log_level="WARNING",
        auth_secret="test-secret-that-is-long-enough-for-tests",
    )


def _write_revision(path: Path, revision: str) -> None:
    engine = create_engine(f"sqlite+pysqlite:///{path.as_posix()}")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL)"))
        connection.execute(
            text("INSERT INTO alembic_version (version_num) VALUES (:revision)"),
            {"revision": revision},
        )
    engine.dispose()


def test_doctor_report_accepts_a_schema_at_the_minimum_revision(tmp_path: Path) -> None:
    path = tmp_path / "doctor.sqlite"
    _write_revision(path, MINIMUM_SCHEMA_REVISION)

    report = doctor_report(_sqlite_settings(path))

    assert report["ok"] is True
    assert report["checks"]["schema"] == "ok"


def test_doctor_report_fails_when_the_schema_is_behind_this_build(tmp_path: Path) -> None:
    path = tmp_path / "doctor.sqlite"
    _write_revision(path, "0004")

    report = doctor_report(_sqlite_settings(path))

    assert report["ok"] is False
    assert report["checks"]["database"] == "ok"
    assert report["checks"]["schema"] == "error:schema_behind"


def test_doctor_report_does_not_claim_a_schema_when_the_database_is_unreachable(
    tmp_path: Path,
) -> None:
    report = doctor_report(_sqlite_settings(tmp_path / "missing-directory" / "doctor.sqlite"))

    assert report["ok"] is False
    assert str(report["checks"]["database"]).startswith("error:")
    assert report["checks"]["schema"] == "unchecked"


def test_doctor_report_fails_when_the_version_table_cannot_be_read(tmp_path: Path) -> None:
    path = tmp_path / "doctor.sqlite"
    engine = create_engine(f"sqlite+pysqlite:///{path.as_posix()}")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE alembic_version (revision_id VARCHAR(32) NOT NULL)"))
    engine.dispose()

    report = doctor_report(_sqlite_settings(path))

    assert report["ok"] is False
    assert report["checks"]["schema"] == "unchecked"
