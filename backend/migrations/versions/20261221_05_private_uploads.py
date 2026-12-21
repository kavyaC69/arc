from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect

revision = "20261221_05"
down_revision = "20261221_04"
branch_labels = None
depends_on = None


def upgrade() -> None:
    columns = {column["name"] for column in inspect(op.get_bind()).get_columns("documents")}
    if "storage_key" not in columns:
        op.add_column("documents", sa.Column("storage_key", sa.String(length=512), nullable=True))


def downgrade() -> None:
    columns = {column["name"] for column in inspect(op.get_bind()).get_columns("documents")}
    if "storage_key" in columns:
        op.drop_column("documents", "storage_key")
