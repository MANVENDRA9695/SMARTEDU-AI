"""Initial SMARTEDU-AI database schema.

Revision ID: 0_initial_smartedu
Revises:
"""
from alembic import op

revision = "0_initial_smartedu"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    from app.database.database import Base
    import app.models.models
    Base.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    from app.database.database import Base
    import app.models.models
    Base.metadata.drop_all(bind=op.get_bind())
