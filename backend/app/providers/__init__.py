"""Registry of the available providers.

To add a provider: write its file, import it here, add one line to
PROVIDERS. Nothing else in the app changes.
"""
from .base import ActivityProvider, ProviderError, RateLimitError
from .fake import FakeProvider
from .garmin import GarminProvider

# name used in the API -> class that implements it
PROVIDERS: dict[str, type[ActivityProvider]] = {
    "fake": FakeProvider,
    "garmin": GarminProvider,
}

DEFAULT_PROVIDER = "garmin"


def get_provider(name: str, athlete_id: int) -> ActivityProvider:
    """Create the provider called `name`, working for one athlete.
    Raises ValueError if the name is unknown."""
    provider_class = PROVIDERS.get(name)
    if provider_class is None:
        raise ValueError(f"Unknown provider '{name}'. Available: {list(PROVIDERS)}")
    return provider_class(athlete_id)


__all__ = [
    "ActivityProvider",
    "ProviderError",
    "RateLimitError",
    "DEFAULT_PROVIDER",
    "get_provider",
]
