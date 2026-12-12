from alembic import context
from app.db import Base, engine
from app import models, salon_models

def run(connection):
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()

connection = context.config.attributes.get('connection')
if connection is None:
    with engine.connect() as conn:
        run(conn)
else:
    run(connection)
