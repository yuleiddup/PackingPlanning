"""add_deleted_by_and_deleted_at_to_packing_plans

Revision ID: a1cda9db8c41
Revises: 854ec4419d69
Create Date: 2025-08-04 13:30:45.211562

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a1cda9db8c41'
down_revision = '854ec4419d69'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add deleted_by column to packing_plans table
    op.add_column('packing_plans', sa.Column('deleted_by', sa.Integer(), nullable=True))
    # Add deleted_at column to packing_plans table
    op.add_column('packing_plans', sa.Column('deleted_at', sa.DateTime(), nullable=True))
    
    # Add foreign key constraint for deleted_by
    op.create_foreign_key(
        'fk_packing_plans_deleted_by_users',
        'packing_plans', 'users',
        ['deleted_by'], ['id']
    )


def downgrade() -> None:
    # Drop foreign key constraint first
    op.drop_constraint('fk_packing_plans_deleted_by_users', 'packing_plans', type_='foreignkey')
    # Drop columns
    op.drop_column('packing_plans', 'deleted_at')
    op.drop_column('packing_plans', 'deleted_by')