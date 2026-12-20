import logging
from pathlib import Path
from typing import NoReturn

import pytest
from cycling_workshop.app import create_app
from cycling_workshop.db.schema_revision import MINIMUM_SCHEMA_REVISION
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import sessionmaker


def _client_with_schema(tmp_path: Path, revisions: list[str] | None) -> tuple[TestClient, Engine]:
    """A SQLite file whose version table holds the given rows (None: no version table)."""
    engine = create_engine(f"sqlite+pysqlite:///{(tmp_path / 'health.sqlite').as_posix()}")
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
    return TestClient(create_app(session_factory=sessionmaker(bind=engine))), engine


class _ProbeFailure(Exception):
    """Stands in for a driver error whose message carries connection detail."""


def _failing_factory() -> NoReturn:
    raise _ProbeFailure("connection detail marker") from OSError("cause marker")


# Every attribute a record has before anyone adds fields; formatting adds these two.
_STANDARD_RECORD_ATTRIBUTES = set(vars(logging.makeLogRecord({}))) | {"message", "asctime"}


def _app_warnings(caplog: pytest.LogCaptureFixture) -> list[logging.LogRecord]:
    return [
        record
        for record in caplog.records
        if record.name == "cycling_workshop.app" and record.levelno >= logging.WARNING
    ]


def test_liveness_endpoint_is_available() -> None:
    client = TestClient(create_app())
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness_endpoint_is_available_when_database_is_reachable() -> None:
    engine = create_engine("sqlite+pysqlite:///:memory:")
    factory = sessionmaker(bind=engine)
    client = TestClient(create_app(session_factory=factory))
    response = client.get("/health/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "ready"
    engine.dispose()


def test_request_id_is_generated_and_returned() -> None:
    client = TestClient(create_app())
    response = client.get("/health/live")
    request_id = response.headers["X-Request-ID"]
    assert request_id
    assert len(request_id) >= 16


def test_request_id_is_preserved_when_client_supplies_one() -> None:
    client = TestClient(create_app())
    response = client.get("/health/live", headers={"X-Request-ID": "req-test-123"})
    assert response.headers["X-Request-ID"] == "req-test-123"


def test_readiness_is_unavailable_without_a_database_session_factory() -> None:
    client = TestClient(create_app())
    response = client.get("/health/ready")
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable"}


@pytest.mark.parametrize(
    "revisions",
    [
        pytest.param(None, id="sqlite-surrogate-without-version-table"),
        pytest.param([MINIMUM_SCHEMA_REVISION], id="at-the-minimum"),
        pytest.param(["9999"], id="newer-schema"),
    ],
)
def test_readiness_is_available_when_the_schema_can_serve_this_build(
    tmp_path: Path, revisions: list[str] | None
) -> None:
    client, engine = _client_with_schema(tmp_path, revisions)
    response = client.get("/health/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "ready"
    engine.dispose()


@pytest.mark.parametrize(
    ("revisions", "reason"),
    [
        pytest.param([], "schema_revision_missing", id="empty-version-table"),
        pytest.param(["0004"], "schema_behind", id="behind"),
        pytest.param(["abcd"], "schema_revision_unrecognized", id="unrecognized"),
        pytest.param([MINIMUM_SCHEMA_REVISION, "0004"], "schema_behind", id="any-row-behind"),
    ],
)
def test_readiness_is_unavailable_when_the_schema_cannot_serve_this_build(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    revisions: list[str],
    reason: str,
) -> None:
    # Earlier in-process Alembic migrations disable existing application loggers.
    monkeypatch.setattr(logging.getLogger("cycling_workshop.app"), "disabled", False)
    client, engine = _client_with_schema(tmp_path, revisions)
    with caplog.at_level(logging.WARNING):
        response = client.get("/health/ready")
    assert response.status_code == 503
    # The public contract stays the same; the reason goes to the log only.
    assert response.json() == {"status": "unavailable"}
    assert any(reason in record.getMessage() for record in caplog.records)
    engine.dispose()


def test_readiness_log_names_the_revision_found_and_the_minimum(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    # The runbook tells the operator that the log says what was found.
    monkeypatch.setattr(logging.getLogger("cycling_workshop.app"), "disabled", False)
    client, engine = _client_with_schema(tmp_path, ["0004"])
    with caplog.at_level(logging.WARNING):
        response = client.get("/health/ready")
    engine.dispose()
    assert response.status_code == 503
    # The refusal is the single record: the probe ran, so no "could not run" record follows it.
    records = _app_warnings(caplog)
    assert len(records) == 1
    assert records[0].levelno == logging.WARNING
    assert "schema_behind" in records[0].getMessage()
    assert "found 0004" in records[0].getMessage()
    assert f"at least {MINIMUM_SCHEMA_REVISION}" in records[0].getMessage()


def test_readiness_is_unavailable_when_the_version_table_cannot_be_read(tmp_path: Path) -> None:
    # A version table that exists but cannot be read must not be reported as ready.
    engine = create_engine(f"sqlite+pysqlite:///{(tmp_path / 'health.sqlite').as_posix()}")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE alembic_version (revision_id VARCHAR(32) NOT NULL)"))
    client = TestClient(create_app(session_factory=sessionmaker(bind=engine)))
    response = client.get("/health/ready")
    engine.dispose()
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable"}


@pytest.mark.parametrize(
    ("failure", "class_name", "detail"),
    [
        pytest.param("unreadable-version-table", "OperationalError", "no such column", id="table"),
        pytest.param("unopenable-database", "OperationalError", "unable to open", id="database"),
        pytest.param("other-exception", "_ProbeFailure", "connection detail marker", id="other"),
    ],
)
def test_readiness_logs_the_exception_class_when_the_probe_cannot_run(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    failure: str,
    class_name: str,
    detail: str,
) -> None:
    # Earlier in-process Alembic migrations disable existing application loggers.
    monkeypatch.setattr(logging.getLogger("cycling_workshop.app"), "disabled", False)
    engine: Engine | None = None
    if failure == "unreadable-version-table":
        engine = create_engine(f"sqlite+pysqlite:///{(tmp_path / 'health.sqlite').as_posix()}")
        with engine.begin() as connection:
            connection.execute(
                text("CREATE TABLE alembic_version (revision_id VARCHAR(32) NOT NULL)")
            )
        factory = sessionmaker(bind=engine)
    elif failure == "unopenable-database":
        missing = (tmp_path / "missing" / "health.sqlite").as_posix()
        engine = create_engine(f"sqlite+pysqlite:///{missing}")
        factory = sessionmaker(bind=engine)
    else:
        factory = _failing_factory
    client = TestClient(create_app(session_factory=factory))  # type: ignore[arg-type]

    with caplog.at_level(logging.WARNING):
        response = client.get("/health/ready")

    if engine is not None:
        engine.dispose()
    assert response.status_code == 503
    # The public contract stays the same; the operator's log names the class and nothing else.
    assert response.json() == {"status": "unavailable"}
    records = _app_warnings(caplog)
    assert [record.getMessage() for record in records] == [f"readiness failed: {class_name}"]
    assert records[0].levelno == logging.WARNING
    assert records[0].exc_info is None
    assert records[0].stack_info is None
    # Only the standard attributes: an extra field could carry the driver message or its cause.
    assert set(vars(records[0])) <= _STANDARD_RECORD_ATTRIBUTES
    assert detail not in caplog.text


@pytest.mark.parametrize(
    "revisions",
    [
        pytest.param(None, id="sqlite-surrogate-without-version-table"),
        pytest.param([MINIMUM_SCHEMA_REVISION], id="at-the-minimum"),
        pytest.param(["9999"], id="newer-schema"),
    ],
)
def test_readiness_logs_nothing_when_the_schema_can_serve_this_build(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    revisions: list[str] | None,
) -> None:
    monkeypatch.setattr(logging.getLogger("cycling_workshop.app"), "disabled", False)
    client, engine = _client_with_schema(tmp_path, revisions)
    with caplog.at_level(logging.WARNING):
        response = client.get("/health/ready")
    engine.dispose()
    assert response.status_code == 200
    assert _app_warnings(caplog) == []


def test_readiness_logs_nothing_without_a_database_session_factory(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    # An app built without a session factory (tests and tools) has no probe to fail.
    monkeypatch.setattr(logging.getLogger("cycling_workshop.app"), "disabled", False)
    client = TestClient(create_app())
    with caplog.at_level(logging.WARNING):
        response = client.get("/health/ready")
    assert response.status_code == 503
    assert _app_warnings(caplog) == []
