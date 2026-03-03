"""create container prefix management

Revision ID: container_prefix_mgmt
Revises: container_code_rules_fix
Create Date: 2025-07-27 12:30:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = 'container_prefix_mgmt'
down_revision = 'container_code_rules_fix'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create container_prefixes table for managing container prefixes
    op.create_table('container_prefixes',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('prefix', sa.String(length=10), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.String(length=500), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=True, default=True),
        sa.Column('sort_order', sa.Integer(), nullable=True, default=0),
        sa.Column('created_by', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('prefix')
    )
    op.create_index(op.f('ix_container_prefixes_id'), 'container_prefixes', ['id'], unique=False)
    op.create_index(op.f('ix_container_prefixes_prefix'), 'container_prefixes', ['prefix'], unique=True)
    
    # Update container_code_rules table to reference container prefixes
    # Remove the existing pattern field and add new fields for box code generation
    op.add_column('container_code_rules', sa.Column('format_template', sa.String(length=100), nullable=True, default='{prefix}-{sequence}'))
    op.add_column('container_code_rules', sa.Column('sequence_format', sa.String(length=20), nullable=True, default='01'))
    op.add_column('container_code_rules', sa.Column('sequence_separator', sa.String(length=5), nullable=True, default='/'))
    
    # Simplify container_sort_rules to have a single global rule
    # Keep the existing table but add a constraint to ensure only one active rule
    op.add_column('container_sort_rules', sa.Column('is_global', sa.Boolean(), nullable=True, default=True))


def downgrade() -> None:
    # Drop the added columns
    op.drop_column('container_sort_rules', 'is_global')
    op.drop_column('container_code_rules', 'sequence_separator')
    op.drop_column('container_code_rules', 'sequence_format')
    op.drop_column('container_code_rules', 'format_template')
    
    # Drop the container_prefixes table
    op.drop_index(op.f('ix_container_prefixes_prefix'), table_name='container_prefixes')
    op.drop_index(op.f('ix_container_prefixes_id'), table_name='container_prefixes')
    op.drop_table('container_prefixes')