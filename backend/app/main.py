"""Entry point of the backend: creates the app and connects the pieces."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import models  # noqa: F401  (import needed so tables are registered)
from .database import Base, engine
from .routers import athletes

# Create the tables if they don't exist yet.
# (Later we'll replace this with proper migrations using Alembic.)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="TRAining MEtrics OUTdoor")
app.include_router(athletes.router)

# CORS: the browser blocks the React app (port 5173) from calling
# the API (port 8000) unless the API explicitly allows it.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(athletes.router)
