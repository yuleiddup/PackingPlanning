"""add_performance_indexes

Revision ID: perf_indexes_001
Revises: 80982489bc10
Create Date: 2025-01-23 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


# revision identifiers, used by Alembic.
revision = 'perf_indexes_001'
down_revision = '80982489bc10'
branch_labels = None
depends_on = None


def index_exists(table_name, index_name):
    """Check if an index exists"""
    bind = op.get_bind()
    inspector = inspect(bind)
    indexes = inspector.get_indexes(table_name)
    return any(idx['name'] == index_name for idx in indexes)


def upgrade() -> None:
    """Add database indexes for performance optimization"""

    # Materials table indexes
    # Note: material_code and category already have indexes from model definition
    # Adding plan_id index for faster plan-based queries
    if not index_exists('materials', 'idx_materials_plan_id'):
        op.create_index('idx_materials_plan_id', 'materials', ['project_id'], unique=False)

    # Composite index for common query patterns
    if not index_exists('materials', 'idx_materials_plan_category'):
        op.create_index('idx_materials_plan_category', 'materials', ['project_id', 'category'], unique=False)

    # Containers table indexes
    if not index_exists('containers', 'idx_containers_plan_id'):
        op.create_index('idx_containers_plan_id', 'containers', ['plan_id'], unique=False)
    if not index_exists('containers', 'idx_containers_container_code'):
        op.create_index('idx_containers_container_code', 'containers', ['container_code'], unique=False)

    # Composite index for plan + container_code queries
    if not index_exists('containers', 'idx_containers_plan_code'):
        op.create_index('idx_containers_plan_code', 'containers', ['plan_id', 'container_code'], unique=False)

    # Material assignments indexes
    if not index_exists('material_assignments', 'idx_assignments_plan_id'):
        op.create_index('idx_assignments_plan_id', 'material_assignments', ['plan_id'], unique=False)
    if not index_exists('material_assignments', 'idx_assignments_material_id'):
        op.create_index('idx_assignments_material_id', 'material_assignments', ['material_id'], unique=False)
    if not index_exists('material_assignments', 'idx_assignments_container_id'):
        op.create_index('idx_assignments_container_id', 'material_assignments', ['container_id'], unique=False)

    # Composite indexes for JOIN operations
    if not index_exists('material_assignments', 'idx_assignments_plan_material'):
        op.create_index('idx_assignments_plan_material', 'material_assignments', ['plan_id', 'material_id'], unique=False)
    if not index_exists('material_assignments', 'idx_assignments_plan_container'):
        op.create_index('idx_assignments_plan_container', 'material_assignments', ['plan_id', 'container_id'], unique=False)


def downgrade() -> None:
    """Remove performance indexes"""

    # Drop material assignments indexes
    if index_exists('material_assignments', 'idx_assignments_plan_container'):
        op.drop_index('idx_assignments_plan_container', table_name='material_assignments')
    if index_exists('material_assignments', 'idx_assignments_plan_material'):
        op.drop_index('idx_assignments_plan_material', table_name='material_assignments')
    if index_exists('material_assignments', 'idx_assignments_container_id'):
        op.drop_index('idx_assignments_container_id', table_name='material_assignments')
    if index_exists('material_assignments', 'idx_assignments_material_id'):
        op.drop_index('idx_assignments_material_id', table_name='material_assignments')
    if index_exists('material_assignments', 'idx_assignments_plan_id'):
        op.drop_index('idx_assignments_plan_id', table_name='material_assignments')

    # Drop containers indexes
    if index_exists('containers', 'idx_containers_plan_code'):
        op.drop_index('idx_containers_plan_code', table_name='containers')
    if index_exists('containers', 'idx_containers_container_code'):
        op.drop_index('idx_containers_container_code', table_name='containers')
    if index_exists('containers', 'idx_containers_plan_id'):
        op.drop_index('idx_containers_plan_id', table_name='containers')

    # Drop materials indexes
    if index_exists('materials', 'idx_materials_plan_category'):
        op.drop_index('idx_materials_plan_category', table_name='materials')
    if index_exists('materials', 'idx_materials_plan_id'):
        op.drop_index('idx_materials_plan_id', table_name='materials')
