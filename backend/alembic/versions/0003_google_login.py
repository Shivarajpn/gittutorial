"""google login"""
from alembic import op
import sqlalchemy as sa
revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('users', sa.Column('google_sub', sa.String(length=255), nullable=True))
    op.create_unique_constraint('uq_users_google_sub', 'users', ['google_sub'])
    op.alter_column('users', 'password_hash', existing_type=sa.String(length=100), nullable=True)
    op.create_check_constraint(
        'ck_users_login_method', 'users', 'password_hash IS NOT NULL OR google_sub IS NOT NULL')


def downgrade() -> None:
    # Fails on purpose if Google-only accounts exist, instead of deleting them.
    op.drop_constraint('ck_users_login_method', 'users', type_='check')
    op.alter_column('users', 'password_hash', existing_type=sa.String(length=100), nullable=False)
    op.drop_constraint('uq_users_google_sub', 'users', type_='unique')
    op.drop_column('users', 'google_sub')
