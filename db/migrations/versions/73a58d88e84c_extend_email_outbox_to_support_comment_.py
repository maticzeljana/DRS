"""extend email outbox to support comment notifications

Revision ID: 73a58d88e84c
Revises: 63ebae6f7490
Create Date: 2027-01-02 07:59:41.131437

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '73a58d88e84c'
down_revision = '63ebae6f7490'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table(
        'role_request_emails',
        schema=None,
    ) as batch_op:
        batch_op.add_column(
            sa.Column('comment_id', sa.Integer(), nullable=True)
        )

        batch_op.alter_column(
            'role_request_id',
            existing_type=sa.Integer(),
            nullable=True,
        )

        batch_op.create_unique_constraint(
            'uq_role_request_emails_comment_id',
            ['comment_id'],
        )

        batch_op.create_foreign_key(
            'fk_role_request_emails_comment_id',
            'comments',
            ['comment_id'],
            ['id'],
            ondelete='CASCADE',
        )

        batch_op.create_check_constraint(
            'ck_role_request_emails_single_source',
            '(role_request_id IS NOT NULL AND comment_id IS NULL) '
            'OR (role_request_id IS NULL AND comment_id IS NOT NULL)',
        )


def downgrade():
    connection = op.get_bind()

    comment_emails = connection.execute(
        sa.text(
            'SELECT COUNT(*) FROM role_request_emails '
            'WHERE comment_id IS NOT NULL'
        )
    ).scalar_one()

    if comment_emails:
        raise RuntimeError(
            'Cannot downgrade while comment email records exist. '
            'Archive or remove them explicitly before downgrading.'
        )

    with op.batch_alter_table(
        'role_request_emails',
        schema=None,
    ) as batch_op:
        batch_op.drop_constraint(
            'ck_role_request_emails_single_source',
            type_='check',
        )

        batch_op.drop_constraint(
            'fk_role_request_emails_comment_id',
            type_='foreignkey',
        )

        batch_op.drop_constraint(
            'uq_role_request_emails_comment_id',
            type_='unique',
        )

        batch_op.alter_column(
            'role_request_id',
            existing_type=sa.Integer(),
            nullable=False,
        )

        batch_op.drop_column('comment_id')