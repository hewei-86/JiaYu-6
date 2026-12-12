from alembic import op
import sqlalchemy as sa

revision = 's201'
down_revision = 's105'
INDEXES = {'assistant_threads': 'user_id status updated_at id', 'assistant_messages': 'thread_id id', 'looks': 'user_id updated_at id', 'direct_messages': 'conversation_id read_at sender_id', 'salon_quotes': 'consultation_id id', 'salon_consultations': 'merchant_id status id', 'posts': 'status visibility featured created_at id'}


def upgrade():
    inspector = sa.inspect(op.get_bind())
    for table, fields in INDEXES.items():
        name = 'ix_page_' + table
        if name not in {i['name'] for i in inspector.get_indexes(table)}:
            op.create_index(name, table, fields.split())


def downgrade():
    for table in reversed(INDEXES):
        op.drop_index('ix_page_' + table, table_name=table)
