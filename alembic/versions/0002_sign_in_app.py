"""Which site a sign-in code is for: the share site, or the files site

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-14 12:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002"
down_revision: Union[str, Sequence[str], None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def schema() -> str | None:
    """share: none on SQLite, which has no schemas."""
    return None if op.get_context().dialect.name == "sqlite" else "share"


def upgrade() -> None:
    op.add_column("sign_ins", sa.Column("app", sa.Text(), nullable=False, server_default="share"), schema=schema())


def downgrade() -> None:
    op.drop_column("sign_ins", "app", schema=schema())
