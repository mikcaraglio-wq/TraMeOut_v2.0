"""Entry point of the backend: creates the app and connects the pieces."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import models  # noqa: F401  (import needed so tables are registered)
from .database import Base, engine
from .routers import activities, athletes, stats, sync

# Create the tables if they don't exist yet. Tables that already exist
# are left alone: the new "activities" table is simply added.
# (Later we'll replace this with proper migrations using Alembic.)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="TRAining MEtrics OUTdoor")

# CORS: the browser blocks the React app (port 5173) from calling
# the API (port 8000) unless the API explicitly allows it.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Each router is registered exactly once.
app.include_router(athletes.router)
app.include_router(activities.router)  # registers /athletes/{id}/activities
app.include_router(stats.router)  # registers /athletes/{id}/stats
app.include_router(sync.router)  # registers /athletes/{id}/sync
