"""add bank movement date

Revision ID: 4c82d91c657a
Revises: 865683eaf48e
Create Date: 2026-12-30

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "4c82d91c657a"
down_revision: Union[str, Sequence[str], None] = "865683eaf48e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "bank_movements",
        sa.Column("movement_date", sa.Date(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("bank_movements", "movement_date")
