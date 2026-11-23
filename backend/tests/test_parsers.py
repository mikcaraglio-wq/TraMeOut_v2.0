"""Tests of the recording parsers, with hand-made data."""
import gzip
import json

import pytest

from app.parsers import parse_recording
from app.parsers.garmin_json import details_from_payload
from app.providers.base import ProviderError, make_details


# ---------- make_details ----------

def test_make_details_fills_missing_channels_with_none():
    details = make_details([0, 1, 2], heart_rate=[120, 121, 123])
    assert details.heart_rate == [120, 121, 123]
    assert details.power == [None, None, None]


def test_make_details_rejects_channels_of_the_wrong_length():
    with pytest.raises(ValueError):
        make_details([0, 1, 2], heart_rate=[120, 121])


def test_make_details_rejects_unknown_channels():
    with pytest.raises(ValueError):
        make_details([0], blood_pressure=[1])


# ---------- Garmin chart data ----------

def sample_payload():
    return {
        "metricDescriptors": [
            {"metricsIndex": 0, "key": "directTimestamp"},
            {"metricsIndex": 1, "key": "directHeartRate"},
            {"metricsIndex": 2, "key": "directSpeed"},
            {"metricsIndex": 3, "key": "directRunCadence"},
            {"metricsIndex": 4, "key": "directLatitude"},
            {"metricsIndex": 5, "key": "directLongitude"},
        ],
        "activityDetailMetrics": [
            {"metrics": [1_000_000, 120.0, 3.0, 80.0, 45.1234567, 9.5]},
            {"metrics": [1_005_000, 125.4, None, None, None, None]},  # sensors off
            {"metrics": [None, 130.0, 3.2, 82.0, 45.2, 9.6]},         # no timestamp
        ],
    }


def test_garmin_json_translation():
    d = details_from_payload(sample_payload())

    assert d.time_s == [0, 5]            # ms -> seconds since the start
    assert d.heart_rate == [120, 125]    # rounded to int
    assert d.speed_ms == [3.0, None]
    assert d.cadence == [80, None]
    assert d.latitude == [45.123457, None]  # rounded to 6 decimals
    assert d.altitude_m == [None, None]     # this payload has no elevation
    assert d.power == [None, None]


def test_garmin_json_reads_the_other_channels():
    payload = {
        "metricDescriptors": [
            {"metricsIndex": 0, "key": "directTimestamp"},
            {"metricsIndex": 1, "key": "directElevation"},
            {"metricsIndex": 2, "key": "sumDistance"},
            {"metricsIndex": 3, "key": "directPower"},
            {"metricsIndex": 4, "key": "directRespirationRate"},
            {"metricsIndex": 5, "key": "directVerticalSpeed"},
        ],
        "activityDetailMetrics": [
            {"metrics": [1_000_000, 1500.04, 0.0, 210.4, 22.0, 0.04]},
            {"metrics": [1_001_000, 1500.96, 2.56, 215.6, 23.0, 0.26]},
        ],
    }
    d = details_from_payload(payload)

    assert d.altitude_m == [1500.0, 1501.0]   # 1 decimal
    assert d.distance_m == [0.0, 2.6]
    assert d.power == [210, 216]              # rounded to int
    assert d.respiration_rate == [22, 23]
    assert d.vertical_speed == [0.0, 0.3]


def test_bike_cadence_is_used_when_there_is_no_run_cadence():
    payload = {
        "metricDescriptors": [
            {"metricsIndex": 0, "key": "directTimestamp"},
            {"metricsIndex": 1, "key": "directBikeCadence"},
        ],
        "activityDetailMetrics": [{"metrics": [1_000_000, 90.0]}],
    }
    assert details_from_payload(payload).cadence == [90]


def test_garmin_json_gz_goes_through_the_registry():
    data = gzip.compress(json.dumps(sample_payload()).encode("utf-8"))
    assert parse_recording("garmin_json_gz", data).heart_rate == [120, 125]


def test_garmin_json_without_sensor_data_is_an_empty_series():
    """A manual activity: valid answer, stored empty, never requested again."""
    d = details_from_payload({"metricDescriptors": [], "activityDetailMetrics": []})
    assert d.time_s == []
    assert d.heart_rate == []
    assert d.latitude == []


def test_garmin_json_unrecognised_format_lists_available_keys():
    payload = {
        "metricDescriptors": [{"metricsIndex": 0, "key": "somethingNew"}],
        "activityDetailMetrics": [{"metrics": [1]}],
    }
    with pytest.raises(ProviderError) as error:
        details_from_payload(payload)
    assert "somethingNew" in str(error.value)  # self-diagnosing message


def test_corrupt_gzip_is_reported():
    with pytest.raises(ProviderError):
        parse_recording("garmin_json_gz", b"not gzip at all")


def test_unknown_format_is_reported():
    with pytest.raises(ProviderError) as error:
        parse_recording("xyz", b"")
    assert "xyz" in str(error.value)
