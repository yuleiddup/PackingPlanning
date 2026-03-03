"""add_published_at_to_packing_plans

Revision ID: d22e357e909c
Revises: 0cba7072da89
Create Date: 2025-11-14 13:56:24.241010

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'd22e357e909c'
down_revision = '0cba7072da89'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add published_at column to packing_plans table
    op.add_column('packing_plans', sa.Column('published_at', sa.DateTime(), nullable=True))

    # Backfill existing published plans with created_at value
    op.execute("""
        UPDATE packing_plans
        SET published_at = created_at
        WHERE status = 'published' AND published_at IS NULL
    """)

    # Add index on published_at for query optimization
    op.create_index('idx_packing_plans_published_at', 'packing_plans', ['published_at'])


def downgrade() -> None:
    # Drop the index
    op.drop_index('idx_packing_plans_published_at', table_name='packing_plans')

    # Drop the column
    op.drop_column('packing_plans', 'published_at')