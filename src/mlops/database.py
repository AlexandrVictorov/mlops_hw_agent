import os
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

DATABASE_URL = URL.create(drivername='postgresql+psycopg', username=os.environ['DB_USER'], password=os.environ['DB_PASSWORD'], host=os.environ['DB_HOST'], port=int(os.environ.get('DB_PORT','5432')), database=os.environ['DB_NAME'])
engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_size=5, max_overflow=5, connect_args={'connect_timeout':5})

def check_database():
    with engine.connect() as connection:
        return connection.execute(text('SELECT 1')).scalar_one() == 1

def check_pgvector():
    with engine.connect() as connection:
        return bool(connection.execute(text("SELECT EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'vector')")).scalar_one())
