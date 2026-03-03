"""add_material_snapshot_to_version_changes

Revision ID: a37f6fe3acdd
Revises: 615fcc33ba87
Create Date: 2025-12-15 16:38:35.216719

Add material_code and material_description snapshot fields to version_changes table.
These fields preserve material info when materials are deleted, enabling Excel export
to show deleted materials with strikethrough formatting.
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a37f6fe3acdd'
down_revision = '615fcc33ba87'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add material snapshot fields to preserve material info when material is deleted
    op.add_column('version_changes',
        sa.Column('material_code', sa.String(100), nullable=True, comment='Material code snapshot'))
    op.add_column('version_changes',
        sa.Column('material_description', sa.String(500), nullable=True, comment='Material description snapshot'))


def downgrade() -> None:
    op.drop_column('version_changes', 'material_description')
    op.drop_column('version_changes', 'material_code')
