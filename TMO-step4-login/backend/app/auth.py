"""Login for the whole app: ONE shared password, checked with signed tokens.

How it works
  1. The browser sends the password to POST /auth/login.
  2. If it matches APP_PASSWORD_HASH, the server returns a TOKEN: a small
     piece of text (a "JWT") that says "this person logged in until <date>".
     The server SIGNS it with APP_SECRET_KEY, a secret only the server knows.
  3. The browser sends the token with every request in the header
         Authorization: Bearer <token>
  4. require_auth() (below) runs before every protected endpoint. It checks
     the signature and the expiry date. A forged or expired token is
     rejected with 401, and nobody can create a valid one without the secret.

Configuration comes from environment variables (never from the code):
  APP_SECRET_KEY      long random text; changing it logs everybody out
  APP_PASSWORD_HASH   created with:  python -m app.auth_setup
  TOKEN_LIFETIME_HOURS  optional, default 168 (7 days)
  AUTH_DISABLED=1     ONLY for automated tests. Never set it anywhere public.
"""
import os
import time

import jwt  # the PyJWT package
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from .passwords import verify_password

ALGORITHM = "HS256"
FAILED_LOGIN_DELAY_SECONDS = 1.0  # makes guessing the password slow

# auto_error=False: if the header is missing we answer ourselves (below),
# with a clearer message.
_bearer = HTTPBearer(auto_error=False)


def auth_disabled() -> bool:
    return os.getenv("AUTH_DISABLED") == "1"


def ensure_configured() -> None:
    """Called once at start-up: refuse to run WITHOUT a password.

    "Fail closed": if you forget to set the variables in the cloud, the app
    stops with a clear message instead of silently being open to everybody.
    """
    if auth_disabled():
        return
    problems = []
    if len(os.getenv("APP_SECRET_KEY", "")) < 32:
        problems.append("APP_SECRET_KEY is missing or shorter than 32 characters")
    if not os.getenv("APP_PASSWORD_HASH"):
        problems.append("APP_PASSWORD_HASH is missing")
    if problems:
        raise RuntimeError(
            "Login is not configured: " + "; ".join(problems) + ". "
            "Generate both values with:  cd backend && python -m app.auth_setup"
        )


def create_token() -> tuple[str, int]:
    """Returns (token, seconds_until_it_expires)."""
    lifetime = int(float(os.getenv("TOKEN_LIFETIME_HOURS", "168")) * 3600)
    now = int(time.time())
    payload = {"sub": "tmo", "iat": now, "exp": now + lifetime}
    return jwt.encode(payload, os.environ["APP_SECRET_KEY"], algorithm=ALGORITHM), lifetime


def require_auth(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> None:
    """A FastAPI "dependency": added to every protected router in main.py.
    Returns nothing when the token is fine, raises 401 otherwise."""
    if auth_disabled():
        return
    unauthorized = {"WWW-Authenticate": "Bearer"}
    if credentials is None:
        raise HTTPException(401, "Please log in.", headers=unauthorized)
    try:
        # algorithms=[...] is explicit on purpose: never let the token choose
        # how it is verified. PyJWT also checks the "exp" expiry date here.
        jwt.decode(
            credentials.credentials,
            os.getenv("APP_SECRET_KEY", ""),
            algorithms=[ALGORITHM],
        )
    except jwt.PyJWTError:
        raise HTTPException(
            401, "Your session expired. Please log in again.", headers=unauthorized
        )


# ---------------------------------------------------------------- the route
router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    password: str


@router.post("/login")
def login(data: LoginRequest):
    if not verify_password(data.password, os.getenv("APP_PASSWORD_HASH", "")):
        time.sleep(FAILED_LOGIN_DELAY_SECONDS)
        raise HTTPException(401, "Wrong password.")
    token, expires_in = create_token()
    return {"access_token": token, "token_type": "bearer", "expires_in": expires_in}
