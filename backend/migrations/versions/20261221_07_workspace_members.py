from __future__ import annotations

import uuid
from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect

revision = "20261221_07"
down_revision = "20261221_06"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    tables = set(inspect(bind).get_table_names())
    if "workspace_memberships" not in tables:
        op.create_table(
            "workspace_memberships",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("workspace_id", sa.String(36), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False),
            sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("role", sa.String(20), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("workspace_id", "user_id", name="uq_workspace_membership"),
        )
    indexes = {index["name"] for index in inspect(bind).get_indexes("workspace_memberships")}
    for name, columns in (("ix_workspace_memberships_workspace_id", ["workspace_id"]),
                          ("ix_workspace_memberships_user_id", ["user_id"])):
        if name not in indexes:
            op.create_index(name, "workspace_memberships", columns)

    existing = {(row.workspace_id, row.user_id) for row in bind.execute(
        sa.text("SELECT workspace_id, user_id FROM workspace_memberships")
    )}
    accounts = bind.execute(sa.text("SELECT id, workspace_id, role FROM users")).mappings()
    additions = [{"id": str(uuid.uuid4()), "workspace_id": row["workspace_id"], "user_id": row["id"],
                  "role": row["role"], "created_at": datetime.now(UTC)}
                 for row in accounts if (row["workspace_id"], row["id"]) not in existing]
    if additions:
        op.bulk_insert(sa.table("workspace_memberships", sa.column("id", sa.String),
                                sa.column("workspace_id", sa.String), sa.column("user_id", sa.String),
                                sa.column("role", sa.String), sa.column("created_at", sa.DateTime(timezone=True))), additions)

    if bind.dialect.name == "postgresql":
        op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON workspace_memberships TO arc_runtime")
        op.execute("ALTER TABLE workspace_memberships ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE workspace_memberships FORCE ROW LEVEL SECURITY")
        op.execute(
            "CREATE POLICY tenant_workspace_membership_access ON workspace_memberships "
            "USING (workspace_id = current_setting('arc.workspace_id', true) "
            "OR user_id = current_setting('arc.user_id', true)) "
            "WITH CHECK (workspace_id = current_setting('arc.workspace_id', true))"
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute("DROP POLICY IF EXISTS tenant_workspace_membership_access ON workspace_memberships")
        op.execute("ALTER TABLE workspace_memberships NO FORCE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE workspace_memberships DISABLE ROW LEVEL SECURITY")
    op.drop_index("ix_workspace_memberships_user_id", table_name="workspace_memberships")
    op.drop_index("ix_workspace_memberships_workspace_id", table_name="workspace_memberships")
    op.drop_table("workspace_memberships")
