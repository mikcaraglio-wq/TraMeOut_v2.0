"""Tests of the Garmin -> our-format translation.

We test ONLY the translation of a sample dictionary. We never contact
Garmin from tests: it would be slow, flaky and would use real accounts.
"""
from datetime import datetime

from app.providers.garmin import GarminProvider


def raw_activity(**overrides):
    """A sample in the shape Garmin returns; tests change what they need."""
    item = {
        "activityId": 123456789,
        "activityName": "Morning Run",
        "startTimeLocal": "2025-03-14 07:30:00",
        "duration": 1800.4,   # Garmin sends float seconds
        "distance": 6000.0,
        "averageHR": 150.6,   # ... and float heart rate
        "activityType": {"typeKey": "running"},
    }
    item.update(overrides)
    return item


def test_basic_translation():
    a = GarminProvider._translate(raw_activity())
    assert a.external_id == "123456789"          # number -> text
    assert a.sport == "running"
    assert a.start_time == datetime(2025, 3, 14, 7, 30)
    assert a.duration_s == 1800                  # rounded to int
    assert a.avg_hr == 151
    assert a.distance_m == 6000.0


def test_running_variants_count_as_running():
    for type_key in ["trail_running", "treadmill_running", "track_running"]:
        a = GarminProvider._translate(
            raw_activity(activityType={"typeKey": type_key})
        )
        assert a.sport == "running", type_key


def test_unknown_sport_becomes_other():
    a = GarminProvider._translate(
        raw_activity(activityType={"typeKey": "kite_surfing"})
    )
    assert a.sport == "other"


def test_zero_distance_becomes_none():
    a = GarminProvider._translate(raw_activity(distance=0.0))
    assert a.distance_m is None


def test_missing_heart_rate_becomes_none():
    a = GarminProvider._translate(raw_activity(averageHR=None))
    assert a.avg_hr is None
