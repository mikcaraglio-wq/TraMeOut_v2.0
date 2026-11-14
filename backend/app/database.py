"""Database connection setup.

SQLAlchemy is an ORM: it lets us work with Python classes
instead of writing raw SQL.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# SQLite stores everything in a single file, created next to where the server runs.
DATABASE_URL = "sqlite:///./TraMeOut.db"

# The "engine" is the actual connection to the database.
# check_same_thread=False is needed for SQLite because FastAPI
# may use different threads for the same request.
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})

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
