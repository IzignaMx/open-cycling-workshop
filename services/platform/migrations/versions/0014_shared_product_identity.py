"""Shared product identity for workshop parts and retail merchandise (R03-T001).

Revision ID: 0014
Revises: 0013

One organization-wide product/SKU identity per organization. Existing
location-bound products keep their id, organization, location, SKU and history
and become active stocked identities; ``location_id`` becomes nullable so a
product can be shared across locations (holdings stay ledger-derived per
location, R03-T005). New identity fields are additive: category, brand, EAN,
explicit stocked/nonstock/service policy, active/archived lifecycle and
extensible string attributes. No ledger row is rewritten.

PostgreSQL runs plain ALTER TABLE statements; SQLite is the functional-test
surrogate and rebuilds the table in batch mode. Digit/checksum validation of
EAN and attribute shape live in the application contract, not in SQL, so the
constraints stay portable across dialects.
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("products") as batch:
        batch.alter_column("location_id", existing_type=sa.String(36), nullable=True)
        batch.add_column(
            sa.Column("category", sa.String(60), nullable=False, server_default="general")
        )
        batch.add_column(sa.Column("brand", sa.String(120), nullable=True))
        batch.add_column(sa.Column("ean", sa.String(17), nullable=True))
        batch.add_column(
            sa.Column("stock_policy", sa.String(20), nullable=False, server_default="stocked")
        )
        batch.add_column(
            sa.Column("status", sa.String(20), nullable=False, server_default="active")
        )
        batch.add_column(sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True))
        batch.add_column(sa.Column("attributes", sa.JSON(), nullable=True))
        batch.create_check_constraint(
            "ck_products_stock_policy", "stock_policy IN ('stocked', 'nonstock', 'service')"
        )
        batch.create_check_constraint("ck_products_status", "status IN ('active', 'archived')")
        batch.create_check_constraint(
            "ck_products_archive_state", "(status = 'archived') = (archived_at IS NOT NULL)"
        )
        batch.create_check_constraint(
            "ck_products_ean_length", "ean IS NULL OR length(ean) IN (8, 13)"
        )
    op.create_index(
        "uq_products_ean_per_org",
        "products",
        ["organization_id", "ean"],
        unique=True,
        postgresql_where=sa.text("ean IS NOT NULL"),
        sqlite_where=sa.text("ean IS NOT NULL"),
    )


def downgrade() -> None:
    # Dropping identity metadata or re-binding shared products to one location
    # would discard operator data; recover with a reviewed forward migration.
    raise RuntimeError(
        "Product identity migration 0014 is forward-only; preserve evidence with "
        "a schema-compatible rollback or reviewed forward fix."
    )
