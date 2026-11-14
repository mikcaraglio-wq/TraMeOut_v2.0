"""Registry of the available providers.

To add a provider: write its file, import it here, add one line to
PROVIDERS. Nothing else in the app changes.
"""
from .base import ActivityProvider, ProviderError
from .fake import FakeProvider

# name used in the API -> class that implements it
PROVIDERS: dict[str, type[ActivityProvider]] = {
    "fake": FakeProvider,
    # "garmin": GarminProvider,   <- step 9b
}

DEFAULT_PROVIDER = "fake"


def get_provider(name: str) -> ActivityProvider:
    """Create the provider called `name`. Raises ValueError if unknown."""
    provider_class = PROVIDERS.get(name)
    if provider_class is None:
        raise ValueError(f"Unknown provider '{name}'. Available: {list(PROVIDERS)}")
    return provider_class()  # we call the class to build an instance


# Re-exported so other files can write `from ..providers import ProviderError`.
__all__ = ["ActivityProvider", "ProviderError", "DEFAULT_PROVIDER", "get_provider"]
