"""Shared product identity API (R03-T001): organization-wide products, identity
metadata, versioned edit/archive and the ledger boundary. SQLite in-memory is the
functional surrogate; PostgreSQL races are proven by the inventory PostgreSQL suite.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import pytest
from cycling_workshop.app import create_app
from cycling_workshop.db.base import Base
from cycling_workshop.identity.domain import Principal
from cycling_workshop.identity.models import UserRecord
from cycling_workshop.inventory.models import InventoryMovementRecord, ProductRecord
from cycling_workshop.settings import Settings
from cycling_workshop.shared.ids import new_id
from cycling_workshop.tenancy.models import LocationRecord, OrganizationRecord
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

NOW = datetime(2026, 10, 13, tzinfo=UTC)
PRODUCTS = "/api/v1/inventory/products"
MOVEMENTS = "/api/v1/inventory/movements"


def _id(number: int) -> str:
    return f"00000000-0000-7000-8000-{number:012x}"


PRODUCT = _id(1001)
FOREIGN_PRODUCT = _id(1004)
VALID_EAN13 = "7501234567893"
VALID_EAN8 = "96385074"


@pytest.fixture
def api() -> Iterator[tuple[TestClient, TestClient, sessionmaker[Session], Any]]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record) -> None:
        connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as session:
        session.add_all(
            [
                OrganizationRecord(id="org-1", name="Taller"),
                OrganizationRecord(id="org-2", name="Otro"),
            ]
        )
        session.flush()
        session.add_all(
            [
                LocationRecord(id="loc-1", organization_id="org-1", name="Taller 1"),
                LocationRecord(id="loc-2", organization_id="org-1", name="Sucursal"),
                LocationRecord(id="loc-x", organization_id="org-2", name="Ajena"),
            ]
        )
        session.flush()
        for user_id, organization, location, capabilities in [
            ("writer", "org-1", "loc-1", ["inventory.read", "inventory.write"]),
            ("writer-2", "org-1", "loc-2", ["inventory.read", "inventory.write"]),
            ("reader", "org-1", "loc-1", ["inventory.read"]),
        ]:
            session.add(
                UserRecord(
                    id=user_id,
                    organization_id=organization,
                    location_id=location,
                    username=user_id,
                    display_name=user_id,
                    password_hash="unused-in-token-tests",
                    capabilities=capabilities,
                    is_active=True,
                    session_version=1,
                )
            )
        for product_id, organization, location, sku in [
            (PRODUCT, "org-1", "loc-1", "CHAIN-10"),
            (FOREIGN_PRODUCT, "org-2", "loc-x", "CHAIN-10"),
        ]:
            session.add(
                ProductRecord(
                    id=product_id,
                    organization_id=organization,
                    location_id=location,
                    sku=sku,
                    name=f"Refacción {sku}",
                    unit="pieza",
                    created_at=NOW,
                    updated_at=NOW,
                    version=1,
                )
            )
        session.commit()

    def client(user_id: str, capabilities: list[str], location: str = "loc-1") -> TestClient:
        app = create_app(
            settings=Settings(
                environment="test",
                database_url="sqlite+pysqlite:///:memory:",
                log_level="WARNING",
                auth_secret="shared-product-identity-test-secret-long",
            ),
            session_factory=factory,
        )
        token = app.state.session_tokens.issue(
            Principal(
                user_id=user_id,
                organization_id="org-1",
                location_id=location,
                capabilities=frozenset(capabilities),
            )
        )
        test_client = TestClient(app)
        test_client.headers["Authorization"] = f"Bearer {token}"
        return test_client

    yield (
        client("writer", ["inventory.read", "inventory.write"]),
        client("reader", ["inventory.read"]),
        factory,
        client,
    )
    engine.dispose()


def _movements(factory: sessionmaker[Session]) -> int:
    with factory() as session:
        return len(list(session.scalars(select(InventoryMovementRecord))))


def test_create_organization_wide_product_without_location(api) -> None:
    writer, _, _, _ = api
    response = writer.post(PRODUCTS, json={"sku": "oil-4", "name": "Aceite 4T", "unit": "litro"})
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["location_id"] is None
    assert body["organization_id"] == "org-1"
    assert (body["category"], body["brand"], body["ean"], body["attributes"]) == (
        "general",
        None,
        None,
        None,
    )
    assert (body["stock_policy"], body["status"], body["archived_at"]) == (
        "stocked",
        "active",
        None,
    )
    assert body["version"] == 1
    # Holdings are ledger-derived per location (R03-T005); reads and writes are explicit.
    shared = f"{PRODUCTS}/{body['product_id']}"
    assert writer.get(f"{shared}/stock").status_code == 409
    movements = writer.get(f"{shared}/movements")
    assert (
        movements.status_code == 409
        and movements.json()["error"]["code"] == "product_location_required"
    )
    effect = writer.post(
        MOVEMENTS,
        json={
            "movement_id": new_id(),
            "product_id": body["product_id"],
            "kind": "ADJUST",
            "quantity": 1,
        },
    )
    assert (
        effect.status_code == 409 and effect.json()["error"]["code"] == "product_location_required"
    )


def test_create_product_with_identity_metadata_echoes_validated_values(api) -> None:
    writer, _, _, _ = api
    response = writer.post(
        PRODUCTS,
        json={
            "location_id": "loc-1",
            "sku": "tube-700",
            "name": "Cámara 700x25c",
            "unit": "pieza",
            "category": "refaccion",
            "brand": "Continental",
            "ean": VALID_EAN13,
            "stock_policy": "stocked",
            "attributes": {"diameter": "700c", "valve": "presta"},
        },
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert (body["location_id"], body["category"], body["brand"]) == (
        "loc-1",
        "refaccion",
        "Continental",
    )
    assert (body["ean"], body["attributes"]) == (
        VALID_EAN13,
        {"diameter": "700c", "valve": "presta"},
    )


def test_nonstock_service_policy_is_explicit_and_ean8_is_accepted(api) -> None:
    writer, _, _, _ = api
    response = writer.post(
        PRODUCTS,
        json={
            "sku": "labor-brake",
            "name": "Ajuste de frenos",
            "stock_policy": "service",
            "ean": VALID_EAN8,
        },
    )
    assert response.status_code == 201, response.text
    assert (response.json()["stock_policy"], response.json()["ean"]) == ("service", VALID_EAN8)


@pytest.mark.parametrize(
    "ean", ["7501234567890", "96385075", "75012345678", "75012345678901", "750123456789a", ""]
)
def test_invalid_ean_is_rejected_before_storage(api, ean: str) -> None:
    writer, _, factory, _ = api
    response = writer.post(
        PRODUCTS, json={"sku": f"ean-{ean or 'empty'}", "name": "Pieza", "ean": ean}
    )
    assert response.status_code == 422, response.text
    with factory() as session:
        assert session.get(ProductRecord, _id(1)) is None
        assert len(list(session.scalars(select(ProductRecord)))) == 2


@pytest.mark.parametrize(
    "attributes",
    [
        {"size": 42},
        {"": "x"},
        {"k" * 65: "v"},
        {"k": "v" * 201},
        {f"key{i}": "v" for i in range(33)},
        ["list"],
    ],
)
def test_attributes_must_be_a_small_string_mapping(api, attributes: object) -> None:
    writer, _, _, _ = api
    response = writer.post(
        PRODUCTS, json={"sku": "attr-case", "name": "Pieza", "attributes": attributes}
    )
    assert response.status_code == 422, response.text


@pytest.mark.parametrize(
    "patch", [{"stock_policy": "other"}, {"category": ""}, {"unit": ""}, {"name": ""}]
)
def test_invalid_identity_values_are_rejected(api, patch: dict[str, object]) -> None:
    writer, _, _, _ = api
    response = writer.post(PRODUCTS, json={"sku": "bad-values", "name": "Pieza", **patch})
    assert response.status_code == 422, response.text


def test_ean_is_unique_per_organization_but_not_globally(api) -> None:
    writer, _, _, _ = api
    first = writer.post(PRODUCTS, json={"sku": "first", "name": "Primera", "ean": VALID_EAN13})
    assert first.status_code == 201, first.text
    duplicate = writer.post(PRODUCTS, json={"sku": "second", "name": "Segunda", "ean": VALID_EAN13})
    assert duplicate.status_code == 409, duplicate.text
    assert duplicate.json()["error"]["code"] == "product_conflict"
    # The other organization already owns nothing with this barcode; a product
    # without an EAN never collides with one that has it.
    absent = writer.post(PRODUCTS, json={"sku": "third", "name": "Tercera"})
    assert absent.status_code == 201, absent.text


def test_edit_requires_matching_version_and_preserves_history_and_sku(api) -> None:
    writer, _, factory, _ = api
    path = f"{PRODUCTS}/{PRODUCT}"
    stale = writer.patch(path, json={"version": 99, "name": "Cadena 10v nueva", "unit": "pieza"})
    assert stale.status_code == 409, stale.text
    assert stale.json()["error"]["code"] == "product_version_conflict"
    response = writer.patch(
        path,
        json={
            "version": 1,
            "name": "Cadena 10v",
            "unit": "pieza",
            "category": "transmision",
            "brand": "Shimano",
            "ean": VALID_EAN13,
            "stock_policy": "stocked",
            "attributes": {"speeds": "10"},
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["version"], body["sku"], body["location_id"]) == (2, "CHAIN-10", "loc-1")
    assert (body["name"], body["category"], body["brand"], body["ean"]) == (
        "Cadena 10v",
        "transmision",
        "Shimano",
        VALID_EAN13,
    )
    assert body["status"] == "active"
    with factory() as session:
        record = session.get(ProductRecord, PRODUCT)
        assert record is not None and record.version == 2
        assert record.created_at.replace(tzinfo=UTC) == NOW


def test_edit_cannot_change_identity_scope_or_sku(api) -> None:
    writer, _, _, _ = api
    response = writer.patch(
        f"{PRODUCTS}/{PRODUCT}", json={"version": 1, "sku": "OTHER", "location_id": None}
    )
    assert response.status_code == 422, response.text


def test_archive_is_versioned_idempotent_and_blocks_edits_and_movements(api) -> None:
    writer, _, factory, _ = api
    path = f"{PRODUCTS}/{PRODUCT}"
    stale = writer.post(f"{path}/archive", json={"version": 7})
    assert stale.status_code == 409, stale.text
    archived = writer.post(f"{path}/archive", json={"version": 1})
    assert archived.status_code == 200, archived.text
    body = archived.json()
    assert body["status"] == "archived" and body["archived_at"] is not None and body["version"] == 2
    # Repeating the command with the observed version does not bump history again.
    again = writer.post(f"{path}/archive", json={"version": 2})
    assert again.status_code == 200, again.text
    assert again.json()["version"] == 2 and again.json()["archived_at"] == body["archived_at"]
    edit = writer.patch(path, json={"version": 2, "name": "Renombrada", "unit": "pieza"})
    assert edit.status_code == 409, edit.text
    assert edit.json()["error"]["code"] == "product_archived"
    movement = writer.post(
        MOVEMENTS,
        json={"movement_id": new_id(), "product_id": PRODUCT, "kind": "ADJUST", "quantity": 1},
    )
    assert movement.status_code == 409, movement.text
    assert movement.json()["error"]["code"] == "product_archived"
    assert _movements(factory) == 0
    with factory() as session:
        record = session.get(ProductRecord, PRODUCT)
        assert record is not None and record.name == "Refacción CHAIN-10"


def test_listing_hides_archived_and_shows_shared_products_in_each_authorized_location(
    api,
) -> None:
    writer, _, _, client = api
    other_location = client("writer-2", ["inventory.read", "inventory.write"], location="loc-2")
    shared = writer.post(PRODUCTS, json={"sku": "shared-spoke", "name": "Rayo 260mm"})
    assert shared.status_code == 201, shared.text
    listed_loc1 = {
        row["product_id"] for row in writer.get(PRODUCTS, params={"location_id": "loc-1"}).json()
    }
    listed_loc2 = {
        row["product_id"]
        for row in other_location.get(PRODUCTS, params={"location_id": "loc-2"}).json()
    }
    assert shared.json()["product_id"] in listed_loc1 and shared.json()["product_id"] in listed_loc2
    assert PRODUCT in listed_loc1 and PRODUCT not in listed_loc2
    assert writer.post(f"{PRODUCTS}/{PRODUCT}/archive", json={"version": 1}).status_code == 200
    default = {
        row["product_id"] for row in writer.get(PRODUCTS, params={"location_id": "loc-1"}).json()
    }
    including = {
        row["product_id"]
        for row in writer.get(
            PRODUCTS, params={"location_id": "loc-1", "include_archived": "true"}
        ).json()
    }
    assert PRODUCT not in default and PRODUCT in including
    archived_row = next(
        row
        for row in writer.get(
            PRODUCTS, params={"location_id": "loc-1", "include_archived": "true"}
        ).json()
        if row["product_id"] == PRODUCT
    )
    assert archived_row["status"] == "archived"


def test_cross_tenant_product_and_unauthorized_writes_are_refused(api) -> None:
    writer, reader, _, _ = api
    assert (
        writer.patch(
            f"{PRODUCTS}/{FOREIGN_PRODUCT}", json={"version": 1, "name": "Ajena", "unit": "pieza"}
        ).status_code
        == 404
    )
    assert (
        writer.post(f"{PRODUCTS}/{FOREIGN_PRODUCT}/archive", json={"version": 1}).status_code == 404
    )
    assert reader.post(PRODUCTS, json={"sku": "nope", "name": "Sin permiso"}).status_code == 403
    assert (
        reader.patch(
            f"{PRODUCTS}/{PRODUCT}", json={"version": 1, "name": "Sin permiso", "unit": "pieza"}
        ).status_code
        == 403
    )
    assert reader.post(f"{PRODUCTS}/{PRODUCT}/archive", json={"version": 1}).status_code == 403
