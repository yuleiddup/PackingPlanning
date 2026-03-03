"""merge add_created_by and workflow_fields

Revision ID: merge_heads_001
Revises: add_created_by_001, wf001_workflow_fields
Create Date: 2025-12-10

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'merge_heads_001'
down_revision = ('add_created_by_001', 'wf001_workflow_fields')
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
