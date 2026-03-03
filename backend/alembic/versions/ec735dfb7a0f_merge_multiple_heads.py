"""merge_multiple_heads

Revision ID: ec735dfb7a0f
Revises: 37e99fb327b2, add_import_history_001, perf_indexes_001
Create Date: 2025-11-06 08:17:45.656036

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'ec735dfb7a0f'
down_revision = ('37e99fb327b2', 'add_import_history_001', 'perf_indexes_001')
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass