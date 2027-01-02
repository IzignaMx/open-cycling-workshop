"""Add nullable canonical RGB swatches without changing existing profile versions.

Revision ID: 0015
Revises: 0014
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None

_CUSTOM_COLUMNS = ("custom_primary", "custom_secondary", "custom_highlight", "custom_trim")


def _custom_palette_check() -> str:
    absent = " AND ".join(f"{column} IS NULL" for column in _CUSTOM_COLUMNS)
    conditions = []
    for column in _CUSTOM_COLUMNS:
        remaining = f"substr({column}, 2)"
        for char in "0123456789ABCDEF":
            remaining = f"replace({remaining}, '{char}', '')"
        conditions.append(
            f"{column} IS NOT NULL AND length({column}) = 7 "
            f"AND substr({column}, 1, 1) = '#' AND {remaining} = ''"
        )
    return f"({absent}) OR ({' AND '.join(conditions)})"


def upgrade() -> None:
    with op.batch_alter_table("workshop_brand_profiles") as batch:
        for column in _CUSTOM_COLUMNS:
            batch.add_column(sa.Column(column, sa.String(7), nullable=True))
        batch.create_check_constraint("ck_branding_custom_palette", _custom_palette_check())


def downgrade() -> None:
    raise RuntimeError(
        "Custom palette migration 0015 is forward-only; preserve workshop identity data."
    )
