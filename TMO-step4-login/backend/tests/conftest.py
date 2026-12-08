"""Shared test setup. pytest loads this file automatically.

A "fixture" is a function that prepares something a test needs. A test
asks for it simply by naming it as a parameter: `def test_x(db): ...`
"""
import os

# Tests call the API without logging in. This must be set BEFORE app.main is
# imported (below), because main.py checks the login settings at start-up.
# tests/test_auth.py switches login back ON to test it for real.
os.environ.setdefault("AUTH_DISABLED", "1")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db, get_session_factory
# Importing app.main also runs create_all on the REAL database file, which
# only creates missing tables. Harmless, but good to know.
from app.main import app
from app.services import download


@pytest.fixture(autouse=True)
def clean_download_registry():
    """autouse=True: runs for EVERY test without being requested.
    The download progress dictionary is global memory; without this,
    one test could see another test's leftovers."""
    download._statuses.clear()
    yield
    download._statuses.clear()


@pytest.fixture
def db():
    """A brand-new, empty, in-memory database for ONE test."""
    # "sqlite://" (no file name) = in memory. StaticPool makes every
    # connection share the same in-memory database.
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
        session.close()  # cleanup, even if the test failed
        engine.dispose()


@pytest.fixture
def client(db):
    """A fake browser that calls our API, wired to the test database."""

    def override_get_db():
        yield db

    # Whenever an endpoint asks for get_db, give it the test database.
    app.dependency_overrides[get_db] = override_get_db
    # The background job would normally open a session on the REAL database.
    # In tests it must use the test one: the "factory" is a function that
    # returns our session (a function returning a function).
    app.dependency_overrides[get_session_factory] = lambda: (lambda: db)
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()  # leave the app as we found it
