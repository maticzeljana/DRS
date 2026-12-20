"""merge role requests and main migration heads

Revision ID: 5746d2fa43a5
Revises: 584f57ba5fa6, c9cb04c7f739
Create Date: 2026-12-20 03:10:17.956334

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '5746d2fa43a5'
down_revision = ('584f57ba5fa6', 'c9cb04c7f739')
branch_labels = None
depends_on = None


def upgrade():
    pass


def downgrade():
    pass
