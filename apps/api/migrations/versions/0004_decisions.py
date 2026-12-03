"""Persist scenario and recommendation decisions."""
import sqlalchemy as sa
from alembic import op

revision = "0004_decisions"
down_revision = "0003_audit"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "decision_records",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("workspace", sa.String(32), sa.ForeignKey("workspaces.id"), nullable=False),
        sa.Column("dataset", sa.String(32), nullable=False),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("payload", sa.Text, nullable=False),
        sa.Column("created_at", sa.String(40), nullable=False),
    )
    op.create_index("ix_decision_records_workspace", "decision_records", ["workspace"])


def downgrade():
    op.drop_table("decision_records")
