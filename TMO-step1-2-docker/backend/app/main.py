"""Entry point of the backend: creates the app and connects the pieces."""
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import models  # noqa: F401  (import needed so tables are registered)
from .database import Base, engine
from .routers import activities, athletes, reports, sync

# Create the tables if they don't exist yet; existing ones are left alone.
Base.metadata.create_all(bind=engine)

app = FastAPI(title="TRAining MEtrics OUTdoor")

# CORS: the browser blocks the React app (e.g. port 5173) from calling
# the API (port 8000) unless the API explicitly allows it.
# The allowed addresses come from the CORS_ORIGINS variable, separated by
# commas. Default = the Vite dev server, exactly as before.
origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Each router is registered exactly ONCE.
app.include_router(athletes.router)
app.include_router(activities.router)
app.include_router(sync.router)
app.include_router(reports.router)

