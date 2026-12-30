from alembic import context
from sqlalchemy import create_engine

from app.config import settings
from app.models import Base

with create_engine(settings.database_url("psycopg")).connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()
