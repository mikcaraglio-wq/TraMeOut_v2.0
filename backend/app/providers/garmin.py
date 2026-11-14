"""Garmin Connect provider (unofficial `garminconnect` library).

This file DOWNLOADS from Garmin and translates activity summaries.
Reading the recording itself is the job of parsers/garmin_json.py.

Authentication: the password is never stored. A one-time login script
(garmin_login.py) saves a session TOKEN in a folder per athlete.
"""
import gzip
import json
import logging
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Iterable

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
TOKEN_ROOT = Path(__file__).resolve().parents[2] / "garmin_tokens"


def token_dir_for(athlete_id: int) -> Path:
    """Folder holding the Garmin session of one athlete."""
    return TOKEN_ROOT / f"athlete_{athlete_id}"


# Garmin "typeKey" -> OUR sport names. Without the running variants here,
# a trail run would not count in the "running time" statistics.
SPORT_MAP = {
    # --- Running ---
    "running": "running",
    "trail_running": "running",
    "treadmill_running": "running",
    "track_running": "running",
    "virtual_run": "running",
    "street_running": "running",
    "indoor_running": "running",
    "obstacle_run": "running",
    "ultra_run": "running",
    "wheelchair_push_run": "running",

    # --- Cycling ---
    "cycling": "cycling",
    "road_biking": "cycling",
    "mountain_biking": "cycling",
    "gravel_cycling": "cycling",
    "indoor_cycling": "cycling",
    "virtual_ride": "cycling",
    "cyclocross": "cycling",
    "track_cycling": "cycling",
    "bmx": "cycling",
    "downhill_biking": "cycling",
    "e_bike_fitness": "cycling",
    "e_bike_mountain": "cycling",
    "recumbent_cycling": "cycling",
    "hand_cycling": "cycling",
    "indoor_hand_cycling": "cycling",

    # --- Swimming ---
    "swimming": "swimming",
    "lap_swimming": "swimming",
    "open_water_swimming": "swimming",

    # --- Strength ---
    "strength_training": "strength",

    # --- Walking / Hiking ---
    "walking": "walking",
    "casual_walking": "walking",
    "speed_walking": "walking",
    "indoor_walking": "walking",
    "wheelchair_push_walk": "walking",
    "hiking": "hiking",
    "rucking": "hiking",
    "snow_shoe": "hiking",
    "mountaineering": "hiking",

    # --- Cardio / Gym ---
    "cardio": "cardio",
    "indoor_cardio": "cardio",
    "hiit": "cardio",
    "elliptical": "cardio",
    "stair_climbing": "cardio",
    "stair_stepper": "cardio",
    "floor_climbing": "cardio",
    "jump_rope": "cardio",
    "boxing": "cardio",
    "mixed_martial_arts": "cardio",

    # --- Flexibility / Mind-body ---
    "yoga": "flexibility",
    "pilates": "flexibility",
    "flexibility_training": "flexibility",
    "breathwork": "flexibility",
    "meditation": "flexibility",

    # --- Climbing ---
    "rock_climbing": "climbing",
    "bouldering": "climbing",
    "indoor_climbing": "climbing",

    # --- Rowing / Paddling / Water sports ---
    "rowing": "water_sports",
    "indoor_rowing": "water_sports",
    "kayaking": "water_sports",
    "paddling": "water_sports",
    "stand_up_paddleboarding": "water_sports",
    "stand_up_paddleboarding_v2": "water_sports",
    "whitewater_rafting_kayaking": "water_sports",
    "sailing": "water_sports",
    "surfing": "water_sports",
    "windsurfing": "water_sports",
    "kiteboarding_v2": "water_sports",
    "wakeboarding": "water_sports",
    "diving": "water_sports",
    "apnea_diving": "water_sports",
    "apnea_hunting": "water_sports",

    # --- Winter sports ---
    "resort_skiing": "winter_sports",
    "resort_snowboarding": "winter_sports",
    "resort_skiing_snowboarding_ws": "winter_sports",
    "backcountry_skiing_snowboarding_ws": "winter_sports",
    "cross_country_skiing_ws": "winter_sports",
    "skate_skiing_ws": "winter_sports",
    "snowmobiling_ws": "winter_sports",
    "skating": "winter_sports",
    "ice_skating": "winter_sports",

    # --- Racket sports ---
    "tennis": "racket_sports",
    "pickleball": "racket_sports",
    "padel": "racket_sports",
    "table_tennis": "racket_sports",
    "badminton": "racket_sports",
    "squash": "racket_sports",
    "racquetball": "racket_sports",

    # --- Team sports ---
    "soccer": "team_sports",
    "football": "team_sports",
    "basketball": "team_sports",
    "baseball": "team_sports",
    "softball": "team_sports",
    "volleyball": "team_sports",
    "rugby": "team_sports",
    "ice_hockey": "team_sports",
    "field_hockey": "team_sports",
    "hockey": "team_sports",
    "lacrosse": "team_sports",
    "cricket": "team_sports",
    "ultimate_disc": "team_sports",

    # --- Golf ---
    "golf": "golf",
    "disc_golf": "golf",

    # --- Multisport ---
    "multi_sport": "multisport",
    "triathlon": "multisport",
    "duathlon": "multisport",
    "swimrun": "multisport",
    "transition": "multisport",

    # --- Outdoor / Motor / Other ---
    "inline_skating": "other",
    "horseback_riding": "other",
    "hunting": "other",
    "fishing": "other",
    "tactical": "other",
    "motorcycling": "other",
    "atv": "other",
    "offroad_racing": "other",
    "driving_general": "other",
    "esports": "other",
    "dance": "other",
    "other": "other",
}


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
    detail_pause_s = 1.0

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

        return ProviderActivity(
            external_id=str(item["activityId"]),  # number -> text
            name=item.get("activityName") or "Activity",
            # Anything we don't know becomes "other" instead of failing.
            sport=SPORT_MAP.get(type_key, "other"),
            # "2025-03-14 07:30:00": the LOCAL start time, as we store it.
            start_time=datetime.strptime(item["startTimeLocal"], "%Y-%m-%d %H:%M:%S"),
            duration_s=int(round(item["duration"])),  # arrives as float
            # Garmin sends 0.0 for activities without distance (strength);
            # we store None so the page shows "-" instead of "0.0 km".
            distance_m=distance if distance else None,
            avg_hr=int(round(avg_hr)) if avg_hr else None,
        )
