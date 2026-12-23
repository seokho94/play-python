"""dungeon: chapters.area

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-23
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # batch(표 다시 만들기)는 stages 외래 키에 걸린다(M5 이슈 1). ADD COLUMN만 쓴다
    op.add_column(
        "chapters",
        sa.Column("area", sa.String(length=16), nullable=False, server_default="school"),
    )


def downgrade() -> None:
    with op.batch_alter_table("chapters") as batch:
        batch.drop_column("area")
