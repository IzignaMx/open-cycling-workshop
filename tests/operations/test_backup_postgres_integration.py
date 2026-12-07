"""Real restore drill, only against explicitly configured disposable PostgreSQL."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL, make_url

from scripts.database.backup_postgres import (
    BackupError,
    _libpq_env,
    create_backup_bundle,
    restore_backup_bundle,
    verify_backup_bundle,
)

ROOT = Path(__file__).resolve().parents[2]


def _safe_test_database_url(configured: str) -> URL:
    url = make_url(configured)
    if url.drivername not in {"postgresql", "postgresql+psycopg", "postgres"}:
        raise ValueError("restore drill requires a PostgreSQL URL")
    if not url.database or not url.database.endswith(("_test", "_e2e")):
        raise ValueError("restore drill requires an explicitly named _test or _e2e database")
    if url.query:
        raise ValueError("restore drill disallows URL query overrides")
    if url.host not in {"localhost", "127.0.0.1", "::1"}:
        raise ValueError("restore drill requires an explicit loopback test host")
    _libpq_env(configured)  # Prevent ambient libpq host/service overrides in the fixture too.
    return url.set(drivername="postgresql+psycopg")


@pytest.mark.parametrize(
    "url",
    [
        "postgresql://user@127.0.0.1/production",
        "postgresql://user@127.0.0.1/db_test?dbname=production",
        "postgresql://user@127.0.0.1/db_test?host=elsewhere",
        "postgresql://user@127.0.0.1/db_test?service=remote",
        "postgresql://user@elsewhere/db_test",
        "postgresql://user/db_test",
    ],
)
def test_restore_fixture_rejects_unsafe_connection_targets(url: str) -> None:
    with pytest.raises(ValueError):
        _safe_test_database_url(url)


@pytest.fixture
def disposable_databases(monkeypatch: pytest.MonkeyPatch) -> Iterator[tuple[str, str]]:
    configured = os.getenv("OCWP_TEST_DATABASE_URL")
    if not configured:
        pytest.skip("PostgreSQL restore drill needs OCWP_TEST_DATABASE_URL")
    url = _safe_test_database_url(configured)
    for executable in ("pg_dump", "pg_restore"):
        if not shutil.which(executable):
            pytest.skip(f"PostgreSQL restore drill needs {executable} 18 on PATH")
        version = subprocess.run(
            [executable, "--version"], check=True, capture_output=True, text=True
        ).stdout
        if "(PostgreSQL) 18." not in version:
            pytest.skip("PostgreSQL restore drill needs matching major-18 clients on PATH")
    # Alembic env honors these; pin the generated source explicitly below instead.
    monkeypatch.delenv("OCWP_DATABASE_URL", raising=False)
    monkeypatch.delenv("OCWP_DATABASE_URL_FILE", raising=False)
    monkeypatch.delenv("OCWP_E2E_DATABASE_URL", raising=False)
    suffix = uuid.uuid4().hex
    names = (f"ocwp_backup_source_{suffix}_test", f"ocwp_backup_target_{suffix}_test")
    admin = create_engine(url, isolation_level="AUTOCOMMIT", hide_parameters=True)
    created: list[str] = []
    try:
        with admin.connect() as connection:
            for name in names:
                # Names are internal hex UUIDs, never accepted from input or a manifest.
                connection.exec_driver_sql(f'CREATE DATABASE "{name}" TEMPLATE template0')
                created.append(name)
        yield tuple(url.set(database=name).render_as_string(hide_password=False) for name in names)
    finally:
        with admin.connect() as connection:
            for name in created:
                connection.exec_driver_sql(f'DROP DATABASE "{name}" WITH (FORCE)')
        admin.dispose()


def test_real_database_only_restore_drill(
    disposable_databases: tuple[str, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_url, target_url = disposable_databases
    config = Config(str(ROOT / "services/platform/alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "services/platform/migrations"))
    config.set_main_option("prepend_sys_path", str(ROOT / "services/platform/src"))
    config.set_main_option("sqlalchemy.url", source_url.replace("%", "%%"))
    monkeypatch.setenv("OCWP_DATABASE_URL", source_url)
    command.upgrade(config, "head")
    source = create_engine(source_url)
    target = create_engine(target_url)
    try:
        with source.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO organizations (id,name,dataset_incarnation) "
                    "VALUES (:id,:name,:incarnation)"
                ),
                {
                    "id": "synthetic-org",
                    "name": "Restore drill workshop",
                    "incarnation": "00000000-0000-4000-8000-000000000001",
                },
            )
            # Identifier quoting is deliberate: count checks must not treat : as a bind.
            connection.exec_driver_sql('CREATE TABLE public.":odd""table" (value text)')
            connection.exec_driver_sql('INSERT INTO public.":odd""table" VALUES (\'synthetic\')')
        bundle = create_backup_bundle(source_url, tmp_path / "generation")
        assert verify_backup_bundle(bundle)["status"] == "integrity_checked_not_restored"
        result = restore_backup_bundle(bundle, target_url, confirm_empty_target=True)
        assert result["status"] == "database_restore_checked"
        assert result["application_smoke_tested"] is False
        manifest = json.loads((bundle / "manifest.json").read_text())
        assert result["tables_checked"] == len(manifest["database"]["tables"])
        with target.connect() as connection:
            assert connection.execute(text("SELECT name FROM organizations")).scalar_one() == (
                "Restore drill workshop"
            )
            assert (
                connection.execute(
                    text("SELECT dataset_incarnation FROM organizations")
                ).scalar_one()
                == "00000000-0000-4000-8000-000000000001"
            )
        target.dispose()
        with pytest.raises(BackupError, match="not empty"):
            restore_backup_bundle(bundle, target_url, confirm_empty_target=True)
        # Neither retry refusal nor verification mutates the successful restored data.
        with target.connect() as connection:
            assert connection.execute(text("SELECT count(*) FROM organizations")).scalar_one() == 1
    finally:
        source.dispose()
        target.dispose()


SECRET = "synthetic-restore-smoke-signing-key-no-real-account"
PASSWORD = "synthetic restore smoke password for test only"
INCARNATION = "00000000-0000-4000-8000-000000000001"
SMOKE_ORG = "smoke-org"
OTHER_ORG = "smoke-other"
SMOKE_PRODUCT = "smoke-product"


def _login(client: TestClient, organization: str) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/login",
        json={"organization_id": organization, "username": "fixture", "password": PASSWORD},
    )
    assert response.status_code == 200, response.text
    return {
        "Authorization": f"Bearer {response.json()['access_token']}",
        "X-OCWP-Write-Protocol": "1",
    }


def test_real_database_restore_drill_with_application_smoke(
    disposable_databases: tuple[str, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Restore a seeded database, rotate the incarnation, then boot the real app on it.

    The database-only drill above proves SQL restore; this adds the missing
    application smoke: authenticated reads of restored data, refusal of
    pre-restore sessions and checkpoints, and cross-workshop isolation. It is
    still not a deployment, browser, blob or operator-procedure drill.
    """
    from cycling_workshop.api.errors import ApiError
    from cycling_workshop.app import create_app
    from cycling_workshop.identity.cutover_cli import recover_cutover
    from cycling_workshop.identity.models import UserRecord
    from cycling_workshop.identity.security import PasswordService
    from cycling_workshop.inventory.models import ProductRecord
    from cycling_workshop.settings import Settings
    from cycling_workshop.shared.ids import new_id
    from cycling_workshop.tenancy.models import LocationRecord, OrganizationRecord
    from fastapi.testclient import TestClient
    from sqlalchemy.orm import sessionmaker

    now = datetime.now(UTC)

    source_url, target_url = disposable_databases
    config = Config(str(ROOT / "services/platform/alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "services/platform/migrations"))
    config.set_main_option("prepend_sys_path", str(ROOT / "services/platform/src"))
    config.set_main_option("sqlalchemy.url", source_url.replace("%", "%%"))
    monkeypatch.setenv("OCWP_DATABASE_URL", source_url)
    command.upgrade(config, "head")
    source = create_engine(source_url)
    source_factory = sessionmaker(source, expire_on_commit=False)
    password_hash = PasswordService().hash(PASSWORD)
    try:
        with source_factory.begin() as session:
            for org in (SMOKE_ORG, OTHER_ORG):
                session.add(
                    OrganizationRecord(
                        id=org,
                        name=org,
                        minimum_write_protocol=1,
                        dataset_incarnation=INCARNATION if org == SMOKE_ORG else None,
                    )
                )
            session.flush()
            session.add(LocationRecord(id="smoke-loc", organization_id=SMOKE_ORG, name="Sucursal"))
            session.flush()  # Product has a composite FK to the location and organization.
            for org in (SMOKE_ORG, OTHER_ORG):
                session.add(
                    UserRecord(
                        id=f"{org}-user",
                        organization_id=org,
                        location_id=None,
                        username="fixture",
                        display_name="Synthetic restore smoke actor",
                        password_hash=password_hash,
                        is_active=True,
                        capabilities=["inventory.read", "sync.pull"],
                    )
                )
            session.add(
                ProductRecord(
                    id=SMOKE_PRODUCT,
                    organization_id=SMOKE_ORG,
                    location_id="smoke-loc",
                    sku="SMOKE-1",
                    name="Refacción restaurada",
                    unit="pieza",
                    created_at=now,
                    updated_at=now,
                    version=1,
                )
            )
        source_settings = Settings(
            environment="test", database_url=source_url, auth_secret=SECRET, cutover_enabled=True
        )
        with TestClient(create_app(source_settings, session_factory=source_factory)) as client:
            old_headers = _login(client, SMOKE_ORG)
            context = client.get(
                "/api/v1/auth/context?selected_location_id=smoke-loc", headers=old_headers
            )
            assert context.status_code == 200, context.text
            baseline = client.post(
                "/api/v1/sync/baselines/start",
                headers=old_headers,
                json={
                    "protocol": 1,
                    "selected_location_id": "smoke-loc",
                    "authorization_epoch": context.json()["authorization_epoch"],
                    "request_id": new_id(),
                },
            )
            assert baseline.status_code == 200, baseline.text
            continuation = baseline.json()["continuation"]
            # Prove this exact continuation can produce and replay a page before
            # backup; a later refusal is not meaningful without this control.
            before_page = client.post(
                "/api/v1/sync/baselines/page",
                headers=old_headers,
                json={"protocol": 1, "continuation": continuation},
            )
            assert before_page.status_code == 200, before_page.text
            assert isinstance(before_page.json()["records"], list)
            replay = client.post(
                "/api/v1/sync/baselines/page",
                headers=old_headers,
                json={"protocol": 1, "continuation": continuation},
            )
            assert replay.status_code == 200, replay.text
            assert replay.content == before_page.content

        bundle = create_backup_bundle(source_url, tmp_path / "smoke-generation")
        assert verify_backup_bundle(bundle)["status"] == "integrity_checked_not_restored"
        result = restore_backup_bundle(bundle, target_url, confirm_empty_target=True)
        assert result["status"] == "database_restore_checked"
        assert result["application_smoke_tested"] is False

        # Post-restore recovery rotation runs before any application client opens.
        target_settings = Settings(
            environment="test", database_url=target_url, auth_secret=SECRET, cutover_enabled=True
        )
        recovered = recover_cutover(
            target_settings, organization_id=SMOKE_ORG, expected_incarnation=INCARNATION
        )
        assert recovered["changed"] is True
        new_incarnation = str(recovered["dataset_incarnation"])
        assert new_incarnation != INCARNATION
        with pytest.raises(ApiError) as refused:
            recover_cutover(
                target_settings, organization_id=SMOKE_ORG, expected_incarnation=INCARNATION
            )
        assert refused.value.status_code == 409

        target = create_engine(target_url)
        try:
            with TestClient(
                create_app(
                    target_settings, session_factory=sessionmaker(target, expire_on_commit=False)
                )
            ) as restored:
                assert restored.get("/health/ready").status_code == 200
                # A pre-restore session is refused; a fresh login works and carries
                # the recovered incarnation.
                assert restored.get("/api/v1/auth/me", headers=old_headers).status_code == 401
                fresh = _login(restored, SMOKE_ORG)
                principal = restored.app.state.session_tokens.decode(
                    fresh["Authorization"].split(" ", 1)[1]
                )
                assert principal.dataset_incarnation == new_incarnation
                # The pre-restore baseline checkpoint is refused after recovery.
                stale = restored.post(
                    "/api/v1/sync/baselines/page",
                    headers=fresh,
                    json={"protocol": 1, "continuation": continuation},
                )
                assert stale.status_code == 409, stale.text
                assert stale.json()["error"]["code"] == "context_changed"
                # A fresh baseline starts on the restored database.
                fresh_context = restored.get(
                    "/api/v1/auth/context?selected_location_id=smoke-loc", headers=fresh
                )
                assert fresh_context.status_code == 200, fresh_context.text
                fresh_baseline = restored.post(
                    "/api/v1/sync/baselines/start",
                    headers=fresh,
                    json={
                        "protocol": 1,
                        "selected_location_id": "smoke-loc",
                        "authorization_epoch": fresh_context.json()["authorization_epoch"],
                        "request_id": new_id(),
                    },
                )
                assert fresh_baseline.status_code == 200, fresh_baseline.text
                fresh_page = restored.post(
                    "/api/v1/sync/baselines/page",
                    headers=fresh,
                    json={"protocol": 1, "continuation": fresh_baseline.json()["continuation"]},
                )
                assert fresh_page.status_code == 200, fresh_page.text
                assert isinstance(fresh_page.json()["records"], list)
                # Authenticated read returns exactly the restored domain datum.
                products = restored.get(
                    "/api/v1/inventory/products?location_id=smoke-loc", headers=fresh
                )
                assert products.status_code == 200, products.text
                restored_product = next(row for row in products.json() if row["sku"] == "SMOKE-1")
                assert restored_product["name"] == "Refacción restaurada"
                assert restored_product["product_id"] == SMOKE_PRODUCT
                # Confirm the owner can use the exact endpoint before comparing
                # a foreign organization's response with a nonexistent product.
                stock_path = f"/api/v1/inventory/products/{SMOKE_PRODUCT}/stock"
                owned_stock = restored.get(stock_path, headers=fresh)
                assert owned_stock.status_code == 200, owned_stock.text
                other = _login(restored, OTHER_ORG)
                foreign = restored.get(stock_path, headers=other)
                missing = restored.get(
                    "/api/v1/inventory/products/missing-product/stock", headers=other
                )
                assert foreign.status_code == missing.status_code == 404
                assert foreign.json()["error"]["code"] == missing.json()["error"]["code"]
        finally:
            target.dispose()
    finally:
        source.dispose()
