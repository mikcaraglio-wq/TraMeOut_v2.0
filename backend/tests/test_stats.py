"""Tests of the statistics service (services/stats.py).

Pattern of every test: ARRANGE (prepare data), ACT (call the code),
ASSERT (check the result against a number computed BY HAND).
"""
from datetime import datetime

from app.services import stats
from tests.helpers import add_activity, make_athlete


def test_stats_of_athlete_without_activities_are_zero(db):
    athlete = make_athlete(db)
    result = stats.get_athlete_stats(db, athlete.id)
    assert result == {"total_time_s": 0, "running_time_s": 0, "activity_count": 0}


def test_totals_and_running_time(db):
    athlete = make_athlete(db)
    add_activity(db, athlete.id, "running", duration_s=3600)
    add_activity(db, athlete.id, "cycling", duration_s=1800)
    add_activity(db, athlete.id, "running", duration_s=600)

    result = stats.get_athlete_stats(db, athlete.id)

    assert result["total_time_s"] == 6000    # 3600 + 1800 + 600
    assert result["running_time_s"] == 4200  # 3600 + 600
    assert result["activity_count"] == 3


def test_activities_of_other_athletes_are_not_counted(db):
    anna = make_athlete(db, "Anna")
    marco = make_athlete(db, "Marco")
    add_activity(db, anna.id, "running", duration_s=1000)
    add_activity(db, marco.id, "running", duration_s=5000)

    assert stats.get_athlete_stats(db, anna.id)["total_time_s"] == 1000


def test_running_per_year_fills_missing_years_with_zero(db):
    athlete = make_athlete(db)
    add_activity(db, athlete.id, "running", datetime(2022, 5, 1), 1000)
    add_activity(db, athlete.id, "running", datetime(2024, 5, 1), 2000)
    # Not running: must be ignored, even in a year with no running.
    add_activity(db, athlete.id, "cycling", datetime(2023, 5, 1), 9999)

    result = stats.get_running_time_per_year(db, athlete.id)

    assert result == [
        {"year": 2022, "running_time_s": 1000},
        {"year": 2023, "running_time_s": 0},  # the filled gap
        {"year": 2024, "running_time_s": 2000},
    ]


def test_running_per_year_is_empty_without_running(db):
    athlete = make_athlete(db)
    add_activity(db, athlete.id, "cycling")
    assert stats.get_running_time_per_year(db, athlete.id) == []
