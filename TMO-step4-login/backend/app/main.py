"""Entry point of the backend: creates the app and connects the pieces."""
import os

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import auth
from . import models  # noqa: F401  (import needed so tables are registered)
from .database import Base, engine
from .routers import activities, athletes, reports, sync

# Stop immediately if the login is not configured (see auth.py).
auth.ensure_configured()

# Create the tables if they don't exist yet; existing ones are left alone.
Base.metadata.create_all(bind=engine)

# The interactive API documentation (/docs) is switched OFF unless you ask for
# it (ENABLE_DOCS=1): on a public address it would show everybody how the API
# is built. Tests also switch it on.
docs_on = auth.auth_disabled() or os.getenv("ENABLE_DOCS") == "1"
app = FastAPI(
    title="TRAining MEtrics OUTdoor",
    docs_url="/docs" if docs_on else None,
    redoc_url=None,
    openapi_url="/openapi.json" if docs_on else None,
)

# CORS: the browser blocks the React app (e.g. port 5173) from calling
# the API (port 8000) unless the API explicitly allows it.
# The allowed addresses come from the CORS_ORIGINS variable, separated by
# commas. Default = the Vite dev server, exactly as before.
origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_methods=["*"],
    # The browser sends "Authorization" with every request after login, so it
    # must be allowed explicitly.
    allow_headers=["Authorization", "Content-Type"],
)


# Public: used by Docker / the cloud host to ask "are you alive?". It touches
# neither the database nor any data.
@app.get("/health")
def health():
    return {"status": "ok"}


# Each router is registered exactly ONCE.
app.include_router(auth.router)  # login: the only public router

# Everything else needs a valid token: require_auth runs before every endpoint.
protected = [Depends(auth.require_auth)]
app.include_router(athletes.router, dependencies=protected)
app.include_router(activities.router, dependencies=protected)
app.include_router(sync.router, dependencies=protected)
app.include_router(reports.router, dependencies=protected)

