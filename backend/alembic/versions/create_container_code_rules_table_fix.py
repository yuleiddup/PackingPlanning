"""create container_code_rules table fix

Revision ID: container_code_rules_fix
Revises: e59126fd3eb6
Create Date: 2025-07-27 08:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = 'container_code_rules_fix'
down_revision = 'e59126fd3eb6'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create the container_code_rules table that the backend models expect
    op.create_table('container_code_rules',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('prefix_pattern', sa.String(length=50), nullable=True),
        sa.Column('number_format', sa.String(length=20), nullable=True, default='001'),
        sa.Column('separator', sa.String(length=10), nullable=True, default='-'),
        sa.Column('description', sa.String(length=500), nullable=True),
        sa.Column('is_default', sa.Boolean(), nullable=True, default=False),
        sa.Column('is_active', sa.Boolean(), nullable=True, default=True),
        sa.Column('created_by', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_container_code_rules_id'), 'container_code_rules', ['id'], unique=False)
    
    # Create the container_sort_rules table
    op.create_table('container_sort_rules',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('pattern', sa.String(length=200), nullable=False),
        sa.Column('priority', sa.Integer(), nullable=True, default=0),
        sa.Column('description', sa.String(length=500), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=True, default=True),
        sa.Column('created_by', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_container_sort_rules_id'), 'container_sort_rules', ['id'], unique=False)
    
    # Create the settings table
    op.create_table('settings',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('key', sa.String(length=100), nullable=False),
        sa.Column('value', sa.Text(), nullable=True),
        sa.Column('description', sa.String(length=500), nullable=True),
        sa.Column('setting_type', sa.Enum('CONTAINER_SORT_RULE', 'CONTAINER_CODE_RULE', 'SYSTEM_CONFIG', name='settingtype'), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=True, default=True),
        sa.Column('created_by', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_settings_id'), 'settings', ['id'], unique=False)
    op.create_index(op.f('ix_settings_key'), 'settings', ['key'], unique=True)
    
    # Create the packing_plan_versions table
    op.create_table('packing_plan_versions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('plan_id', sa.Integer(), nullable=False),
        sa.Column('version', sa.String(length=20), nullable=False),
        sa.Column('status', sa.Enum('DRAFT', 'PUBLISHED', name='versionstatus'), nullable=True, default='DRAFT'),
        sa.Column('upgrade_remark', sa.Text(), nullable=True),
        sa.Column('snapshot_data', sa.JSON(), nullable=True),
        sa.Column('created_by', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], ),
        sa.ForeignKeyConstraint(['plan_id'], ['packing_plans.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_packing_plan_versions_id'), 'packing_plan_versions', ['id'], unique=False)


def downgrade() -> None:
    # Drop the tables in reverse order
    op.drop_index(op.f('ix_packing_plan_versions_id'), table_name='packing_plan_versions')
    op.drop_table('packing_plan_versions')
    
    op.drop_index(op.f('ix_settings_key'), table_name='settings')
    op.drop_index(op.f('ix_settings_id'), table_name='settings')
    op.drop_table('settings')
    
    op.drop_index(op.f('ix_container_sort_rules_id'), table_name='container_sort_rules')
    op.drop_table('container_sort_rules')
    
    op.drop_index(op.f('ix_container_code_rules_id'), table_name='container_code_rules')
    op.drop_table('container_code_rules')