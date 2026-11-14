"""Garmin Connect provider (unofficial `garminconnect` library).

This file TRANSLATES Garmin's data into our common shapes; nothing else
in the app knows anything about Garmin.

Authentication: the password is never stored. A one-time login script
(garmin_login.py) saves a session TOKEN in a folder per athlete.
"""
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
    ActivityDetails,
    ActivityProvider,
    ProviderActivity,
    ProviderError,
    RateLimitError,
)

logger = logging.getLogger(__name__)

# Tokens live in backend/garmin_tokens/athlete_<id>/
TOKEN_ROOT = Path(__file__).resolve().parents[2] / "garmin_tokens"


def token_dir_for(athlete_id: int) -> Path:
    """Folder holding the Garmin session of one athlete."""
    return TOKEN_ROOT / f"athlete_{athlete_id}"


# Garmin "typeKey" -> OUR sport names.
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
        raise  # already one of ours (including RateLimitError): pass through
    except GarminConnectTooManyRequestsError:
        # CHANGED: the specific subclass, so the download loop can stop
        # cleanly instead of failing on every remaining activity.
        raise RateLimitError("Garmin is limiting requests.")
    except (GarminConnectAuthenticationError, GarminConnectConnectionError) as e:
        raise ProviderError(
            f"Garmin refused the request ({e}). If the login expired, run: "
            f"python -m app.garmin_login {athlete_id}"
        )
    except Exception as e:
        logger.exception("Unexpected error while talking to Garmin")
        raise ProviderError(f"Unexpected Garmin error: {e}")


class GarminProvider(ActivityProvider):
    name = "garmin"

    # NEW: be gentle with Garmin when downloading hundreds of details.
    detail_pause_s = 1.0

    def __init__(self, athlete_id: int):
        super().__init__(athlete_id)
        # NEW: the logged-in client, created at the first request and then
        # REUSED. One provider object lives for a whole download, so we log
        # in once instead of once per activity.
        self._client: Garmin | None = None

    # ---------- activity summaries ----------

    def fetch_activities(self, since: datetime | None = None) -> Iterable[ProviderActivity]:
        client = self._connect()
        start = since.date() if since else date(2000, 1, 1)

        with garmin_errors(self.athlete_id):
            raw_activities = client.get_activities_by_date(
                start.isoformat(), date.today().isoformat()
            )

        for item in raw_activities:
            activity = self._translate(item)
            if since is not None and activity.start_time <= since:
                continue
            yield activity

    # ---------- details ----------

    def fetch_activity_details(self, external_id: str, duration_s: int) -> ActivityDetails:
        client = self._connect()
        with garmin_errors(self.athlete_id):
            raw = client.get_activity_details(external_id)
        return self._translate_details(raw)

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
            external_id=str(item["activityId"]),
            name=item.get("activityName") or "Activity",
            sport=SPORT_MAP.get(type_key, "other"),
            start_time=datetime.strptime(item["startTimeLocal"], "%Y-%m-%d %H:%M:%S"),
            duration_s=int(round(item["duration"])),
            distance_m=distance if distance else None,
            avg_hr=int(round(avg_hr)) if avg_hr else None,
        )

    @staticmethod
    def _translate_details(raw: dict) -> ActivityDetails:
        """Garmin's detail payload -> ActivityDetails.

        metricDescriptors:     [{"metricsIndex": 0, "key": "directTimestamp"}, ...]
        activityDetailMetrics: [{"metrics": [1700000000000, 128.0, ...]}, ...]
        We build {key: position}, then read the values by position.
        """
        positions = {d["key"]: d["metricsIndex"] for d in raw.get("metricDescriptors") or []}
        rows = [r["metrics"] for r in raw.get("activityDetailMetrics") or []]

        if not rows or not positions:
            # CHANGED: this is a VALID answer (a manual activity, or one
            # recorded without sensors), not an error. We return an EMPTY
            # series: it gets stored, so we never ask Garmin again.
            return ActivityDetails([], [], [], [])

        def column(key: str):
            i = positions.get(key)
            if i is None:
                return None
            return [row[i] if i < len(row) else None for row in rows]

        timestamps = column("directTimestamp")  # milliseconds since 1970
        if timestamps is None:
            # Self-diagnosing error: if Garmin renames keys, you can read
            # the real names here.
            raise ProviderError(
                "Garmin detail format not recognised (no 'directTimestamp'). "
                f"Keys available: {sorted(positions)}"
            )

        keep = [i for i, t in enumerate(timestamps) if t is not None]
        if not keep:
            return ActivityDetails([], [], [], [])
        start = timestamps[keep[0]]

        def pick(key: str, convert):
            col = column(key)
            return [
                convert(col[i]) if col is not None and col[i] is not None else None
                for i in keep
            ]

        return ActivityDetails(
            time_s=[round((timestamps[i] - start) / 1000) for i in keep],
            heart_rate=pick("directHeartRate", lambda v: int(round(v))),
            speed_ms=pick("directSpeed", float),
            altitude_m=pick("directElevation", float),
        )
