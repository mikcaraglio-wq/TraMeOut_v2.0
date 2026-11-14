"""Garmin Connect provider.

It uses the unofficial `garminconnect` library. Remember the rule from
base.py: this file TRANSLATES Garmin's data into ProviderActivity and
nothing else in the app knows anything about Garmin.

Authentication: the password is never stored. A one-time login script
(garmin_login.py) saves a session TOKEN in a folder per athlete; here we
only reuse it.
"""
from datetime import date, datetime
from pathlib import Path
from typing import Iterable

from garminconnect import (
    Garmin,
    GarminConnectAuthenticationError,
    GarminConnectConnectionError,
    GarminConnectTooManyRequestsError,
)

from .base import ActivityProvider, ProviderActivity, ProviderError

import logging

# A logger writes messages to the terminal. We use it to keep the FULL
# technical error (traceback) in the log while the user sees a short message.
logger = logging.getLogger(__name__)

# Tokens live in backend/garmin_tokens/athlete_<id>/
# Path(__file__) is THIS file; .parents[2] climbs from
# providers/ -> app/ -> backend/, so the location does not depend on the
# folder you start uvicorn from.
TOKEN_ROOT = Path(__file__).resolve().parents[2] / "garmin_tokens"


def token_dir_for(athlete_id: int) -> Path:
    """Folder holding the Garmin session of one athlete.
    Also used by garmin_login.py, so both always agree on the location."""
    return TOKEN_ROOT / f"athlete_{athlete_id}"


# Garmin "typeKey" -> OUR sport names (the vocabulary the whole app uses).
# This table is the heart of the translation. Without the running variants
# here, a trail run would not count in the "running time" statistics.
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


def map_sport(garmin_type_key: str) -> str:
    """Return the normalized sport, falling back to 'other' for unknown types."""
    return SPORT_MAP.get((garmin_type_key or "").lower(), "other")


class GarminProvider(ActivityProvider):
    name = "garmin"

    def fetch_activities(self, since: datetime | None = None) -> Iterable[ProviderActivity]:
        client = self._connect()

        # Garmin filters by DATE (no time). For "only new" we ask from the
        # day of the latest activity we have, then filter precisely below.
        start = since.date() if since else date(2000, 1, 1)

        try:
            raw_activities = client.get_activities_by_date(
                start.isoformat(), date.today().isoformat()
            )
        except GarminConnectTooManyRequestsError:
            raise ProviderError("Garmin is limiting requests. Wait a while and retry.")
        except (GarminConnectAuthenticationError, GarminConnectConnectionError) as e:
            raise ProviderError(f"Garmin request failed: {e}")
        except GarminConnectTooManyRequestsError:
            raise ProviderError("Garmin is limiting requests. Wait a while and retry.")
        except (GarminConnectAuthenticationError, GarminConnectConnectionError) as e:
            raise ProviderError(f"Garmin request failed: {e}")
        except Exception as e:  # NEW: anything unexpected from the library
            # logger.exception prints the full traceback in the uvicorn terminal.
            logger.exception("Unexpected error while downloading from Garmin")
            raise ProviderError(f"Unexpected Garmin error: {e}")

        for item in raw_activities:
            activity = self._translate(item)
            if since is not None and activity.start_time <= since:
                continue  # same-day activity we already have
            yield activity

    def _connect(self) -> Garmin:
        """Log in using the saved token of this athlete (no password)."""
        token_dir = token_dir_for(self.athlete_id)
        if not token_dir.exists():
            # A clear message: this is what the user will read in the app.
            raise ProviderError(
                f"Athlete {self.athlete_id} is not connected to Garmin. "
                f"Run: python -m app.garmin_login {self.athlete_id}"
            )
        try:
            client = Garmin()
            client.login(tokenstore=str(token_dir))
            return client
        except (GarminConnectAuthenticationError, GarminConnectConnectionError) as e:
            raise ProviderError(
                f"Garmin login failed ({e}). The token may have expired: run "
                f"python -m app.garmin_login {self.athlete_id} again."
            )
        except Exception as e:
            logger.exception("Unexpected error while logging in to Garmin")
            raise ProviderError(f"Unexpected Garmin login error: {e}")

    @staticmethod
    def _translate(item: dict) -> ProviderActivity:
        """Garmin's dictionary -> our common format."""
        type_key = item.get("activityType", {}).get("typeKey", "")
        distance = item.get("distance")
        avg_hr = item.get("averageHR")

        return ProviderActivity(
            # Garmin ids are numbers; we store text (see the Activity model).
            external_id=str(item["activityId"]),
            name=item.get("activityName") or "Activity",
            # Anything we don't know becomes "other" instead of failing.
            sport=SPORT_MAP.get(type_key, "other"),
            # "2025-03-14 07:30:00": the LOCAL start time, as we store it.
            start_time=datetime.strptime(item["startTimeLocal"], "%Y-%m-%d %H:%M:%S"),
            duration_s=int(round(item["duration"])),  # arrives as float seconds
            # Garmin sends 0.0 for activities without distance (strength);
            # we store None so the page shows "-" instead of "0.0 km".
            distance_m=distance if distance else None,
            avg_hr=int(round(avg_hr)) if avg_hr else None,
        )
