"""Shared product identity (R03-T001): 0013 -> HEAD preserves existing location-bound
products and adds organization-wide identity fields. SQLite is the functional-test
surrogate; PostgreSQL truth is proven by the inventory PostgreSQL suites.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from datetime import UTC, datetime
from io import StringIO
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import MetaData, create_engine, inspect
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError

NOW = datetime(2026, 9, 1, tzinfo=UTC)


@pytest.fixture
def migration_database(tmp_path: Path) -> Iterator[tuple[Config, Engine]]:
    service_root = Path(__file__).resolve().parents[2]
    url = f"sqlite+pysqlite:///{tmp_path / 'shared_product_identity.sqlite3'}"
    config = Config(str(service_root / "alembic.ini"))
    config.set_main_option("script_location", str(service_root / "migrations"))
    config.set_main_option("prepend_sys_path", str(service_root / "src"))
    config.set_main_option("sqlalchemy.url", url)
    engine = create_engine(url)
    try:
        yield config, engine
    finally:
        engine.dispose()


def _seed_tenant(engine: Engine, suffix: str = "1") -> None:
    metadata = MetaData()
    metadata.reflect(bind=engine)
    with engine.begin() as connection:
        connection.execute(
            metadata.tables["organizations"].insert(),
            {
                "id": f"org-{suffix}",
                "name": "Synthetic workshop",
                "dataset_incarnation": str(uuid4()),
            },
        )
        connection.execute(
            metadata.tables["locations"].insert(),
            {
                "id": f"loc-{suffix}",
                "organization_id": f"org-{suffix}",
                "name": "Synthetic location",
            },
        )


def _insert_product(engine: Engine, **overrides: object) -> None:
    metadata = MetaData()
    metadata.reflect(bind=engine)
    row: dict[str, object] = {
        "id": "product-1",
        "organization_id": "org-1",
        "location_id": "loc-1",
        "sku": "CHAIN-10",
        "name": "Cadena 10v",
        "unit": "pieza",
        "created_at": NOW,
        "updated_at": NOW,
        "version": 1,
    }
    row.update(overrides)
    with engine.begin() as connection:
        connection.execute(metadata.tables["products"].insert(), row)


def _product_row(engine: Engine) -> dict[str, object]:
    metadata = MetaData()
    metadata.reflect(bind=engine)
    with engine.connect() as connection:
        return dict(connection.execute(metadata.tables["products"].select()).mappings().one())


def test_upgrade_0013_to_head_preserves_location_bound_products_with_identity_defaults(
    migration_database: tuple[Config, Engine],
) -> None:
    config, engine = migration_database
    command.upgrade(config, "0013")
    _seed_tenant(engine)
    _insert_product(engine)

    command.upgrade(config, "head")

    row = _product_row(engine)
    assert (row["id"], row["organization_id"], row["location_id"]) == (
        "product-1",
        "org-1",
        "loc-1",
    )
    assert (row["sku"], row["name"], row["unit"], row["version"]) == (
        "CHAIN-10",
        "Cadena 10v",
        "pieza",
        1,
    )
    # Existing rows become active stocked identities without inventing metadata.
    assert row["category"] == "general"
    assert row["brand"] is None and row["ean"] is None and row["attributes"] is None
    assert row["stock_policy"] == "stocked"
    assert row["status"] == "active" and row["archived_at"] is None
    columns = {column["name"]: column for column in inspect(engine).get_columns("products")}
    assert columns["location_id"]["nullable"] is not False


def test_head_admits_organization_wide_products_and_unique_sku_per_organization(
    migration_database: tuple[Config, Engine],
) -> None:
    config, engine = migration_database
    command.upgrade(config, "head")
    _seed_tenant(engine)
    _insert_product(engine, id="product-1", location_id=None, sku="OIL-4")
    with pytest.raises(IntegrityError):
        _insert_product(engine, id="product-2", location_id="loc-1", sku="OIL-4")


@pytest.mark.parametrize(
    "overrides",
    [
        {"stock_policy": "other"},
        {"status": "unknown"},
        {"status": "archived", "archived_at": None},
        {"status": "active", "archived_at": NOW},
    ],
)
def test_head_rejects_invalid_policy_status_and_inconsistent_archive_rows(
    migration_database: tuple[Config, Engine], overrides: dict[str, object]
) -> None:
    config, engine = migration_database
    command.upgrade(config, "head")
    _seed_tenant(engine)
    with pytest.raises(IntegrityError):
        _insert_product(engine, **overrides)


def test_head_enforces_ean_uniqueness_per_organization_only_when_present(
    migration_database: tuple[Config, Engine],
) -> None:
    config, engine = migration_database
    command.upgrade(config, "head")
    _seed_tenant(engine)
    _seed_tenant(engine, suffix="2")
    _insert_product(engine, id="product-1", sku="TUBE-26", ean="7501234567890")
    # Absent EANs never collide.
    _insert_product(engine, id="product-2", sku="TUBE-27", ean=None)
    with pytest.raises(IntegrityError):
        _insert_product(engine, id="product-3", sku="TUBE-28", ean="7501234567890")
    # Another organization may carry the same barcode.
    _insert_product(
        engine,
        id="product-4",
        organization_id="org-2",
        location_id="loc-2",
        sku="TUBE-26",
        ean="7501234567890",
    )


@pytest.mark.parametrize("dialect", ["postgresql+psycopg"])
def test_offline_upgrade_emits_identity_columns_checks_and_partial_ean_index(
    migration_database: tuple[Config, Engine], dialect: str
) -> None:
    config, _ = migration_database
    output = StringIO()
    config.output_buffer = output
    # Offline compilation must not attempt to connect to either database.
    config.set_main_option("sqlalchemy.url", f"{dialect}://")

    command.upgrade(config, "0013:head", sql=True)

    sql = output.getvalue()
    assert "stock_policy IN ('stocked', 'nonstock', 'service')" in sql
    assert "status IN ('active', 'archived')" in sql
    assert re.search(
        r"CREATE UNIQUE INDEX .*\(organization_id,\s*ean\).*WHERE ean IS NOT NULL", sql, re.S
    )
    assert "SELECT" not in sql.upper()
