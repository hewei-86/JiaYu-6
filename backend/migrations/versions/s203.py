from alembic import op
import sqlalchemy as sa

revision='s203'
down_revision='s201'


def upgrade():
    if not sa.inspect(op.get_bind()).has_table('index_outbox'):
        op.create_table('index_outbox',
            sa.Column('id',sa.Integer,primary_key=True),
            sa.Column('post_id',sa.Integer),
            sa.Column('obsolete',sa.JSON),
            sa.Column('collection',sa.String(64)),
            sa.Column('due',sa.DateTime,nullable=False),
            sa.Column('lease',sa.String(32)),
            sa.Column('attempts',sa.Integer,nullable=False,server_default='0'),
            sa.Column('error',sa.String(100)))
        op.create_index('ix_index_due','index_outbox',['due','id'])
        op.create_index('ix_index_post','index_outbox',['post_id'])
        op.execute("INSERT INTO index_outbox (post_id,due) SELECT id,CURRENT_TIMESTAMP FROM posts WHERE embedding_status IN ('pending','failed')")


def downgrade():
    # Never discard queued work during application rollback.
    return
