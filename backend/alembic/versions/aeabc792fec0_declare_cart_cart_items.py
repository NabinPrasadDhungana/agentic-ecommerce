"""declare cart cart_items

Revision ID: aeabc792fec0
Revises:
Create Date: 2024-05-06 22:08:04.870342

"""

from collections.abc import Sequence

# revision identifiers, used by Alembic.
revision: str = "aeabc792fec0"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
