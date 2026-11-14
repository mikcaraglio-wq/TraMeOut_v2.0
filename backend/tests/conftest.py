"""Shared test setup. pytest loads this file automatically."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db, get_session_factory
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
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, autoflush=False)()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture
def client(db):
    """A fake browser that calls our API, wired to the test database."""

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    # The background job would normally open a session on the REAL database.
    # In tests it must use the test database instead: the "factory" is a
    # function returning our session (a function returning a function).
    app.dependency_overrides[get_session_factory] = lambda: (lambda: db)
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
