from alembic import op
import sqlalchemy as sa

revision = 's103'
down_revision = 's100'


def upgrade():
    if 'version' not in {c['name'] for c in sa.inspect(op.get_bind()).get_columns('looks')}:
        op.add_column('looks',sa.Column('version',sa.Integer,nullable=False,server_default='1'))


def downgrade():
    # Keep revision counters across app rollback; previous code ignores them.
    return
