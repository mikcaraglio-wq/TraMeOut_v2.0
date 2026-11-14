"""Shared test setup. pytest loads this file automatically.

A "fixture" is a function that prepares something a test needs. A test
asks for it simply by naming it as a parameter: `def test_x(db): ...`
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
# Note: importing app.main also runs create_all on the REAL database file,
# which only creates missing tables. Harmless, but good to know.
from app.main import app


@pytest.fixture
def db():
    """A brand-new, empty, in-memory database for ONE test."""
    # "sqlite://" (no file name) = in memory. StaticPool makes every
    # connection share the same in-memory database; without it each
    # connection would see its own empty one.
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, autoflush=False)()
    try:
        yield session  # the test runs here
    finally:
        session.close()  # cleanup runs after the test, even if it failed
        engine.dispose()


@pytest.fixture
def client(db):
    """A fake browser that calls our API, wired to the test database."""

    def override_get_db():
        yield db

    # Whenever an endpoint asks for get_db, give it the test database.
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()  # leave the app as we found it
