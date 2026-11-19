"""A provider that invents activities. Used to build and test the whole
flow without a real account, and in the automated tests."""
import json
import math
import random
from dataclasses import asdict
from datetime import datetime, timedelta
from typing import Iterable
from .garmin_sports import sport_for

from .base import (
    ActivityDetails,
    ActivityProvider,
    ProviderActivity,
    RawRecording,
    make_details,
)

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

# About 1000 samples per fake recording: small, so that tests importing
# hundreds of activities stay fast.
MAX_POINTS = 1000


class FakeProvider(ActivityProvider):
    name = "fake"

    def fetch_activities(self, since: datetime | None = None) -> Iterable[ProviderActivity]:
        now = datetime.now()

        for days_ago in range(DAYS_BACK, -1, -STEP_DAYS):
            day = (now - timedelta(days=days_ago)).date()

            # Seeded with the DATE: the same day always produces the same
            # activity, on every call (real providers behave like that).
            rng = random.Random(day.toordinal())

            title, sport, speed = rng.choice(KINDS)
            start = datetime(day.year, day.month, day.day,
                             rng.randint(6, 19), rng.randint(0, 59))
            duration = rng.randint(1800, 5400)

            if start > now:
                continue
            if since is not None and start <= since:
                continue

            avg_hr = rng.randint(110, 170)
            external_id = f"fake-{day:%Y%m%d}"

            yield ProviderActivity(
                external_id=external_id,
                name=f"{title} {start:%d %b %Y}",
                sport=sport,
                sport_category=sport_for(sport),
                description='',
                start_time=start,
                duration_s=duration,
                distance_m=round(rng.uniform(*speed) * duration, 1) if speed else None,
                avg_hr=avg_hr,
                # A small imitation of Garmin's summary record.
                raw={
                    "activityId": external_id,
                    "maxHR": avg_hr + 12,
                    "elevationGain": round(rng.uniform(0, 300), 1),
                    "calories": duration // 60 * 9,
                },
            )

    def download_recording(self, external_id: str, duration_s: int) -> RawRecording:
        # The "recording" of the fake source is just JSON text. It goes
        # through the SAME pipeline as a real one: stored as bytes, then
        # read by a parser (parsers/fake_json.py).
        details = self._generate(external_id, duration_s)
        data = json.dumps(asdict(details)).encode("utf-8")
        return RawRecording(format="fake_json", data=data)

    @staticmethod
    def _generate(external_id: str, duration_s: int) -> ActivityDetails:
        # Seeded with the activity id: the same activity always gives
        # the same curves.
        rng = random.Random(external_id)

        step = max(5, duration_s // MAX_POINTS)
        times = list(range(0, duration_s, step))

        heart_rate, speed, altitude, distance = [], [], [], []
        latitude, longitude, cadence = [], [], []
        height, covered, lat, lon = 100.0, 0.0, 45.0, 9.0
        for t in times:
            progress = t / duration_s  # 0.0 at the start, 1.0 at the end
            v = round(3.0 + 0.5 * math.sin(t / 300) + rng.uniform(-0.3, 0.3), 2)
            heart_rate.append(int(120 + 40 * progress + rng.uniform(-4, 4)))
            speed.append(v)
            height += rng.uniform(-1, 1)
            altitude.append(round(height, 1))
            covered += v * step
            distance.append(round(covered, 1))
            lat += rng.uniform(-0.00002, 0.00004)
            lon += rng.uniform(-0.00002, 0.00004)
            latitude.append(round(lat, 6))
            longitude.append(round(lon, 6))
            cadence.append(int(80 + rng.uniform(-4, 4)))

        # `power`, `respiration_rate`, and 'vertical_speed' are not given: make_details fills
        # them with None (this fake watch has no such sensors).
        return make_details(
            times,
            heart_rate=heart_rate,
            speed_ms=speed,
            altitude_m=altitude,
            distance_m=distance,
            latitude=latitude,
            longitude=longitude,
            cadence=cadence,
        )
