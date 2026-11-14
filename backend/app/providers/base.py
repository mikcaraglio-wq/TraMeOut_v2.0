"""The contract every data source (Garmin, Suunto, Polar...) must follow.

The idea: each provider speaks its own language (field names, sport names,
units). Its only job is to TRANSLATE that into the common shape below.
Everything else in the app (sync service, database, API, frontend)
only knows this common shape.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Iterable


class ProviderError(Exception):
    """Raised by a provider when something goes wrong with the source
    (wrong password, service unreachable...). The router turns it into
    an HTTP error; the provider itself knows nothing about HTTP."""


class RateLimitError(ProviderError):
    """The source asked us to slow down (HTTP 429 and similar).

    It IS a ProviderError (the `(ProviderError)` means inheritance), so
    code that catches ProviderError still catches it. Code that wants to
    treat it specially, like the download loop, can catch it FIRST.
    """


@dataclass
class ProviderActivity:
    """One activity, in OUR format, as produced by any provider.

    A dataclass is a class made only to hold data: Python writes
    __init__ for us. The field names are the same as the Activity
    columns in models.py on purpose (see sync service).

    Rules every provider must respect:
      - external_id: the id in the original system, as text, stable
        over time (this is what lets us recognise it next time)
      - sport: OUR vocabulary: "running", "cycling", "swimming",
        "strength" or "other". Garmin's "trail_running" or
        "treadmill_running" must be translated to "running" here.
      - start_time: local time of the activity, without timezone
      - duration_s in seconds, distance_m in meters
    """
    external_id: str
    name: str
    sport: str
    start_time: datetime
    duration_s: int
    distance_m: float | None = None
    avg_hr: int | None = None


class ActivityProvider(ABC):
    """Abstract class: it defines WHAT a provider must do, not HOW.
    You cannot create an instance of it directly; only of subclasses
    that implement all the @abstractmethod methods."""

    # Short identifier stored in Activity.source ("garmin", "fake"...).
    name: str
    # Seconds to wait between two requests when downloading many details.
    # Real providers set this to be gentle with the remote service;
    # the fake one needs no pause.
    detail_pause_s: float = 0.0

    # This method MUST be indented inside the class.
    # A provider is created FOR one athlete: Garmin needs the id to find
    # that athlete's saved login. Subclasses (FakeProvider, GarminProvider)
    # inherit it automatically, so they don't need their own __init__.
    # Without it, Python says "GarminProvider() takes no arguments",
    # because a class with no __init__ cannot receive any.
    def __init__(self, athlete_id: int):
        self.athlete_id = athlete_id

    @abstractmethod
    def fetch_activities(self, since: datetime | None = None) -> Iterable[ProviderActivity]:
        """Return the athlete's activities.

        since=None  -> everything available
        since=date  -> only activities that started AFTER that moment
                       (this is what makes "download only new" cheap)

        Raise ProviderError if the source cannot be reached.
        """


class ActivityDetails:
	"""Abstract class: it defines WHAT an activity shpuld look like
	"""
	
