"""Rebuilds the derived time series from the stored raw recordings.

    python -m app.rebuild_details

No Garmin involved: it only reads our own database. Run it after changing
a parser (a fixed key name, a new channel).
"""
from . import models  # noqa: F401  (registers the tables)
from .database import Base, SessionLocal, engine
from .services.details import rebuild_all


def main():
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        rebuilt, failed = rebuild_all(db)
    print(f"Rebuilt {rebuilt} activities, {failed} failed.")


if __name__ == "__main__":
    main()
