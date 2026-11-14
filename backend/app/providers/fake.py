"""A provider that invents activities. Used to build and test the whole
sync flow without a real account. Delete it (or keep it for tests) once
the Garmin provider works."""
import random
from datetime import datetime, timedelta
from typing import Iterable

from .base import ActivityProvider, ProviderActivity

# One activity every 2 days over the last year.
DAYS_BACK = 365
STEP_DAYS = 2

# (name, sport, speed range m/s or None). Running appears twice = more frequent.
KINDS = [
    ("Morning run", "running", (2.6, 3.6)),
    ("Easy run", "running", (2.4, 3.2)),
    ("Bike ride", "cycling", (6.0, 9.0)),
    ("Strength session", "strength", None),
]


class FakeProvider(ActivityProvider):
    name = "fake"

    def fetch_activities(self, since: datetime | None = None) -> Iterable[ProviderActivity]:
        now = datetime.now()

        for days_ago in range(DAYS_BACK, -1, -STEP_DAYS):
            day = (now - timedelta(days=days_ago)).date()

            # A random generator seeded with the DATE: the same day always
            # produces the same activity, on every call. That is essential:
            # real providers return the same activity with the same id each
            # time, and the sync logic relies on it.
            rng = random.Random(day.toordinal())

            title, sport, speed = rng.choice(KINDS)
            start = datetime(day.year, day.month, day.day,
                             rng.randint(6, 19), rng.randint(0, 59))
            duration = rng.randint(1800, 5400)

            # Skip activities in the future (e.g. today at 18:00 when it is 10:00).
            if start > now:
                continue
            # The "only new" filter: a real provider would pass `since`
            # to the remote service so it never sends the old ones.
            if since is not None and start <= since:
                continue

            yield ProviderActivity(
                external_id=f"fake-{day:%Y%m%d}",  # stable, unique per day
                name=f"{title} {start:%d %b %Y}",
                sport=sport,
                start_time=start,
                duration_s=duration,
                distance_m=round(rng.uniform(*speed) * duration, 1) if speed else None,
                avg_hr=rng.randint(110, 170),
            )
