"""Create single-use password reset storage."""
import sqlalchemy as sa
from alembic import op

revision = "0002_recovery"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "password_resets",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("user", sa.String(32), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("expires", sa.Integer, nullable=False),
    )
    op.create_index("ix_password_resets_user", "password_resets", ["user"])


def downgrade():
    op.drop_table("password_resets")
