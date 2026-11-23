"""Small functions that create test data, to keep the tests short."""
from datetime import date, datetime

from app import models


def make_athlete(db, name="Test Athlete"):
    athlete = models.Athlete(name=name, sex="M", birth_date=date(1990, 1, 1))
    db.add(athlete)
    db.commit()
    db.refresh(athlete)  # loads the generated id
    return athlete


def add_activity(
    db, athlete_id, sport="running", start=datetime(2025, 1, 1, 8, 0), duration_s=3600
):
    db.add(
        models.Activity(
            athlete_id=athlete_id,
            source="test",
            name=f"{sport} test",
            sport=sport,
            sport_category=sport,
            start_time=start,
            duration_s=duration_s,
        )
    )
    db.commit()
