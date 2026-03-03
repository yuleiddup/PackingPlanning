"""make_material_code_project_scoped

Revision ID: a1b2c3d4e5f6
Revises: 9f6b9c1cb216
Create Date: 2025-10-21 15:30:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a1b2c3d4e5f6'
down_revision = '9f6b9c1cb216'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Step 1: Drop the existing unique index on material_code
    # The actual index name in database is 'ix_materials_material_code'
    op.drop_index('ix_materials_material_code', table_name='materials')

    # Step 2: Create a composite unique constraint on (material_code, project_id)
    # This ensures materials are unique within a project, not globally
    op.create_unique_constraint(
        'uq_material_code_project',
        'materials',
        ['material_code', 'project_id']
    )

    # Step 3: Add a non-unique index on material_code for performance
    op.create_index('idx_materials_material_code', 'materials', ['material_code'], unique=False)


def downgrade() -> None:
    # Reverse the changes
    op.drop_index('idx_materials_material_code', table_name='materials')
    op.drop_constraint('uq_material_code_project', 'materials', type_='unique')

    # Recreate the original unique index on material_code
    op.create_index('ix_materials_material_code', 'materials', ['material_code'], unique=True)
