"""Registry of recording parsers, keyed by RawRecording.format.

To support a new recording format (for example a FIT file for full
resolution): write a parser function (bytes -> ActivityDetails) and add
one line to PARSERS. Recordings in different formats can coexist in the
same database, because each stored recording remembers its format.
"""
from typing import Callable

from ..providers.base import ActivityDetails, ProviderError
from .fake_json import parse_fake_json
from .garmin_json import parse_garmin_json_gz

PARSERS: dict[str, Callable[[bytes], ActivityDetails]] = {
    "garmin_json_gz": parse_garmin_json_gz,
    "fake_json": parse_fake_json,
}


def parse_recording(recording_format: str, data: bytes) -> ActivityDetails:
    """Pick the parser for this format and run it."""
    parser = PARSERS.get(recording_format)
    if parser is None:
        raise ProviderError(f"No parser for recording format '{recording_format}'.")
    return parser(data)
