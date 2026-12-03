"""Persistent dataset ingestion jobs."""
from alembic import op
import sqlalchemy as sa

revision = "0005_ingestion"
down_revision = "0004_decisions"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("ingestion_jobs",
                    sa.Column("id", sa.String(32), primary_key=True),
                    sa.Column("workspace", sa.String(32), sa.ForeignKey("workspaces.id"), nullable=False),
                    sa.Column("state", sa.String(20), nullable=False),
                    sa.Column("payload", sa.Text(), nullable=False))
    op.create_index("ix_ingestion_jobs_workspace", "ingestion_jobs", ["workspace"])


def downgrade():
    op.drop_table("ingestion_jobs")
