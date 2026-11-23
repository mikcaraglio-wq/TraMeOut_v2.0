"""Tests of the Garmin -> our-format translation of activity SUMMARIES.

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
    assert a.sport == "running"                  # Garmin's own type key
    assert a.sport_category == "running"         # our category
    assert a.start_time == datetime(2025, 3, 14, 7, 30)
    assert a.duration_s == 1800                  # rounded to int
    assert a.avg_hr == 151
    assert a.distance_m == 6000.0


def test_running_variants_count_as_running():
    for type_key in ["trail_running", "treadmill_running", "track_running"]:
        a = GarminProvider._translate(raw_activity(activityType={"typeKey": type_key}))
        assert a.sport == type_key            # the original name is kept...
        assert a.sport_category == "running"  # ...and the category groups it


def test_unknown_sport_becomes_other():
    a = GarminProvider._translate(raw_activity(activityType={"typeKey": "kite_surfing"}))
    assert a.sport == "kite_surfing"
    assert a.sport_category == "other"


def test_sport_categories_of_the_sports_we_report():
    expected = {
        "road_biking": "cycling",
        "backcountry_skiing": "backcountry_skiing",
        "cross_country_skiing_ws": "cross_country_skiing",
        "strength_training": "strength",
        "yoga": "flexibility",
        "bouldering": "climbing",
        "hiking": "other",
    }
    for type_key, category in expected.items():
        a = GarminProvider._translate(raw_activity(activityType={"typeKey": type_key}))
        assert a.sport_category == category, type_key


def test_elevation_gain_is_kept():
    a = GarminProvider._translate(raw_activity(elevationGain=350.5))
    assert a.elevationGain_m == 350.5


def test_zero_or_missing_elevation_gain_becomes_none():
    assert GarminProvider._translate(raw_activity(elevationGain=0.0)).elevationGain_m is None
    assert GarminProvider._translate(raw_activity()).elevationGain_m is None


def test_the_complete_garmin_record_is_kept_untouched():
    item = raw_activity(maxHR=181)
    a = GarminProvider._translate(item)
    assert a.raw == item


def test_zero_distance_becomes_none():
    a = GarminProvider._translate(raw_activity(distance=0.0))
    assert a.distance_m is None


def test_missing_heart_rate_becomes_none():
    a = GarminProvider._translate(raw_activity(averageHR=None))
    assert a.avg_hr is None
