from __future__ import annotations

from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy import JSON, Column, inspect

from app.main import Base

revision = "20261221_01"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    Base.metadata.create_all(bind=bind, checkfirst=True)
    columns = {column["name"] for column in inspect(bind).get_columns("document_chunks")}
    if "embedding" not in columns:
        embedding_type = JSON().with_variant(Vector(768), "postgresql")
        op.add_column("document_chunks", Column("embedding", embedding_type, nullable=True))


def downgrade() -> None:
    bind = op.get_bind()
    if "document_chunks" in inspect(bind).get_table_names():
        columns = {column["name"] for column in inspect(bind).get_columns("document_chunks")}
        if "embedding" in columns:
            op.drop_column("document_chunks", "embedding")
