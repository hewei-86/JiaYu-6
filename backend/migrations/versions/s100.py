import sqlalchemy as sa
from alembic import op

revision = 's100'
down_revision = None


def upgrade():
    existing = sa.inspect(op.get_bind())
    def create(name, *args, **kwargs):
        if not existing.has_table(name):
            op.create_table(name, *args, **kwargs)
    def index(name, table, *args, **kwargs):
        if not any(i['name'] == name for i in existing.get_indexes(table)):
            op.create_index(name, table, *args, **kwargs)
    for table, name, kind in [('posts','images',sa.JSON),('gel_colors','is_new',sa.Boolean)]:
        if existing.has_table(table) and name not in {c['name'] for c in existing.get_columns(table)}:
            op.add_column(table, sa.Column(name,kind))
    # Snapshot before Stage 1
    create('admin_users',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('username', sa.String(length=60), nullable=False),
    sa.Column('password_hash', sa.String(length=500), nullable=False),
    sa.Column('display_name', sa.String(length=80), nullable=False),
    sa.Column('status', sa.String(length=20), nullable=False),
    sa.Column('last_login_at', sa.DateTime(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    index(op.f('ix_admin_users_username'), 'admin_users', ['username'], unique=True)
    create('gel_colors',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('brand', sa.String(length=40), nullable=False),
    sa.Column('code', sa.String(length=30), nullable=False),
    sa.Column('name', sa.String(length=60), nullable=False),
    sa.Column('hex', sa.String(length=10), nullable=False),
    sa.Column('color_family', sa.String(length=30), nullable=False),
    sa.Column('finish', sa.String(length=20), nullable=False),
    sa.Column('image_key', sa.String(length=200), nullable=True),
    sa.Column('status', sa.String(length=20), nullable=False),
    sa.Column('sort_order', sa.Integer(), nullable=False),
    sa.Column('is_new', sa.Boolean(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    index(op.f('ix_gel_colors_code'), 'gel_colors', ['code'], unique=True)
    index(op.f('ix_gel_colors_color_family'), 'gel_colors', ['color_family'], unique=False)
    index(op.f('ix_gel_colors_status'), 'gel_colors', ['status'], unique=False)
    create('sms_challenges',
    sa.Column('phone', sa.String(length=11), nullable=False),
    sa.Column('nonce', sa.String(length=32), nullable=False),
    sa.Column('digest', sa.String(length=64), nullable=False),
    sa.Column('sent_at', sa.DateTime(), nullable=False),
    sa.Column('expires_at', sa.DateTime(), nullable=False),
    sa.Column('attempts', sa.Integer(), nullable=False),
    sa.Column('ready', sa.Boolean(), nullable=False),
    sa.PrimaryKeyConstraint('phone')
    )
    create('sms_send_limits',
    sa.Column('key', sa.String(length=96), nullable=False),
    sa.Column('count', sa.Integer(), nullable=False),
    sa.PrimaryKeyConstraint('key')
    )
    create('users',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('nickname', sa.String(length=40), nullable=False),
    sa.Column('handle', sa.String(length=64), nullable=False),
    sa.Column('avatar_url', sa.String(length=500), nullable=True),
    sa.Column('bio', sa.String(length=200), nullable=False),
    sa.Column('status', sa.String(length=20), nullable=False),
    sa.Column('generation_quota', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    index(op.f('ix_users_handle'), 'users', ['handle'], unique=True)
    index(op.f('ix_users_status'), 'users', ['status'], unique=False)
    create('assistant_threads',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('title', sa.String(length=120), nullable=False),
    sa.Column('status', sa.String(length=20), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    index(op.f('ix_assistant_threads_user_id'), 'assistant_threads', ['user_id'], unique=False)
    create('audit_logs',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('admin_id', sa.Integer(), nullable=False),
    sa.Column('action', sa.String(length=80), nullable=False),
    sa.Column('target_type', sa.String(length=40), nullable=False),
    sa.Column('target_id', sa.String(length=80), nullable=False),
    sa.Column('before_json', sa.JSON(), nullable=True),
    sa.Column('after_json', sa.JSON(), nullable=True),
    sa.Column('ip', sa.String(length=80), nullable=False),
    sa.Column('user_agent', sa.String(length=500), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['admin_id'], ['admin_users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    index(op.f('ix_audit_logs_action'), 'audit_logs', ['action'], unique=False)
    index(op.f('ix_audit_logs_admin_id'), 'audit_logs', ['admin_id'], unique=False)
    index(op.f('ix_audit_logs_created_at'), 'audit_logs', ['created_at'], unique=False)
    create('conversations',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_low_id', sa.Integer(), nullable=False),
    sa.Column('user_high_id', sa.Integer(), nullable=False),
    sa.Column('last_message', sa.String(length=200), nullable=False),
    sa.Column('last_message_at', sa.DateTime(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['user_high_id'], ['users.id'], ),
    sa.ForeignKeyConstraint(['user_low_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('user_low_id', 'user_high_id', name='uq_conversation_pair')
    )
    index(op.f('ix_conversations_last_message_at'), 'conversations', ['last_message_at'], unique=False)
    index(op.f('ix_conversations_user_high_id'), 'conversations', ['user_high_id'], unique=False)
    index(op.f('ix_conversations_user_low_id'), 'conversations', ['user_low_id'], unique=False)
    create('follows',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('follower_id', sa.Integer(), nullable=False),
    sa.Column('following_id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['follower_id'], ['users.id'], ),
    sa.ForeignKeyConstraint(['following_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('follower_id', 'following_id', name='uq_follow_pair')
    )
    index(op.f('ix_follows_follower_id'), 'follows', ['follower_id'], unique=False)
    index(op.f('ix_follows_following_id'), 'follows', ['following_id'], unique=False)
    create('looks',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=80), nullable=False),
    sa.Column('subtitle', sa.String(length=120), nullable=False),
    sa.Column('shape', sa.String(length=20), nullable=False),
    sa.Column('nails', sa.JSON(), nullable=False),
    sa.Column('cover_url', sa.String(length=500), nullable=True),
    sa.Column('status', sa.String(length=20), nullable=False),
    sa.Column('source', sa.String(length=20), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    index(op.f('ix_looks_status'), 'looks', ['status'], unique=False)
    index(op.f('ix_looks_user_id'), 'looks', ['user_id'], unique=False)
    create('membership_orders',
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('price_cents', sa.Integer(), nullable=False),
    sa.Column('duration_days', sa.Integer(), nullable=False),
    sa.Column('tryon_allowance', sa.Integer(), nullable=False),
    sa.Column('remaining_tryons', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('paid_at', sa.DateTime(), nullable=True),
    sa.Column('expires_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    index(op.f('ix_membership_orders_user_id'), 'membership_orders', ['user_id'], unique=False)
    create('phone_passwords',
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('password_hash', sa.String(length=255), nullable=False),
    sa.Column('version', sa.String(length=32), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('user_id')
    )
    create('reports',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('reporter_user_id', sa.Integer(), nullable=False),
    sa.Column('target_type', sa.String(length=20), nullable=False),
    sa.Column('target_id', sa.Integer(), nullable=False),
    sa.Column('reason', sa.String(length=500), nullable=False),
    sa.Column('status', sa.String(length=20), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('handled_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['reporter_user_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    index(op.f('ix_reports_reporter_user_id'), 'reports', ['reporter_user_id'], unique=False)
    index(op.f('ix_reports_status'), 'reports', ['status'], unique=False)
    create('salon_merchants',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('owner_id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=80), nullable=False),
    sa.Column('kind', sa.String(length=20), nullable=False),
    sa.Column('area', sa.String(length=100), nullable=False),
    sa.Column('specialties', sa.String(length=200), nullable=False),
    sa.Column('portfolio_url', sa.String(length=500), nullable=False),
    sa.Column('poi_id', sa.String(length=64), nullable=True),
    sa.Column('price_note', sa.String(length=80), nullable=False),
    sa.Column('status', sa.String(length=20), nullable=False),
    sa.Column('review_note', sa.String(length=200), nullable=False),
    sa.ForeignKeyConstraint(['owner_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('owner_id'),
    sa.UniqueConstraint('poi_id')
    )
    index(op.f('ix_salon_merchants_status'), 'salon_merchants', ['status'], unique=False)
    create('tryon_jobs',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('hand_asset_url', sa.String(length=500), nullable=True),
    sa.Column('reference_asset_url', sa.String(length=500), nullable=True),
    sa.Column('look_snapshot', sa.JSON(), nullable=False),
    sa.Column('fidelity_settings', sa.JSON(), nullable=False),
    sa.Column('status', sa.String(length=20), nullable=False),
    sa.Column('provider', sa.String(length=40), nullable=False),
    sa.Column('provider_job_id', sa.String(length=200), nullable=True),
    sa.Column('result_asset_url', sa.String(length=500), nullable=True),
    sa.Column('error_message', sa.Text(), nullable=True),
    sa.Column('quota_charged', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('started_at', sa.DateTime(), nullable=True),
    sa.Column('finished_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    index(op.f('ix_tryon_jobs_status'), 'tryon_jobs', ['status'], unique=False)
    index(op.f('ix_tryon_jobs_user_id'), 'tryon_jobs', ['user_id'], unique=False)
    create('user_identities',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('provider', sa.String(length=20), nullable=False),
    sa.Column('openid', sa.String(length=128), nullable=True),
    sa.Column('unionid', sa.String(length=128), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('provider', 'openid', name='uq_identity_provider_openid')
    )
    index(op.f('ix_user_identities_user_id'), 'user_identities', ['user_id'], unique=False)
    create('assistant_messages',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('thread_id', sa.Integer(), nullable=False),
    sa.Column('role', sa.String(length=20), nullable=False),
    sa.Column('content', sa.Text(), nullable=False),
    sa.Column('cards', sa.JSON(), nullable=False),
    sa.Column('sources', sa.JSON(), nullable=False),
    sa.Column('token_count', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['thread_id'], ['assistant_threads.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    index(op.f('ix_assistant_messages_thread_id'), 'assistant_messages', ['thread_id'], unique=False)
    create('look_client_keys',
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('client_key', sa.String(length=96), nullable=False),
    sa.Column('look_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['look_id'], ['looks.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('user_id', 'client_key'),
    sa.UniqueConstraint('look_id')
    )
    create('membership_sandbox_trades',
    sa.Column('order_id', sa.String(length=32), nullable=False),
    sa.Column('trade_no', sa.String(length=64), nullable=True),
    sa.Column('closed_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['order_id'], ['membership_orders.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('order_id'),
    sa.UniqueConstraint('trade_no')
    )
    create('post_drafts',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('title', sa.String(length=80), nullable=False),
    sa.Column('caption', sa.Text(), nullable=False),
    sa.Column('tags', sa.JSON(), nullable=False),
    sa.Column('images', sa.JSON(), nullable=False),
    sa.Column('look_id', sa.Integer(), nullable=True),
    sa.Column('ai_job_id', sa.Integer(), nullable=True),
    sa.Column('source', sa.String(length=20), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['ai_job_id'], ['tryon_jobs.id'], ),
    sa.ForeignKeyConstraint(['look_id'], ['looks.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    index(op.f('ix_post_drafts_created_at'), 'post_drafts', ['created_at'], unique=False)
    index(op.f('ix_post_drafts_user_id'), 'post_drafts', ['user_id'], unique=False)
    create('posts',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('look_id', sa.Integer(), nullable=False),
    sa.Column('title', sa.String(length=80), nullable=False),
    sa.Column('caption', sa.Text(), nullable=False),
    sa.Column('tags', sa.JSON(), nullable=False),
    sa.Column('cover_url', sa.String(length=500), nullable=True),
    sa.Column('images', sa.JSON(), nullable=False),
    sa.Column('status', sa.String(length=20), nullable=False),
    sa.Column('visibility', sa.String(length=20), nullable=False),
    sa.Column('featured', sa.Boolean(), nullable=False),
    sa.Column('like_count', sa.Integer(), nullable=False),
    sa.Column('comment_count', sa.Integer(), nullable=False),
    sa.Column('favorite_count', sa.Integer(), nullable=False),
    sa.Column('embedding_status', sa.String(length=20), nullable=False),
    sa.Column('indexed_at', sa.DateTime(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['look_id'], ['looks.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    index(op.f('ix_posts_created_at'), 'posts', ['created_at'], unique=False)
    index(op.f('ix_posts_embedding_status'), 'posts', ['embedding_status'], unique=False)
    index(op.f('ix_posts_look_id'), 'posts', ['look_id'], unique=False)
    index(op.f('ix_posts_status'), 'posts', ['status'], unique=False)
    index(op.f('ix_posts_user_id'), 'posts', ['user_id'], unique=False)
    create('tryon_diagnostics',
    sa.Column('job_id', sa.Integer(), nullable=False),
    sa.Column('attempts', sa.Integer(), nullable=True),
    sa.Column('quota_source', sa.String(length=20), nullable=True),
    sa.Column('refunded_at', sa.DateTime(), nullable=True),
    sa.Column('failure_code', sa.String(length=40), nullable=True),
    sa.ForeignKeyConstraint(['job_id'], ['tryon_jobs.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('job_id')
    )
    create('tryon_feedback',
    sa.Column('job_id', sa.Integer(), nullable=False),
    sa.Column('reason', sa.String(length=24), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['job_id'], ['tryon_jobs.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('job_id')
    )
    create('tryon_heartbeats',
    sa.Column('job_id', sa.Integer(), nullable=False),
    sa.Column('renewed_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['job_id'], ['tryon_jobs.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('job_id')
    )
    create('tryon_membership_charges',
    sa.Column('job_id', sa.Integer(), nullable=False),
    sa.Column('order_id', sa.String(length=32), nullable=False),
    sa.ForeignKeyConstraint(['job_id'], ['tryon_jobs.id'], ),
    sa.ForeignKeyConstraint(['order_id'], ['membership_orders.id'], ),
    sa.PrimaryKeyConstraint('job_id')
    )
    index(op.f('ix_tryon_membership_charges_order_id'), 'tryon_membership_charges', ['order_id'], unique=False)
    create('tryon_request_keys',
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('request_key', sa.String(length=80), nullable=False),
    sa.Column('job_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['job_id'], ['tryon_jobs.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('user_id', 'request_key'),
    sa.UniqueConstraint('job_id')
    )
    create('comments',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('post_id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('content', sa.Text(), nullable=False),
    sa.Column('status', sa.String(length=20), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['post_id'], ['posts.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    index(op.f('ix_comments_post_id'), 'comments', ['post_id'], unique=False)
    index(op.f('ix_comments_status'), 'comments', ['status'], unique=False)
    index(op.f('ix_comments_user_id'), 'comments', ['user_id'], unique=False)
    create('community_index_points',
    sa.Column('post_id', sa.Integer(), nullable=False),
    sa.Column('collection', sa.String(length=64), nullable=False),
    sa.Column('point_id', sa.String(length=36), nullable=False),
    sa.ForeignKeyConstraint(['post_id'], ['posts.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('post_id', 'collection')
    )
    create('direct_messages',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('conversation_id', sa.Integer(), nullable=False),
    sa.Column('sender_id', sa.Integer(), nullable=False),
    sa.Column('kind', sa.String(length=20), nullable=False),
    sa.Column('content', sa.Text(), nullable=False),
    sa.Column('post_id', sa.Integer(), nullable=True),
    sa.Column('read_at', sa.DateTime(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['conversation_id'], ['conversations.id'], ),
    sa.ForeignKeyConstraint(['post_id'], ['posts.id'], ),
    sa.ForeignKeyConstraint(['sender_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    index(op.f('ix_direct_messages_conversation_id'), 'direct_messages', ['conversation_id'], unique=False)
    index(op.f('ix_direct_messages_created_at'), 'direct_messages', ['created_at'], unique=False)
    index(op.f('ix_direct_messages_sender_id'), 'direct_messages', ['sender_id'], unique=False)
    create('draft_client_keys',
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('client_key', sa.String(length=96), nullable=False),
    sa.Column('draft_id', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['draft_id'], ['post_drafts.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('user_id', 'client_key')
    )
    index(op.f('ix_draft_client_keys_draft_id'), 'draft_client_keys', ['draft_id'], unique=False)
    create('favorites',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('post_id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['post_id'], ['posts.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('user_id', 'post_id', name='uq_favorite_user_post')
    )
    index(op.f('ix_favorites_post_id'), 'favorites', ['post_id'], unique=False)
    index(op.f('ix_favorites_user_id'), 'favorites', ['user_id'], unique=False)
    create('likes',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('post_id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['post_id'], ['posts.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('user_id', 'post_id', name='uq_like_user_post')
    )
    index(op.f('ix_likes_post_id'), 'likes', ['post_id'], unique=False)
    index(op.f('ix_likes_user_id'), 'likes', ['user_id'], unique=False)
    create('salon_consultations',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('customer_id', sa.Integer(), nullable=False),
    sa.Column('merchant_id', sa.Integer(), nullable=False),
    sa.Column('request_key', sa.String(length=64), nullable=False),
    sa.Column('post_id', sa.Integer(), nullable=True),
    sa.Column('reference_title', sa.String(length=160), nullable=False),
    sa.Column('preferred_date', sa.Date(), nullable=True),
    sa.Column('budget', sa.Integer(), nullable=True),
    sa.Column('removal', sa.Boolean(), nullable=False),
    sa.Column('notes', sa.String(length=500), nullable=False),
    sa.Column('status', sa.String(length=20), nullable=False),
    sa.Column('close_reason', sa.String(length=200), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['customer_id'], ['users.id'], ),
    sa.ForeignKeyConstraint(['merchant_id'], ['salon_merchants.id'], ),
    sa.ForeignKeyConstraint(['post_id'], ['posts.id'], ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('customer_id', 'request_key')
    )
    index(op.f('ix_salon_consultations_customer_id'), 'salon_consultations', ['customer_id'], unique=False)
    index(op.f('ix_salon_consultations_merchant_id'), 'salon_consultations', ['merchant_id'], unique=False)
    create('tryon_publications',
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('job_id', sa.Integer(), nullable=False),
    sa.Column('request_key', sa.String(length=100), nullable=False),
    sa.Column('post_id', sa.Integer(), nullable=False),
    sa.Column('draft_id', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['job_id'], ['tryon_jobs.id'], ),
    sa.ForeignKeyConstraint(['post_id'], ['posts.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('user_id', 'job_id', 'request_key'),
    sa.UniqueConstraint('post_id')
    )
    index(op.f('ix_tryon_publications_draft_id'), 'tryon_publications', ['draft_id'], unique=False)
    create('salon_quotes',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('consultation_id', sa.Integer(), nullable=False),
    sa.Column('price_min', sa.Integer(), nullable=False),
    sa.Column('price_max', sa.Integer(), nullable=False),
    sa.Column('duration', sa.Integer(), nullable=False),
    sa.Column('start_at', sa.DateTime(), nullable=False),
    sa.Column('note', sa.String(length=240), nullable=False),
    sa.ForeignKeyConstraint(['consultation_id'], ['salon_consultations.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    index(op.f('ix_salon_quotes_consultation_id'), 'salon_quotes', ['consultation_id'], unique=False)
    create('salon_reserved_times',
    sa.Column('merchant_id', sa.Integer(), nullable=False),
    sa.Column('start_at', sa.DateTime(), nullable=False),
    sa.Column('consultation_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['consultation_id'], ['salon_consultations.id'], ),
    sa.ForeignKeyConstraint(['merchant_id'], ['salon_merchants.id'], ),
    sa.PrimaryKeyConstraint('merchant_id', 'start_at')
    )
    index(op.f('ix_salon_reserved_times_consultation_id'), 'salon_reserved_times', ['consultation_id'], unique=False)
    # ### end Alembic commands ###

def downgrade():
    # Existing installations share the baseline. Never drop their tables.
    return
