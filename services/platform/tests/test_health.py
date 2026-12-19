import logging
from pathlib import Path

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
    assert any(
        record.levelno == logging.WARNING
        and "schema_behind" in record.getMessage()
        and "found 0004" in record.getMessage()
        and f"at least {MINIMUM_SCHEMA_REVISION}" in record.getMessage()
        for record in caplog.records
    )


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
