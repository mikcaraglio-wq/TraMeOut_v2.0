"""Parser for the fake provider's recordings (plain JSON), so that the
fake source goes through the same pipeline as a real one."""
import json

from ..providers.base import ActivityDetails, make_details


def parse_fake_json(data: bytes) -> ActivityDetails:
    columns = json.loads(data.decode("utf-8"))
    time_s = columns.pop("time_s")
    return make_details(time_s, **columns)
