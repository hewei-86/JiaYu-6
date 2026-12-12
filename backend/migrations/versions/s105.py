from alembic import op
import sqlalchemy as sa

revision = 's105'
down_revision = 's103'


def upgrade():
    if not sa.inspect(op.get_bind()).has_table('assistant_requests'):
        op.create_table('assistant_requests',
            sa.Column('thread_id',sa.Integer,sa.ForeignKey('assistant_threads.id'),primary_key=True),
            sa.Column('client_msg_id',sa.String(96),primary_key=True),
            sa.Column('seq',sa.Integer,nullable=False),
            sa.Column('digest',sa.String(64),nullable=False),
            sa.Column('status',sa.String(20),nullable=False),
            sa.Column('model_request_id',sa.String(64),nullable=False),
            sa.Column('attempts',sa.Integer,nullable=False,server_default='1'),
            sa.Column('failure',sa.String(80)),
            sa.Column('started_at',sa.DateTime,nullable=False),
            sa.Column('question_id',sa.Integer),
            sa.Column('answer_id',sa.Integer),
            sa.UniqueConstraint('thread_id','seq'))


def downgrade():
    # Preserve the ledger and completed message references on application rollback.
    return
