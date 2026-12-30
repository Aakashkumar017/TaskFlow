"""Database engine, session factory and the FastAPI session dependency."""
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./taskflow.db")

# Hosted Postgres providers give "postgresql://" URLs; tell SQLAlchemy to use psycopg 3.
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)

is_sqlite = DATABASE_URL.startswith("sqlite")

engine = create_engine(
    DATABASE_URL,
    # SQLite objects to being shared across FastAPI's worker threads by default.
    connect_args={"check_same_thread": False} if is_sqlite else {},
    # Replace connections that a sleeping cloud database has closed.
    pool_pre_ping=True,
)

if is_sqlite:

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record):
        connection.execute("PRAGMA foreign_keys=ON")


SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    """Give each request its own session and always close it."""
    with SessionLocal() as session:
        yield session
