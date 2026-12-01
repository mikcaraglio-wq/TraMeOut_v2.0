"""Database connection setup.

SQLAlchemy is an ORM: it lets us work with Python classes
instead of writing raw SQL.
"""
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# Where is the database? We read it from an ENVIRONMENT VARIABLE, so the same
# code works on your laptop, inside Docker and in the cloud: only the
# variable changes, never the code. If the variable is not set we fall back
# to the old behaviour (a SQLite file next to where the server runs).
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./TraMeOut.db")

# check_same_thread=False is an option that only SQLite understands (FastAPI
# may use different threads for the same request). Other databases, like
# PostgreSQL later, would reject it, so we pass it only for SQLite.
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

# The "engine" is the actual connection to the database.
# pool_pre_ping=True: before reusing a pooled connection, send a tiny "are you
# still there?" query. A database server can close idle connections (and cloud
# databases do, e.g. when they go to sleep); without this the first request
# afterwards would fail with a "connection closed" error.
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)

# A "session" is a short conversation with the database
# (read, add, commit). We create one per HTTP request.
SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    """All our table classes (in models.py) inherit from this."""
    pass


def get_db():
    """FastAPI 'dependency': gives each request its own session
    and guarantees it is closed afterwards, even if an error occurs."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_session_factory():
    """Dependency that returns the FUNCTION creating database sessions.

    Why do we need it? A background download keeps running AFTER the HTTP
    response has been sent, when the request's own session (from get_db) is
    already closed. The job must open its own session, so the router asks
    for the factory. Tests replace it, like they replace get_db.
    """
    return SessionLocal
