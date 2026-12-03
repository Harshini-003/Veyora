"""Create workspace audit events."""
import sqlalchemy as sa
from alembic import op

revision = "0003_audit"
down_revision = "0002_recovery"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "audit_events",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("workspace", sa.String(32), sa.ForeignKey("workspaces.id"), nullable=False),
        sa.Column("actor", sa.String(32), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("action", sa.String(40), nullable=False),
        sa.Column("subject", sa.String(254), nullable=False),
        sa.Column("created_at", sa.String(40), nullable=False),
    )
    op.create_index("ix_audit_events_workspace", "audit_events", ["workspace"])


def downgrade():
    op.drop_table("audit_events")
