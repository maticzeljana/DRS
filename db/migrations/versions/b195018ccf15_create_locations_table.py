"""create locations table

Revision ID: b195018ccf15
Revises: a29548c31cae
Create Date: 2026-12-16 10:00:39.861798

"""
from alembic import op
import sqlalchemy as sa



revision = 'b195018ccf15'
down_revision = 'a29548c31cae'
branch_labels = None
depends_on = None


def upgrade():
   
    op.create_table('locations',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('author_id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=150), nullable=False),
    sa.Column('latitude', sa.Float(), nullable=False),
    sa.Column('longitude', sa.Float(), nullable=False),
    sa.Column('water_type', sa.String(length=30), nullable=False),
    sa.Column('target_fish', sa.JSON(), nullable=False),
    sa.Column('season', sa.String(length=50), nullable=False),
    sa.Column('time_of_day', sa.String(length=50), nullable=False),
    sa.Column('duration', sa.String(length=50), nullable=False),
    sa.Column('difficulty', sa.String(length=20), nullable=False),
    sa.Column('anglers_count', sa.Integer(), nullable=False),
    sa.Column('equipment', sa.Text(), nullable=False),
    sa.Column('technique', sa.Text(), nullable=False),
    sa.Column('image_url', sa.String(length=500), nullable=True),
    sa.Column('tags', sa.JSON(), nullable=False),
    sa.CheckConstraint('latitude BETWEEN -90 AND 90', name='ck_locations_latitude'),
    sa.CheckConstraint('longitude BETWEEN -180 AND 180', name='ck_locations_longitude'),
    sa.ForeignKeyConstraint(['author_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('locations', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_locations_author_id'), ['author_id'], unique=False)

   


def downgrade():
    
    with op.batch_alter_table('locations', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_locations_author_id'))

    op.drop_table('locations')
   
