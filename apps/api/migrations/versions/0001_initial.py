"""Create identity, dataset and experiment tables."""
import sqlalchemy as sa
from alembic import op

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "users",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("email", sa.String(254), nullable=False, unique=True),
        sa.Column("password", sa.String(255), nullable=False),
        sa.Column("motion", sa.String(12), nullable=False),
    )
    op.create_table(
        "workspaces",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
    )
    op.create_table(
        "workspace_members",
        sa.Column("workspace", sa.String(32), sa.ForeignKey("workspaces.id"), primary_key=True),
        sa.Column("user", sa.String(32), sa.ForeignKey("users.id"), primary_key=True),
        sa.Column("role", sa.String(20), nullable=False),
    )
    op.create_index("ix_workspace_members_user", "workspace_members", ["user"])
    op.create_table(
        "refresh_sessions",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("user", sa.String(32), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("csrf", sa.String(64), nullable=False),
        sa.Column("expires", sa.Integer, nullable=False),
    )
    op.create_index("ix_refresh_sessions_user", "refresh_sessions", ["user"])
    op.create_table(
        "datasets",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("workspace", sa.String(32), sa.ForeignKey("workspaces.id"), nullable=False),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("filetype", sa.String(4), nullable=False),
        sa.Column("metadata_json", sa.Text, nullable=False),
    )
    op.create_index("ix_datasets_workspace", "datasets", ["workspace"])
    op.create_table(
        "forecasting_runs",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("workspace", sa.String(32), sa.ForeignKey("workspaces.id"), nullable=False),
        sa.Column("dataset", sa.String(32), nullable=False),
        sa.Column("state", sa.String(20), nullable=False),
        sa.Column("result", sa.Text, nullable=False),
    )
    op.create_index("ix_forecasting_runs_workspace", "forecasting_runs", ["workspace"])


def downgrade():
    for table in ("forecasting_runs", "datasets", "refresh_sessions", "workspace_members", "workspaces", "users"):
        op.drop_table(table)
