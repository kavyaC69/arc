from __future__ import annotations

import os
import re

import sqlalchemy as sa
from alembic import op

revision = "20261221_04"
down_revision = "20261221_03"
branch_labels = None
depends_on = None

TENANT_TABLES = (
    "knowledge_bases",
    "documents",
    "document_chunks",
    "usage_events",
    "conversations",
    "messages",
    "audit_events",
)


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return

    password = os.getenv("ARC_RUNTIME_DB_PASSWORD", "")
    if not re.fullmatch(r"[a-zA-Z0-9_-]{20,128}", password):
        raise RuntimeError("ARC_RUNTIME_DB_PASSWORD must use 20-128 letters, numbers, underscores, or hyphens")
    quoted_password = "'" + password.replace("'", "''") + "'"
    role_exists = bind.execute(sa.text("SELECT 1 FROM pg_roles WHERE rolname = 'arc_runtime'")).scalar()
    if role_exists:
        op.execute(f"ALTER ROLE arc_runtime LOGIN PASSWORD {quoted_password} NOSUPERUSER NOBYPASSRLS")
    else:
        op.execute(f"CREATE ROLE arc_runtime LOGIN PASSWORD {quoted_password} NOSUPERUSER NOBYPASSRLS")
    database_name = bind.execute(sa.text("SELECT current_database()")).scalar_one()
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", database_name):
        raise RuntimeError("Unexpected database identifier")
    migration_role = bind.execute(sa.text("SELECT current_user")).scalar_one()
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", migration_role):
        raise RuntimeError("Unexpected migration role")
    op.execute(f'GRANT CONNECT ON DATABASE "{database_name}" TO arc_runtime')
    op.execute("GRANT USAGE ON SCHEMA public TO arc_runtime")
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO arc_runtime")
    op.execute("GRANT USAGE, SELECT, UPDATE ON ALL SEQUENCES IN SCHEMA public TO arc_runtime")
    op.execute(f'ALTER DEFAULT PRIVILEGES FOR ROLE "{migration_role}" IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO arc_runtime')
    op.execute(f'ALTER DEFAULT PRIVILEGES FOR ROLE "{migration_role}" IN SCHEMA public GRANT USAGE, SELECT, UPDATE ON SEQUENCES TO arc_runtime')

    for table in TENANT_TABLES:
        op.execute(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY')
        op.execute(f'ALTER TABLE "{table}" FORCE ROW LEVEL SECURITY')
        op.execute(
            f"CREATE POLICY tenant_workspace_isolation ON \"{table}\" "
            "USING (workspace_id = current_setting('arc.workspace_id', true)) "
            "WITH CHECK (workspace_id = current_setting('arc.workspace_id', true))"
        )


def downgrade() -> None:
    if op.get_bind().dialect.name != "postgresql":
        return
    for table in reversed(TENANT_TABLES):
        op.execute(f'DROP POLICY IF EXISTS tenant_workspace_isolation ON "{table}"')
        op.execute(f'ALTER TABLE "{table}" NO FORCE ROW LEVEL SECURITY')
        op.execute(f'ALTER TABLE "{table}" DISABLE ROW LEVEL SECURITY')
