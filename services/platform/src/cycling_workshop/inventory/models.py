from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from cycling_workshop.db.base import Base


class ProductRecord(Base):
    __tablename__ = "products"
    __table_args__ = (
        UniqueConstraint("id", "organization_id", name="uq_product_tenant"),
        UniqueConstraint("organization_id", "sku", name="uq_product_sku_per_org"),
        ForeignKeyConstraint(
            ["location_id", "organization_id"],
            ["locations.id", "locations.organization_id"],
            name="fk_product_location_tenant",
            ondelete="RESTRICT",
        ),
        Index("ix_products_org_name", "organization_id", "name"),
        CheckConstraint(
            "stock_policy IN ('stocked', 'nonstock', 'service')", name="ck_products_stock_policy"
        ),
        CheckConstraint("status IN ('active', 'archived')", name="ck_products_status"),
        CheckConstraint(
            "(status = 'archived') = (archived_at IS NOT NULL)", name="ck_products_archive_state"
        ),
        CheckConstraint("ean IS NULL OR length(ean) IN (8, 13)", name="ck_products_ean_length"),
        Index(
            "uq_products_ean_per_org",
            "organization_id",
            "ean",
            unique=True,
            postgresql_where=text("ean IS NOT NULL"),
            sqlite_where=text("ean IS NOT NULL"),
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # None for an organization-wide identity; legacy location-bound rows keep theirs.
    location_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    sku: Mapped[str] = mapped_column(String(80), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    unit: Mapped[str] = mapped_column(String(30), nullable=False, default="pieza")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    category: Mapped[str] = mapped_column(String(60), nullable=False, default="general")
    brand: Mapped[str | None] = mapped_column(String(120), nullable=True)
    ean: Mapped[str | None] = mapped_column(String(17), nullable=True)
    stock_policy: Mapped[str] = mapped_column(String(20), nullable=False, default="stocked")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Extensible string metadata (variants, compatibility); no executable meaning.
    attributes: Mapped[dict[str, str] | None] = mapped_column(JSON, nullable=True)


class InventoryMovementRecord(Base):
    """Append-only stock ledger: rows are only ever inserted."""

    __tablename__ = "inventory_movements"
    __table_args__ = (
        ForeignKeyConstraint(
            ["location_id", "organization_id"],
            ["locations.id", "locations.organization_id"],
            name="fk_inventory_movement_location_tenant",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["product_id", "organization_id"],
            ["products.id", "products.organization_id"],
            name="fk_inventory_movement_product_tenant",
            ondelete="RESTRICT",
        ),
        Index(
            "uq_inventory_reservation_finalization",
            "organization_id",
            "reference_movement_id",
            unique=True,
            postgresql_where=text("kind IN ('RELEASE', 'CONSUME')"),
            sqlite_where=text("kind IN ('RELEASE', 'CONSUME')"),
        ),
        Index("ix_inventory_movements_product", "organization_id", "product_id"),
        Index("ix_inventory_movements_order", "organization_id", "order_id"),
        Index(
            "ix_inventory_movements_reference",
            "organization_id",
            "reference_movement_id",
        ),
    )

    movement_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(36), nullable=False)
    location_id: Mapped[str] = mapped_column(String(36), nullable=False)
    product_id: Mapped[str] = mapped_column(String(36), nullable=False)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    order_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    reference_movement_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    actor_id: Mapped[str] = mapped_column(String(36), nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


def _as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)
