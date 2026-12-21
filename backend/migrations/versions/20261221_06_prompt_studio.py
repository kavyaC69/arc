from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect

revision = "20261221_06"
down_revision = "20261221_05"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    tables = set(inspect(bind).get_table_names())
    if "prompts" not in tables:
        op.create_table(
            "prompts",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("workspace_id", sa.String(36), nullable=False),
            sa.Column("name", sa.String(160), nullable=False),
            sa.Column("description", sa.Text(), nullable=False),
            sa.Column("current_version", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
    if "prompt_versions" not in tables:
        op.create_table(
            "prompt_versions",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("workspace_id", sa.String(36), nullable=False),
            sa.Column("prompt_id", sa.String(36), sa.ForeignKey("prompts.id", ondelete="CASCADE"), nullable=False),
            sa.Column("version", sa.Integer(), nullable=False),
            sa.Column("system_prompt", sa.Text(), nullable=False),
            sa.Column("user_template", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("prompt_id", "version", name="uq_prompt_version"),
        )
    indexes = {index["name"] for index in inspect(bind).get_indexes("prompts")}
    if "ix_prompts_workspace_id" not in indexes:
        op.create_index("ix_prompts_workspace_id", "prompts", ["workspace_id"])
    indexes = {index["name"] for index in inspect(bind).get_indexes("prompt_versions")}
    for name, columns in (("ix_prompt_versions_workspace_id", ["workspace_id"]), ("ix_prompt_versions_prompt_id", ["prompt_id"])):
        if name not in indexes:
            op.create_index(name, "prompt_versions", columns)
    if bind.dialect.name == "postgresql":
        op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON prompts, prompt_versions TO arc_runtime")
        for table in ("prompts", "prompt_versions"):
            op.execute(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY')
            op.execute(f'ALTER TABLE "{table}" FORCE ROW LEVEL SECURITY')
            op.execute(
                f"CREATE POLICY tenant_workspace_isolation ON \"{table}\" "
                "USING (workspace_id = current_setting('arc.workspace_id', true)) "
                "WITH CHECK (workspace_id = current_setting('arc.workspace_id', true))"
            )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        for table in ("prompt_versions", "prompts"):
            op.execute(f'DROP POLICY IF EXISTS tenant_workspace_isolation ON "{table}"')
            op.execute(f'ALTER TABLE "{table}" NO FORCE ROW LEVEL SECURITY')
            op.execute(f'ALTER TABLE "{table}" DISABLE ROW LEVEL SECURITY')
    op.drop_index("ix_prompt_versions_prompt_id", table_name="prompt_versions")
    op.drop_index("ix_prompt_versions_workspace_id", table_name="prompt_versions")
    op.drop_table("prompt_versions")
    op.drop_index("ix_prompts_workspace_id", table_name="prompts")
    op.drop_table("prompts")
