"""Real synthetic PostgreSQL/filesystem/API drill. Explicitly skipped without PG18.

This test owns only UUID-named disposable databases through the established fixture.
It never changes the configured test database or an operator installation.
"""

from __future__ import annotations

import base64
import hashlib
import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from cycling_workshop.app import create_app
from cycling_workshop.identity.models import UserRecord
from cycling_workshop.identity.security import PasswordService
from cycling_workshop.settings import Settings
from cycling_workshop.shared.ids import new_id
from cycling_workshop.tenancy.models import LocationRecord, OrganizationRecord
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from test_backup_postgres_integration import disposable_databases as disposable_databases
from test_branding_bundle import OLDER_SCHEMA_REFUSAL, synthetic_png

from scripts.database import backup_postgres as postgres
from scripts.database import branding_bundle as branding

ROOT = Path(__file__).resolve().parents[2]
SECRET = "synthetic-branding-restore-test-signing-key-no-real-account"
PASSWORD = "synthetic recovery password for test only"


def login(client: TestClient, organization: str) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/login",
        json={"organization_id": organization, "username": "fixture", "password": PASSWORD},
    )
    assert response.status_code == 200, response.text
    return {
        "Authorization": f"Bearer {response.json()['access_token']}",
        "X-OCWP-Write-Protocol": "1",
    }


COLORS = {"primary": "#123ABC", "secondary": "#234ABC", "highlight": "#345ABC", "trim": "#456ABC"}
LATER_COLORS = {**COLORS, "secondary": "#ABCDEF"}


def put(
    client: TestClient,
    headers: dict[str, str],
    location: str,
    data: bytes,
    *,
    version: int = 0,
    custom: dict[str, str] | None = None,
) -> dict[str, Any]:
    profile = {
        "expected_version": version,
        "display_name": f"Synthetic brand {location} {version}",
        "palette_id": "jade",
        "logo_png_base64": base64.b64encode(data).decode("ascii"),
    }
    response = client.put(
        f"/api/v{2 if custom else 1}/locations/{location}/branding",
        headers=headers,
        json={"schema_version": 2, "profile": profile, "custom_palette": custom}
        if custom
        else profile,
    )
    assert response.status_code == 200, response.text
    if custom:
        assert response.json()["custom_palette"] == custom
        return response.json()["profile"]
    return response.json()


@pytest.mark.parametrize("legacy_source", [False, True])
def test_real_snapshot_assets_corrupt_latest_earlier_restore_and_authenticated_bytes(
    disposable_databases: tuple[str, str],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    legacy_source: bool,
) -> None:
    source_url, target_url = disposable_databases
    config = Config(str(ROOT / "services/platform/alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "services/platform/migrations"))
    config.set_main_option("prepend_sys_path", str(ROOT / "services/platform/src"))
    config.set_main_option("sqlalchemy.url", source_url.replace("%", "%%"))
    monkeypatch.setenv("OCWP_DATABASE_URL", source_url)
    command.upgrade(config, "head")
    source, target = create_engine(source_url), create_engine(target_url)
    source_assets, restored_assets = tmp_path / "source-assets", tmp_path / "restored-assets"
    source_factory = sessionmaker(source, expire_on_commit=False)
    source_settings = Settings(
        environment="test",
        database_url=source_url,
        auth_secret=SECRET,
        cutover_enabled=True,
        branding_asset_root=str(source_assets),
    )
    password_hash = PasswordService().hash(PASSWORD)
    try:
        with source_factory.begin() as session:
            for org in ("recovery-a", "recovery-b"):
                session.add(
                    OrganizationRecord(
                        id=org,
                        name=org,
                        minimum_write_protocol=0 if legacy_source and org == "recovery-a" else 1,
                    )
                )
            if legacy_source:
                session.add(
                    OrganizationRecord(
                        id="recovery-c", name="No-brand legacy tenant", minimum_write_protocol=0
                    )
                )
            session.flush()
            for org, locations in (("recovery-a", ("a1", "a2")), ("recovery-b", ("b1",))):
                for location in locations:
                    session.add(LocationRecord(id=location, organization_id=org, name=location))
                session.add(
                    UserRecord(
                        id=f"{org}-user",
                        organization_id=org,
                        location_id=None,
                        username="fixture",
                        display_name="Synthetic recovery actor",
                        password_hash=password_hash,
                        is_active=True,
                        capabilities=[
                            "branding.read",
                            "branding.write",
                            "customers.read",
                            "customers.write",
                            "sync.pull",
                        ],
                    )
                )
        with TestClient(create_app(source_settings, session_factory=source_factory)) as client:
            old_headers = {org: login(client, org) for org in ("recovery-a", "recovery-b")}
            legacy_token = None
            if legacy_source:
                current = client.app.state.session_tokens.decode(
                    old_headers["recovery-a"]["Authorization"].split(" ", 1)[1]
                )
                legacy_token = client.app.state.session_tokens.issue(
                    replace(current, dataset_incarnation=None)
                )
                assert (
                    client.get(
                        "/api/v1/auth/me", headers={"Authorization": f"Bearer {legacy_token}"}
                    ).status_code
                    == 200
                )
            expected = {
                "a1": put(client, old_headers["recovery-a"], "a1", synthetic_png(), custom=COLORS),
                "a2": put(client, old_headers["recovery-a"], "a2", synthetic_png(b"\xff\0\0\xff")),
                "b1": put(client, old_headers["recovery-b"], "b1", synthetic_png(b"\0\xff\0\xff")),
            }
            context = client.get(
                "/api/v1/auth/context?selected_location_id=a1", headers=old_headers["recovery-a"]
            )
            assert context.status_code == 200
            baseline = client.post(
                "/api/v1/sync/baselines/start",
                headers=old_headers["recovery-a"],
                json={
                    "protocol": 1,
                    "selected_location_id": "a1",
                    "authorization_epoch": context.json()["authorization_epoch"],
                    "request_id": new_id(),
                },
            )
            assert baseline.status_code == 200, baseline.text
            continuation = baseline.json()["continuation"]
            advanced = False

            def concurrent_writer(command: list[str], *, env: dict[str, str]) -> None:
                nonlocal advanced
                if command[0] == "pg_dump":
                    # The observer has already captured v1 in the SAME exported snapshot.
                    # Commit a real new authenticated v2 while that snapshot remains open.
                    changed = put(
                        client,
                        old_headers["recovery-a"],
                        "a1",
                        synthetic_png(b"\0\0\xff\xff"),
                        version=1,
                        custom=LATER_COLORS,
                    )
                    assert changed["version"] == 2
                    assert changed["logo"]["sha256"] != expected["a1"]["logo"]["sha256"]
                    advanced = True
                postgres._run(command, env=env)

            earlier = branding.create_branding_bundle(
                source_url, tmp_path / "earlier", asset_root=source_assets, runner=concurrent_writer
            )
            assert advanced
            earlier_manifest = branding.verify_branding_bundle(earlier)["manifest"]
            assert {p["location_id"]: p["logo_sha256"] for p in earlier_manifest["profiles"]} == {
                location: profile["logo"]["sha256"] for location, profile in expected.items()
            }
            assert {
                p["location_id"]: p["custom_palette"] for p in earlier_manifest["profiles"]
            } == {"a1": COLORS, "a2": None, "b1": None}
            latest = branding.create_branding_bundle(
                source_url, tmp_path / "latest", asset_root=source_assets
            )
            latest_manifest = branding.verify_branding_bundle(latest)["manifest"]
            damaged = next(row for row in latest_manifest["profiles"] if row["location_id"] == "a1")
            assert damaged["custom_palette"] == LATER_COLORS
            namespace = hashlib.sha256(damaged["organization_id"].encode()).hexdigest()
            damaged_path = latest / "assets" / namespace / damaged["logo_key"]
            damaged_path.write_bytes(b"synthetic corrupt latest image")
            with pytest.raises(postgres.BackupError, match="integrity"):
                branding.restore_branding_bundle(
                    latest, target_url, asset_root=restored_assets, confirm_empty_target=True
                )
            assert not restored_assets.exists()
            with target.connect() as connection:
                assert (
                    connection.execute(
                        text("SELECT to_regclass('public.organizations')")
                    ).scalar_one()
                    is None
                )
            # Close the probe pool before the fresh-target no-other-clients preflight.
            target.dispose()
            if legacy_source:
                with pytest.raises(postgres.BackupError, match="floor-1"):
                    branding.restore_branding_bundle(
                        earlier, target_url, asset_root=restored_assets, confirm_empty_target=True
                    )
                assert not restored_assets.exists()
            result = branding.restore_branding_bundle(
                earlier,
                target_url,
                asset_root=restored_assets,
                confirm_empty_target=True,
                confirm_legacy_cutover=tuple(
                    branding._legacy_pairs(earlier_manifest["organizations"])
                )
                if legacy_source
                else (),
                confirm_legacy_prerequisites=legacy_source,
            )
            assert result["status"] == (
                "branding_restore_checked_with_explicit_legacy_cutover"
                if legacy_source
                else "branding_restore_checked"
            )
            assert result["profiles_checked"] == result["asset_references_checked"] == 3
            assert result["incarnations_rotated"] == (3 if legacy_source else 2)
            assert result["legacy_organizations_activated"] == (2 if legacy_source else 0)
            assert result["application_smoke_tested"] is False
            assert result["elapsed_seconds"] > 0
            target_settings = Settings(
                environment="test",
                database_url=target_url,
                auth_secret=SECRET,
                cutover_enabled=True,
                branding_asset_root=str(restored_assets),
            )
            with TestClient(
                create_app(
                    target_settings, session_factory=sessionmaker(target, expire_on_commit=False)
                )
            ) as restored_client:
                for headers in old_headers.values():
                    refused = restored_client.get("/api/v1/auth/me", headers=headers)
                    assert refused.status_code == 401, refused.text
                if legacy_token is not None:
                    assert (
                        restored_client.get(
                            "/api/v1/auth/me", headers={"Authorization": f"Bearer {legacy_token}"}
                        ).status_code
                        == 401
                    )
                fresh = {org: login(restored_client, org) for org in old_headers}
                old_client = restored_client.post(
                    "/api/v1/customers",
                    headers={"Authorization": fresh["recovery-a"]["Authorization"]},
                    json={
                        "customer_id": new_id(),
                        "display_name": "Never created",
                        "location_id": "a1",
                    },
                )
                assert old_client.status_code == 409
                assert old_client.json()["error"]["code"] == "client_upgrade_required"
                proofs = []
                for location, original in expected.items():
                    org = "recovery-b" if location == "b1" else "recovery-a"
                    response = restored_client.get(
                        f"/api/v1/locations/{location}/branding", headers=fresh[org]
                    )
                    assert response.status_code == 200, response.text
                    actual = response.json()
                    versioned = restored_client.get(
                        f"/api/v2/locations/{location}/branding", headers=fresh[org]
                    )
                    assert versioned.status_code == 200
                    assert versioned.json() == {
                        "schema_version": 2,
                        "profile": actual,
                        "custom_palette": COLORS if location == "a1" else None,
                    }
                    assert actual["logo_state"] == "available"
                    assert actual["dataset_incarnation"] != original["dataset_incarnation"]
                    assert {k: v for k, v in actual.items() if k != "dataset_incarnation"} == {
                        k: v for k, v in original.items() if k != "dataset_incarnation"
                    }
                    actual_bytes = base64.b64decode(actual["logo"]["png_base64"], validate=True)
                    expected_bytes = base64.b64decode(original["logo"]["png_base64"], validate=True)
                    assert actual_bytes == expected_bytes
                    assert hashlib.sha256(actual_bytes).hexdigest() == original["logo"]["sha256"]
                    proofs.append(
                        {
                            "location_id": location,
                            "expected_sha256": original["logo"]["sha256"],
                            "actual_sha256": hashlib.sha256(actual_bytes).hexdigest(),
                        }
                    )
                assert (
                    restored_client.get(
                        "/api/v1/locations/b1/branding", headers=fresh["recovery-a"]
                    ).status_code
                    == 403
                )
                stale_checkpoint = restored_client.post(
                    "/api/v1/sync/baselines/page",
                    headers=fresh["recovery-a"],
                    json={"protocol": 1, "continuation": continuation},
                )
                assert stale_checkpoint.status_code == 409, stale_checkpoint.text
                assert stale_checkpoint.json()["error"]["code"] == "context_changed"
                # Artifact contains only synthetic IDs/hashes/timing, never tokens/passwords/PNGs.
                (tmp_path / "branding-recovery-evidence.json").write_text(
                    json.dumps(
                        {
                            **result,
                            "authenticated_profile_smoke_tested": True,
                            "stale_sessions_and_checkpoint_refused": True,
                            "profiles": proofs,
                        },
                        sort_keys=True,
                        indent=2,
                    )
                )
    finally:
        source.dispose()
        target.dispose()


def migrate_source(source_url: str, revision: str, monkeypatch: pytest.MonkeyPatch) -> None:
    config = Config(str(ROOT / "services/platform/alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "services/platform/migrations"))
    config.set_main_option("prepend_sys_path", str(ROOT / "services/platform/src"))
    config.set_main_option("sqlalchemy.url", source_url.replace("%", "%%"))
    monkeypatch.setenv("OCWP_DATABASE_URL", source_url)
    command.upgrade(config, revision)


def recorded_revisions(database_url: str) -> list[str]:
    engine = create_engine(database_url)
    try:
        with engine.connect() as connection:
            return list(
                connection.execute(text("SELECT version_num FROM alembic_version")).scalars()
            )
    finally:
        engine.dispose()


def test_backup_of_a_schema_behind_this_release_is_refused_and_leaves_nothing(
    disposable_databases: tuple[str, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The 0004 case seen under Compose: refuse first, so the same path works once migrated."""
    source_url, _target_url = disposable_databases
    root, assets = tmp_path / "backups", tmp_path / "assets"
    root.mkdir(mode=0o700)
    migrate_source(source_url, "0004", monkeypatch)
    with pytest.raises(postgres.BackupError) as refused:
        branding.create_branding_bundle(source_url, root / "generation", asset_root=assets)
    assert str(refused.value) == OLDER_SCHEMA_REFUSAL
    assert list(root.iterdir()) == []
    assert recorded_revisions(source_url) == ["0004"]
    migrate_source(source_url, "head", monkeypatch)
    created = branding.create_branding_bundle(source_url, root / "generation", asset_root=assets)
    assert created == root / "generation"
    assert branding.verify_branding_bundle(created)["status"] == (
        "branding_integrity_checked_not_restored"
    )


def test_cli_backup_of_a_schema_behind_this_release_exits_one_with_the_exact_message(
    disposable_databases: tuple[str, str],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    source_url, _target_url = disposable_databases
    root = tmp_path / "backups"
    root.mkdir(mode=0o700)
    migrate_source(source_url, "0004", monkeypatch)
    capsys.readouterr()  # Discard migration logging so only the CLI's own output is compared.
    status = branding.main(
        ["backup", str(root / "generation"), "--asset-root", str(tmp_path / "assets")]
    )
    captured = capsys.readouterr()
    assert status == 1
    assert captured.out == ""
    assert captured.err == OLDER_SCHEMA_REFUSAL + "\n"
    assert list(root.iterdir()) == []


def test_backup_of_a_database_without_a_version_table_is_refused_and_leaves_nothing(
    disposable_databases: tuple[str, str], tmp_path: Path
) -> None:
    source_url, _target_url = disposable_databases  # Created empty: it was never migrated.
    root = tmp_path / "backups"
    root.mkdir(mode=0o700)
    with pytest.raises(postgres.BackupError) as refused:
        branding.create_branding_bundle(
            source_url, root / "generation", asset_root=tmp_path / "assets"
        )
    assert str(refused.value) == OLDER_SCHEMA_REFUSAL
    assert list(root.iterdir()) == []
