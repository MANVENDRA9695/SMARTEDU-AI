"""Add coding activity source metadata.

Revision ID: 1_coding_source_metadata
Revises: 0_initial_smartedu
"""
from alembic import op
import sqlalchemy as sa

revision = "1_coding_source_metadata"
down_revision = "0_initial_smartedu"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {column["name"] for column in inspector.get_columns("coding_activity")}
    if "source_label" not in columns:
        op.add_column("coding_activity",
                      sa.Column("source_label", sa.String(length=100),
                                nullable=False, server_default="manually entered"))
    if "last_updated_at" not in columns:
        op.add_column("coding_activity",
                      sa.Column("last_updated_at", sa.DateTime(),
                                nullable=True))
        op.execute("UPDATE coding_activity SET last_updated_at = CURRENT_TIMESTAMP "
                   "WHERE last_updated_at IS NULL")


def downgrade() -> None:
    with op.batch_alter_table("coding_activity") as batch_op:
        batch_op.drop_column("last_updated_at")
        batch_op.drop_column("source_label")
