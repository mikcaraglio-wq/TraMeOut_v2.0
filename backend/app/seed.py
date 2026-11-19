"""TEMPORARY: fills the database with fake activities for development.

Run it from the backend/ folder with the venv active:

    python -m app.seed

(-m runs it as part of the "app" package, so the relative imports work.)

It can be run many times: it first removes the fake activities it created
earlier (source="seed"), then creates new ones. Real activities are never
touched. In step 9 the Garmin download replaces the need for this file.
"""
import random
from datetime import datetime, timedelta

from sqlalchemy import delete, select

from . import models
from .database import Base, SessionLocal, engine
from .providers.garmin_sports import sport_for

# For each sport: (activity name, (min, max) duration in seconds,
#                  (min, max) speed in m/s or None if no distance, weight).
# "weight" is how often the sport is picked: running is the most frequent.
SPORTS = {
    "running":  ("Run",      (1800, 5400), (2.6, 3.6), 5),
    "cycling":  ("Ride",     (3600, 10800), (6.0, 9.0), 2),
    "swimming": ("Swim",     (1800, 3600), (0.8, 1.2), 1),
    "strength": ("Strength", (2400, 4200), None, 1),
}

ACTIVITIES_PER_ATHLETE = 120
YEARS_BACK = 3


def make_activity(athlete_id: int) -> models.Activity:
    """Build one random activity somewhere in the last few years."""
    sport = random.choices(
        list(SPORTS), weights=[s[3] for s in SPORTS.values()]
    )[0]
    name, (dur_min, dur_max), speed_range, _ = SPORTS[sport]

    duration = random.randint(dur_min, dur_max)

    # Distance = speed x time. Strength has no distance.
    distance = None
    if speed_range is not None:
        distance = round(random.uniform(*speed_range) * duration, 1)

    # A random moment: some days ago, at a random hour of the day.
    day = datetime.now() - timedelta(days=random.randint(0, YEARS_BACK * 365))
    start = day.replace(
        hour=random.randint(6, 19), minute=random.randint(0, 59),
        second=0, microsecond=0,
    )

    return models.Activity(
        athlete_id=athlete_id,
        source="seed",
        external_id=None,
        name=f"{name} {start:%d %b %Y}",
        sport=sport,
        sport_category= sport_for(sport),
        description= 'prova',
        start_time=start,
        duration_s=duration,
        distance_m=distance,
        avg_hr=random.randint(110, 170),
    )


def main():
    random.seed(42)  # fixed seed: same "random" data every run
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        # Remove previous fake data.
        db.execute(delete(models.Activity).where(models.Activity.source == "seed"))

        athletes = db.scalars(select(models.Athlete)).all()
        if not athletes:
            print("No athletes found: create some in the app first.")
            return

        for athlete in athletes:
            db.add_all(
                make_activity(athlete.id) for _ in range(ACTIVITIES_PER_ATHLETE)
            )
            print(f"Added {ACTIVITIES_PER_ATHLETE} activities to {athlete.name}")

        db.commit()


if __name__ == "__main__":
    main()
