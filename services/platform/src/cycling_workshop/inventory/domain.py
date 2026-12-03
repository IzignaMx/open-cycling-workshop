from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from enum import StrEnum


def _now() -> datetime:
    return datetime.now(UTC)


def _required(value: str, field: str) -> str:
    if not value or not value.strip():
        raise ValueError(f"{field} must not be blank")
    return " ".join(value.split())


class MovementKind(StrEnum):
    ADJUST = "ADJUST"
    RESERVE = "RESERVE"
    RELEASE = "RELEASE"
    CONSUME = "CONSUME"


_SIGNED_KINDS = {
    # kind -> effective sign of a positive input quantity on stock.
    # CONSUME finalizes a reservation: the hold already deducted the stock,
    # so consuming returns the hold (+n) instead of deducting twice. Direct
    # stock deductions use ADJUST, which accepts signed quantities as-is.
    MovementKind.RESERVE: -1,
    MovementKind.RELEASE: +1,
    MovementKind.CONSUME: +1,
}


@dataclass(frozen=True, slots=True)
class Product:
    """One organization-wide product/SKU identity (workshop part or retail merchandise).

    ``location_id`` is None for a shared identity; legacy location-bound products
    keep theirs. Holdings are ledger-derived per location, never stored here.
    """

    product_id: str
    organization_id: str
    location_id: str | None
    sku: str
    name: str
    unit: str
    created_at: datetime
    updated_at: datetime
    version: int
    category: str = "general"
    brand: str | None = None
    ean: str | None = None
    stock_policy: str = "stocked"
    status: str = "active"
    archived_at: datetime | None = None
    attributes: Mapping[str, str] | None = None

    @classmethod
    def create(
        cls,
        *,
        product_id: str,
        organization_id: str,
        sku: str,
        name: str,
        unit: str = "pieza",
        location_id: str | None = None,
        category: str = "general",
        brand: str | None = None,
        ean: str | None = None,
        stock_policy: str = "stocked",
        attributes: Mapping[str, str] | None = None,
        now: datetime | None = None,
    ) -> Product:
        timestamp = now or _now()
        return cls(
            product_id=_required(product_id, "product_id"),
            organization_id=_required(organization_id, "organization_id"),
            location_id=_required(location_id, "location_id") if location_id is not None else None,
            sku=_required(sku, "sku").upper().replace(" ", "-"),
            name=_required(name, "name"),
            unit=_required(unit, "unit"),
            created_at=timestamp,
            updated_at=timestamp,
            version=1,
            category=_required(category, "category"),
            brand=_optional(brand),
            ean=valid_ean(ean),
            stock_policy=_stock_policy(stock_policy),
            attributes=valid_attributes(attributes),
        )

    def edit(
        self,
        *,
        name: str,
        unit: str,
        category: str,
        brand: str | None,
        ean: str | None,
        stock_policy: str,
        attributes: Mapping[str, str] | None,
        now: datetime | None = None,
    ) -> Product:
        if self.status != "active":
            raise ArchivedProduct(self.product_id)
        timestamp = now or _now()
        return replace(
            self,
            name=_required(name, "name"),
            unit=_required(unit, "unit"),
            category=_required(category, "category"),
            brand=_optional(brand),
            ean=valid_ean(ean),
            stock_policy=_stock_policy(stock_policy),
            attributes=valid_attributes(attributes),
            updated_at=timestamp,
            version=self.version + 1,
        )

    def archive(self, *, now: datetime | None = None) -> Product:
        """One-way lifecycle: history and pending references are preserved."""
        if self.status == "archived":
            return self
        timestamp = now or _now()
        return replace(
            self,
            status="archived",
            archived_at=timestamp,
            updated_at=timestamp,
            version=self.version + 1,
        )


class ArchivedProduct(ValueError):
    """An archived identity accepts no new metadata or stock effects."""


STOCK_POLICIES = ("stocked", "nonstock", "service")
MAX_ATTRIBUTE_COUNT = 32
MAX_ATTRIBUTE_KEY = 64
MAX_ATTRIBUTE_VALUE = 200


def _optional(value: str | None) -> str | None:
    if value is None:
        return None
    text = " ".join(value.split())
    return text or None


def _stock_policy(value: str) -> str:
    policy = _required(value, "stock_policy")
    if policy not in STOCK_POLICIES:
        raise ValueError("stock_policy must be stocked, nonstock or service")
    return policy


def valid_ean(value: str | None) -> str | None:
    """EAN-8 or EAN-13 digits with a valid check digit; None means absent."""
    if value is None:
        return None
    digits = value.strip()
    if len(digits) not in (8, 13) or not digits.isascii() or not digits.isdigit():
        raise ValueError("ean must be 8 or 13 digits")
    lead, check = digits[:-1], int(digits[-1])
    weights = (1, 3) if len(digits) == 13 else (3, 1)
    total = sum(int(digit) * weights[index % 2] for index, digit in enumerate(lead))
    if (10 - total % 10) % 10 != check:
        raise ValueError("ean check digit is invalid")
    return digits


def valid_attributes(value: Mapping[str, str] | None) -> dict[str, str] | None:
    """Extensible string metadata (variants, compatibility); no executable meaning."""
    if value is None:
        return None
    if not isinstance(value, Mapping) or not value:
        raise ValueError("attributes must be a non-empty string mapping")
    if len(value) > MAX_ATTRIBUTE_COUNT:
        raise ValueError("attributes exceed the admitted key count")
    normalized: dict[str, str] = {}
    for raw_key, raw_value in value.items():
        if not isinstance(raw_key, str) or not isinstance(raw_value, str):
            raise ValueError("attributes keys and values must be strings")
        key, item = raw_key.strip(), raw_value.strip()
        if not key or len(key) > MAX_ATTRIBUTE_KEY or not item or len(item) > MAX_ATTRIBUTE_VALUE:
            raise ValueError("attributes contain a blank or oversized key or value")
        normalized[key] = item
    return normalized


@dataclass(frozen=True, slots=True)
class InventoryMovement:
    """Append-only stock ledger entry. Corrections are compensating
    movements; records are never updated or deleted."""

    movement_id: str
    product_id: str
    organization_id: str
    location_id: str
    kind: MovementKind
    quantity: int
    order_id: str | None
    reference_movement_id: str | None
    actor_id: str
    note: str | None
    occurred_at: datetime

    @classmethod
    def record(
        cls,
        *,
        movement_id: str,
        product_id: str,
        organization_id: str,
        location_id: str,
        kind: str,
        quantity: int,
        actor_id: str,
        order_id: str | None = None,
        reference_movement_id: str | None = None,
        note: str | None = None,
        previously_released: list[str] | None = None,
        now: datetime | None = None,
    ) -> InventoryMovement:
        try:
            parsed_kind = MovementKind(kind)
        except ValueError as exc:
            raise ValueError(f"unknown movement kind: {kind}") from exc

        if quantity == 0:
            raise ValueError("quantity must not be zero")
        if parsed_kind is not MovementKind.ADJUST and quantity < 0:
            raise ValueError(
                "quantity must be a positive integer; the kind determines the sign "
                "(only ADJUST accepts signed quantities)"
            )

        if parsed_kind is MovementKind.RESERVE and order_id is None:
            raise ValueError("reserve requires the order it holds stock for")

        if parsed_kind in (MovementKind.RELEASE, MovementKind.CONSUME):
            if reference_movement_id is None:
                raise ValueError(f"{parsed_kind.value.lower()} requires a reference reservation")
            if previously_released and reference_movement_id in previously_released:
                raise ValueError(f"reservation {reference_movement_id} already released")

        signed = (
            quantity
            if parsed_kind is MovementKind.ADJUST
            else quantity * _SIGNED_KINDS[parsed_kind]
        )

        return cls(
            movement_id=_required(movement_id, "movement_id"),
            product_id=_required(product_id, "product_id"),
            organization_id=_required(organization_id, "organization_id"),
            location_id=_required(location_id, "location_id"),
            kind=parsed_kind,
            quantity=signed,
            order_id=order_id,
            reference_movement_id=reference_movement_id,
            actor_id=_required(actor_id, "actor_id"),
            note=" ".join(note.split()) if note and note.strip() else None,
            occurred_at=now or _now(),
        )
