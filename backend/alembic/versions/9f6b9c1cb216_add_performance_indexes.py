"""add_performance_indexes

Revision ID: 9f6b9c1cb216
Revises: a1cda9db8c41
Create Date: 2025-10-20 16:42:30.321220

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '9f6b9c1cb216'
down_revision = 'a1cda9db8c41'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add indexes on foreign keys for improved query performance
    op.create_index('idx_materials_project_id', 'materials', ['project_id'])
    op.create_index('idx_containers_plan_id', 'containers', ['plan_id'])
    op.create_index('idx_assignments_plan_id', 'material_assignments', ['plan_id'])
    op.create_index('idx_assignments_container_id', 'material_assignments', ['container_id'])
    op.create_index('idx_assignments_material_id', 'material_assignments', ['material_id'])
    op.create_index('idx_plans_project_id', 'packing_plans', ['project_id'])
    op.create_index('idx_plans_status', 'packing_plans', ['status'])

    # Add composite index for common container queries
    op.create_index('idx_containers_plan_code', 'containers', ['plan_id', 'container_code'])


def downgrade() -> None:
    # Drop all created indexes
    op.drop_index('idx_containers_plan_code', 'containers')
    op.drop_index('idx_plans_status', 'packing_plans')
    op.drop_index('idx_plans_project_id', 'packing_plans')
    op.drop_index('idx_assignments_material_id', 'material_assignments')
    op.drop_index('idx_assignments_container_id', 'material_assignments')
    op.drop_index('idx_assignments_plan_id', 'material_assignments')
    op.drop_index('idx_containers_plan_id', 'containers')
    op.drop_index('idx_materials_project_id', 'materials')