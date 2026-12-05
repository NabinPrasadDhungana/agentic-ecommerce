"""add unit_price to order_items

Revision ID: a4c81e9f2d7b
Revises: 028376dab2f8
Create Date: 2026-12-05 18:05:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a4c81e9f2d7b"
down_revision: str | None = "028376dab2f8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("order_items", sa.Column("unit_price", sa.Float, nullable=True))
    op.execute(
        """
        UPDATE order_items
        SET unit_price = COALESCE(
            (SELECT p.sale_price FROM products p WHERE p.id = order_items.product_id),
            (SELECT p.price FROM products p WHERE p.id = order_items.product_id)
        )
        """
    )
    op.alter_column("order_items", "unit_price", nullable=False)


def downgrade() -> None:
    op.drop_column("order_items", "unit_price")
