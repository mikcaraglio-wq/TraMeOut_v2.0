"""Garmin Connect provider (unofficial `garminconnect` library).

This file DOWNLOADS from Garmin and translates activity summaries.
Reading the recording itself is the job of parsers/garmin_json.py.

Authentication: the password is never stored. A one-time login script
(garmin_login.py) saves a session TOKEN in a folder per athlete.
"""
import gzip
import json
import logging
import os
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Iterable
from .garmin_sports import sport_for

from garminconnect import (
    Garmin,
    GarminConnectAuthenticationError,
    GarminConnectConnectionError,
    GarminConnectTooManyRequestsError,
)

from .base import (
    ActivityProvider,
    ProviderActivity,
    ProviderError,
    RateLimitError,
    RawRecording,
)

logger = logging.getLogger(__name__)

# Tokens live in backend/garmin_tokens/athlete_<id>/
# Path(__file__).parents[2]: providers/ -> app/ -> backend/
# GARMIN_TOKEN_DIR lets Docker keep the tokens in a folder outside the image
# (a container's own files disappear when it is removed; tokens must survive).
TOKEN_ROOT = Path(
    os.getenv("GARMIN_TOKEN_DIR") or Path(__file__).resolve().parents[2] / "garmin_tokens"
)


def token_dir_for(athlete_id: int) -> Path:
    """Folder holding the Garmin session of one athlete."""
    return TOKEN_ROOT / f"athlete_{athlete_id}"



@contextmanager
def garmin_errors(athlete_id: int):
    """Turns any Garmin/library failure inside the `with` block into a
    ProviderError with a readable message. The ORDER of the except
    clauses matters: the first one that matches wins."""
    try:
        yield
    except ProviderError:
        # Already one of ours (including RateLimitError): let it through.
        # Without this, the generic `except Exception` below would wrap it.
        raise
    except GarminConnectTooManyRequestsError:
        raise RateLimitError("Garmin is limiting requests.")
    except (GarminConnectAuthenticationError, GarminConnectConnectionError) as e:
        raise ProviderError(
            f"Garmin refused the request ({e}). If the login expired, run: "
            f"python -m app.garmin_login {athlete_id}"
        )
    except Exception as e:
        # logger.exception prints the full traceback in the uvicorn terminal.
        logger.exception("Unexpected error while talking to Garmin")
        raise ProviderError(f"Unexpected Garmin error: {e}")


class GarminProvider(ActivityProvider):
    name = "garmin"

    # Be gentle with Garmin when downloading hundreds of recordings.
    detail_pause_s = 1.5

    def __init__(self, athlete_id: int):
        super().__init__(athlete_id)
        # The logged-in client, created at the first request and REUSED:
        # one login for a whole download, not one per activity.
        self._client: Garmin | None = None

    # ---------- activity summaries ----------

    def fetch_activities(self, since: datetime | None = None) -> Iterable[ProviderActivity]:
        client = self._connect()

        # Garmin filters by DATE (no time). For "only new" we ask from the
        # day of the latest activity we have, then filter precisely below.
        start = since.date() if since else date(2000, 1, 1)

        with garmin_errors(self.athlete_id):
            raw_activities = client.get_activities_by_date(
                start.isoformat(), date.today().isoformat()
            )

        for item in raw_activities:
            activity = self._translate(item)
            if since is not None and activity.start_time <= since:
                continue  # same-day activity we already have
            yield activity

    # ---------- the recording ----------

    def download_recording(self, external_id: str, duration_s: int) -> RawRecording:
        client = self._connect()
        with garmin_errors(self.athlete_id):
            # Garmin's "chart data": about 2000 points per activity, with
            # every channel the device recorded.
            payload = client.get_activity_details(external_id)

        # Keep the response exactly as Garmin sent it, compressed: JSON with
        # many repeated key names shrinks a lot with gzip.
        text = json.dumps(payload).encode("utf-8")
        return RawRecording(format="garmin_json_gz", data=gzip.compress(text))

    # ---------- internals ----------

    def _connect(self) -> Garmin:
        """Log in using the saved token (no password). Reused after the first call."""
        if self._client is not None:
            return self._client

        token_dir = token_dir_for(self.athlete_id)
        if not token_dir.exists():
            raise ProviderError(
                f"Athlete {self.athlete_id} is not connected to Garmin. "
                f"Run: python -m app.garmin_login {self.athlete_id}"
            )
        with garmin_errors(self.athlete_id):
            client = Garmin()
            client.login(tokenstore=str(token_dir))
            self._client = client
            return client

    @staticmethod
    def _translate(item: dict) -> ProviderActivity:
        """Garmin's summary dictionary -> our common format."""
        type_key = item.get("activityType", {}).get("typeKey", "")
        distance = item.get("distance")
        avg_hr = item.get("averageHR")
        elevationGain = item.get("elevationGain")

        return ProviderActivity(
            external_id=str(item["activityId"]),  # number -> text
            name=item.get("activityName") or "Activity",
            sport= type_key,
            sport_category= sport_for(type_key),
            description = item.get("description") or None,
            # "2025-03-14 07:30:00": the LOCAL start time, as we store it.
            start_time=datetime.strptime(item["startTimeLocal"], "%Y-%m-%d %H:%M:%S"),
            duration_s=int(round(item["duration"])),  # arrives as float
            # Garmin sends 0.0 for activities without distance (strength);
            # we store None so the page shows "-" instead of "0.0 km".
            distance_m=distance if distance else None,
            avg_hr=int(round(avg_hr)) if avg_hr else None,
            elevationGain_m = elevationGain if elevationGain else None,
            raw=item,  # Garmin's complete summary, stored untouched
        )

