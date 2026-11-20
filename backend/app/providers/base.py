"""The contract every data source (Garmin, Suunto, Polar...) must follow.

Each provider speaks its own language. Its job is to DOWNLOAD data and
translate activity summaries into the common shapes below. Everything else
in the app only knows these common shapes.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Iterable


class ProviderError(Exception):
    """Something went wrong with the source or with its data (wrong
    password, service unreachable, unreadable recording...). The router
    turns it into an HTTP error; the provider knows nothing about HTTP."""


class RateLimitError(ProviderError):
    """The source asked us to slow down (HTTP 429 and similar).

    It IS a ProviderError (inheritance), so code catching ProviderError
    still catches it; the download loop catches it FIRST to stop cleanly.
    """


@dataclass
class ProviderActivity:
    """One activity SUMMARY, in OUR format, as produced by any provider.

      - external_id: the id in the original system, as text, stable
      - sport: OUR vocabulary: "running", "cycling", "swimming",
        "strength" or "other"
      - start_time: local time, without timezone
      - duration_s in seconds, distance_m in meters

    HR zone thresholds are NOT here: a provider knows nothing about the
    athlete's max/threshold heart rates. They are added in
    services/sync.py (see services/thresholds.py).
    """
    external_id: str
    name: str
    sport: str
    sport_category: str
    description: str
    start_time: datetime
    duration_s: int
    distance_m: float | None = None
    elevationGain_m: float | None = None
    avg_hr: int | None = None
    # The source's COMPLETE summary record, untouched (a dictionary). Stored
    # as it is, so that no field the source offers is ever lost.
    raw: dict | None = None

@dataclass
class RawRecording:
    """The recording of an activity, exactly as the source gave it.

    format: tells which parser can read `data`
            ("garmin_json_gz" = Garmin's chart data, gzip-compressed JSON;
             "fake_json" = used by the fake provider and the tests)
    data:   the bytes, untouched. We store them as they are, forever.
    """
    format: str
    data: bytes


# The measurements we extract from a recording. ONE list of names, so a
# channel is never forgotten in one place.
CHANNELS = (
    "heart_rate",      # bpm  1
    "speed_ms",        # meters per second   1
    "altitude_m",      # meters   1
    "distance_m",      # meters since the start  0
    "latitude",        # degrees   1
    "longitude",       # degrees   1
    "cadence",         # as recorded by the device   1
    "power",           # watts    1
    "respiration_rate",# as recorded by the device
    "vertical_speed",  # meters per hour    1
)


@dataclass
class ActivityDetails:
    """The time series of ONE activity ("derived" data).

    "Columnar" layout: one list per measurement, all the SAME length.
    Index i of every list describes the same instant:
        time_s[i]  seconds since the start of the activity
    Any other value is None where the device had no reading, and a whole
    channel is a list of None when the device doesn't have that sensor.
    Build it with make_details(), which guarantees equal lengths.
    """
    time_s: list[int]
    heart_rate: list[int | None]
    speed_ms: list[float | None]
    altitude_m: list[float | None]
    distance_m: list[float | None]
    latitude: list[float | None]
    longitude: list[float | None]
    cadence: list[int | None]
    power: list[int | None]
    respiration_rate: list[int | None]
    vertical_speed: list[float | None]


def make_details(time_s: list[int], **channels) -> ActivityDetails:
    """Build an ActivityDetails, filling the channels you don't provide
    with None, and checking that every list has the same length.

        make_details([0, 1, 2], heart_rate=[120, 121, 123])
    """
    unknown = set(channels) - set(CHANNELS)
    if unknown:
        raise ValueError(f"Unknown channels: {sorted(unknown)}")

    n = len(time_s)
    columns = {}
    for name in CHANNELS:
        values = channels.get(name)
        if values is None:
            values = [None] * n
        if len(values) != n:
            raise ValueError(f"Channel '{name}' has {len(values)} values, expected {n}")
        columns[name] = values
    return ActivityDetails(time_s=time_s, **columns)


class ActivityProvider(ABC):
    """Abstract class: it defines WHAT a provider must do, not HOW."""

    # Short identifier stored in Activity.source ("garmin", "fake"...).
    name: str

    # Seconds to wait between two downloads when fetching many recordings.
    detail_pause_s: float = 0.0

    # A provider is created FOR one athlete.
    def __init__(self, athlete_id: int):
        self.athlete_id = athlete_id

    @abstractmethod
    def fetch_activities(self, since: datetime | None = None) -> Iterable[ProviderActivity]:
        """Return the athlete's activities (summaries).

        since=None  -> everything available
        since=date  -> only activities that started AFTER that moment
        Raise ProviderError if the source cannot be reached.
        """

    @abstractmethod
    def download_recording(self, external_id: str, duration_s: int) -> RawRecording:
        """Download the recording of ONE activity, untouched.

        external_id: the id the provider gave us in fetch_activities.
        duration_s:  the activity duration. Real providers don't need it;
                     the fake one uses it to invent data of the right length.
        Raise ProviderError if it cannot be obtained (RateLimitError if
        the source asks us to slow down).
        """
