from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect

revision = "20261221_08"
down_revision = "20261221_07"
branch_labels = None
depends_on = None


def upgrade() -> None:
    tables = set(inspect(op.get_bind()).get_table_names())
    if "evaluation_datasets" not in tables:
        op.create_table("evaluation_datasets",
            sa.Column("id", sa.String(36), primary_key=True), sa.Column("workspace_id", sa.String(36), nullable=False),
            sa.Column("name", sa.String(160), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    if "evaluation_cases" not in tables:
        op.create_table("evaluation_cases",
            sa.Column("id", sa.String(36), primary_key=True), sa.Column("workspace_id", sa.String(36), nullable=False),
            sa.Column("dataset_id", sa.String(36), sa.ForeignKey("evaluation_datasets.id", ondelete="CASCADE"), nullable=False),
            sa.Column("question", sa.Text(), nullable=False), sa.Column("expected_answer", sa.Text(), nullable=False),
            sa.Column("reference", sa.Text(), nullable=False))
    if "evaluation_runs" not in tables:
        op.create_table("evaluation_runs",
            sa.Column("id", sa.String(36), primary_key=True), sa.Column("workspace_id", sa.String(36), nullable=False),
            sa.Column("dataset_id", sa.String(36), sa.ForeignKey("evaluation_datasets.id", ondelete="CASCADE"), nullable=False),
            sa.Column("knowledge_base_id", sa.String(36), sa.ForeignKey("knowledge_bases.id", ondelete="CASCADE"), nullable=False),
            sa.Column("results", sa.JSON(), nullable=False), sa.Column("metrics", sa.JSON(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    for table, name, columns in (
        ("evaluation_datasets", "ix_evaluation_datasets_workspace_id", ["workspace_id"]),
        ("evaluation_cases", "ix_evaluation_cases_workspace_id", ["workspace_id"]),
        ("evaluation_cases", "ix_evaluation_cases_dataset_id", ["dataset_id"]),
        ("evaluation_runs", "ix_evaluation_runs_workspace_id", ["workspace_id"]),
        ("evaluation_runs", "ix_evaluation_runs_dataset_id", ["dataset_id"]),
        ("evaluation_runs", "ix_evaluation_runs_knowledge_base_id", ["knowledge_base_id"]),
    ):
        indexes = {item["name"] for item in inspect(op.get_bind()).get_indexes(table)}
        if name not in indexes:
            op.create_index(name, table, columns)
    if op.get_bind().dialect.name == "postgresql":
        for table in ("evaluation_datasets", "evaluation_cases", "evaluation_runs"):
            op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON {table} TO arc_runtime")
            op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
            op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
            policies = {row["policyname"] for row in op.get_bind().execute(sa.text(
                "SELECT policyname FROM pg_policies WHERE tablename = :table"), {"table": table})}
            if "tenant_access" not in policies:
                op.execute(f"CREATE POLICY tenant_access ON {table} USING (workspace_id = current_setting('arc.workspace_id', true)) WITH CHECK (workspace_id = current_setting('arc.workspace_id', true))")


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        for table in ("evaluation_runs", "evaluation_cases", "evaluation_datasets"):
            op.execute(f"DROP POLICY IF EXISTS tenant_access ON {table}")
            op.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY")
            op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")
    op.drop_table("evaluation_runs")
    op.drop_table("evaluation_cases")
    op.drop_table("evaluation_datasets")
