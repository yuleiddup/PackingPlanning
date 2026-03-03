"""merge dc02 and factory_enum

Revision ID: 615fcc33ba87
Revises: add_factory_enum_001, dc02
Create Date: 2025-12-12 08:28:50.447136

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '615fcc33ba87'
down_revision = ('add_factory_enum_001', 'dc02')
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass