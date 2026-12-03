from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from cycling_workshop.inventory.domain import InventoryMovement, Product
from cycling_workshop.inventory.models import InventoryMovementRecord, ProductRecord


def _as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def _product(record: ProductRecord) -> Product:
    return Product(
        product_id=record.id,
        organization_id=record.organization_id,
        location_id=record.location_id,
        sku=record.sku,
        name=record.name,
        unit=record.unit,
        created_at=_as_utc(record.created_at),
        updated_at=_as_utc(record.updated_at),
        version=record.version,
        category=record.category,
        brand=record.brand,
        ean=record.ean,
        stock_policy=record.stock_policy,
        status=record.status,
        archived_at=None if record.archived_at is None else _as_utc(record.archived_at),
        attributes=None if record.attributes is None else dict(record.attributes),
    )


def _product_record(product: Product, record: ProductRecord) -> ProductRecord:
    """Write identity fields onto a record; id/organization/sku/created_at are immutable."""
    record.id = product.product_id
    record.organization_id = product.organization_id
    record.location_id = product.location_id
    record.sku = product.sku
    record.name = product.name
    record.unit = product.unit
    record.created_at = product.created_at
    record.updated_at = product.updated_at
    record.version = product.version
    record.category = product.category
    record.brand = product.brand
    record.ean = product.ean
    record.stock_policy = product.stock_policy
    record.status = product.status
    record.archived_at = product.archived_at
    record.attributes = None if product.attributes is None else dict(product.attributes)
    return record


class SqlAlchemyInventoryRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    # products -------------------------------------------------------------

    def add_product(self, product: Product) -> None:
        self._session.add(_product_record(product, ProductRecord()))

    def update_product(self, product: Product) -> None:
        """Apply a versioned identity edit/archive; SKU, scope and history never change."""
        record = self._session.get(ProductRecord, product.product_id)
        if record is None or record.organization_id != product.organization_id:
            raise LookupError("product not found")
        _product_record(product, record)

    def get_product(
        self, *, product_id: str, organization_id: str, for_update: bool = False
    ) -> Product | None:
        statement: Select[tuple[ProductRecord]] = select(ProductRecord).where(
            ProductRecord.id == product_id,
            ProductRecord.organization_id == organization_id,
        )
        if for_update:
            statement = statement.with_for_update()
        record = self._session.scalar(statement)
        return None if record is None else _product(record)

    def list_products(
        self,
        *,
        organization_id: str,
        location_id: str,
        limit: int,
        offset: int,
        include_archived: bool = False,
    ) -> list[Product]:
        # A shared identity (no location) is visible in every authorized location of
        # the organization; legacy location-bound products stay where they were created.
        conditions = [
            ProductRecord.organization_id == organization_id,
            (ProductRecord.location_id == location_id) | (ProductRecord.location_id.is_(None)),
        ]
        if not include_archived:
            conditions.append(ProductRecord.status == "active")
        statement = (
            select(ProductRecord)
            .where(*conditions)
            .order_by(ProductRecord.name, ProductRecord.id)
            .limit(limit)
            .offset(offset)
        )
        return [_product(row) for row in self._session.scalars(statement)]

    def get_movement(self, *, movement_id: str, organization_id: str) -> InventoryMovement | None:
        row = self._session.scalar(
            select(InventoryMovementRecord).where(
                InventoryMovementRecord.movement_id == movement_id,
                InventoryMovementRecord.organization_id == organization_id,
            )
        )
        return self._to_domain(row) if row is not None else None

    # ledger ---------------------------------------------------------------

    def record(self, movement: InventoryMovement) -> InventoryMovement:
        self._session.add(
            InventoryMovementRecord(
                movement_id=movement.movement_id,
                organization_id=movement.organization_id,
                location_id=movement.location_id,
                product_id=movement.product_id,
                kind=movement.kind.value,
                quantity=movement.quantity,
                order_id=movement.order_id,
                reference_movement_id=movement.reference_movement_id,
                actor_id=movement.actor_id,
                note=movement.note,
                occurred_at=movement.occurred_at,
            )
        )
        return movement

    def available_quantity(
        self, *, product_id: str, organization_id: str, location_id: str | None = None
    ) -> int:
        statement = select(func.coalesce(func.sum(InventoryMovementRecord.quantity), 0)).where(
            InventoryMovementRecord.product_id == product_id,
            InventoryMovementRecord.organization_id == organization_id,
        )
        if location_id is not None:
            statement = statement.where(InventoryMovementRecord.location_id == location_id)
        total = self._session.scalar(statement)
        return int(total or 0)

    def list_by_product(
        self, *, product_id: str, organization_id: str, limit: int = 200
    ) -> list[InventoryMovement]:
        statement = (
            select(InventoryMovementRecord)
            .where(
                InventoryMovementRecord.product_id == product_id,
                InventoryMovementRecord.organization_id == organization_id,
            )
            .order_by(InventoryMovementRecord.occurred_at, InventoryMovementRecord.movement_id)
            .limit(limit)
        )
        return [self._to_domain(record) for record in self._session.scalars(statement)]

    def list_by_order(
        self, *, order_id: str, organization_id: str, limit: int = 200
    ) -> list[InventoryMovement]:
        statement = (
            select(InventoryMovementRecord)
            .where(
                InventoryMovementRecord.order_id == order_id,
                InventoryMovementRecord.organization_id == organization_id,
            )
            .order_by(InventoryMovementRecord.occurred_at, InventoryMovementRecord.movement_id)
            .limit(limit)
        )
        return [self._to_domain(record) for record in self._session.scalars(statement)]

    def released_reservation_ids(
        self, *, organization_id: str, reference_movement_id: str
    ) -> list[str]:
        statement = select(InventoryMovementRecord.reference_movement_id).where(
            InventoryMovementRecord.organization_id == organization_id,
            InventoryMovementRecord.reference_movement_id == reference_movement_id,
            InventoryMovementRecord.kind.in_(("RELEASE", "CONSUME")),
        )
        return [value for value in self._session.scalars(statement) if value is not None]

    @staticmethod
    def _to_domain(record: InventoryMovementRecord) -> InventoryMovement:
        from cycling_workshop.inventory.domain import MovementKind

        return InventoryMovement(
            movement_id=record.movement_id,
            product_id=record.product_id,
            organization_id=record.organization_id,
            location_id=record.location_id,
            kind=MovementKind(record.kind),
            quantity=record.quantity,
            order_id=record.order_id,
            reference_movement_id=record.reference_movement_id,
            actor_id=record.actor_id,
            note=record.note,
            occurred_at=_as_utc(record.occurred_at),
        )
