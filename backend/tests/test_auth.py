"""Tests for the login: passwords, tokens and protected routes."""
import time

import jwt
import pytest
from fastapi.testclient import TestClient

from app import auth
from app.database import get_db
from app.main import app
from app.passwords import hash_password, verify_password

PASSWORD = "correct horse battery staple"
SECRET = "x" * 40


@pytest.fixture
def secured(monkeypatch, db):
    """The app with login switched ON (conftest switches it off by default)."""
    monkeypatch.delenv("AUTH_DISABLED", raising=False)
    monkeypatch.setenv("APP_SECRET_KEY", SECRET)
    monkeypatch.setenv("APP_PASSWORD_HASH", hash_password(PASSWORD))
    monkeypatch.setattr(auth, "FAILED_LOGIN_DELAY_SECONDS", 0)  # keep tests fast

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def login(client, password=PASSWORD):
    return client.post("/auth/login", json={"password": password})


# ---- password hashing ------------------------------------------------------
def test_hash_roundtrip():
    stored = hash_password(PASSWORD)
    assert verify_password(PASSWORD, stored)
    assert not verify_password("wrong", stored)


def test_same_password_gives_different_hashes():
    assert hash_password(PASSWORD) != hash_password(PASSWORD)  # random salt


@pytest.mark.parametrize("garbage", ["", "nonsense", "scrypt:1:2", "md5:a:b:c:d:e", "scrypt:x:y:z:zz:zz"])
def test_damaged_hash_is_rejected_without_crashing(garbage):
    assert verify_password(PASSWORD, garbage) is False


def test_hash_has_no_dollar_sign():
    # "$" would be interpreted by .env files and docker-compose.
    assert "$" not in hash_password(PASSWORD)


# ---- the API ---------------------------------------------------------------
def test_health_is_public(secured):
    assert secured.get("/health").status_code == 200


def test_protected_route_without_token_is_401(secured):
    assert secured.get("/athletes").status_code == 401


def test_wrong_password_is_401(secured):
    assert login(secured, "not the password").status_code == 401


def test_login_then_access(secured):
    response = login(secured)
    assert response.status_code == 200
    token = response.json()["access_token"]
    ok = secured.get("/athletes", headers={"Authorization": f"Bearer {token}"})
    assert ok.status_code == 200


def test_tampered_token_is_401(secured):
    token = login(secured).json()["access_token"]
    response = secured.get("/athletes", headers={"Authorization": f"Bearer {token}x"})
    assert response.status_code == 401


def test_token_signed_with_another_secret_is_401(secured):
    forged = jwt.encode({"exp": int(time.time()) + 3600}, "y" * 40, algorithm="HS256")
    response = secured.get("/athletes", headers={"Authorization": f"Bearer {forged}"})
    assert response.status_code == 401


def test_expired_token_is_401(secured):
    expired = jwt.encode({"exp": int(time.time()) - 10}, SECRET, algorithm="HS256")
    response = secured.get("/athletes", headers={"Authorization": f"Bearer {expired}"})
    assert response.status_code == 401


# ---- start-up check --------------------------------------------------------
def test_app_refuses_to_start_without_login_settings(monkeypatch):
    monkeypatch.delenv("AUTH_DISABLED", raising=False)
    monkeypatch.delenv("APP_SECRET_KEY", raising=False)
    monkeypatch.delenv("APP_PASSWORD_HASH", raising=False)
    with pytest.raises(RuntimeError, match="Login is not configured"):
        auth.ensure_configured()
