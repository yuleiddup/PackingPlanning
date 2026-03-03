"""add_material_notes_field

Revision ID: 80982489bc10
Revises: container_prefix_mgmt
Create Date: 2025-07-30 21:15:05.935792

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '80982489bc10'
down_revision = 'container_prefix_mgmt'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add notes column to materials table
    op.add_column('materials', sa.Column('notes', sa.Text(), nullable=True))


def downgrade() -> None:
    # Remove notes column from materials table
    op.drop_column('materials', 'notes')