"""Tests of the weekly reports (services/reports.py and its endpoints)."""
from datetime import date, datetime

from app import models
from app.services import reports
from tests.helpers import make_athlete

# Zone limits z0..z5 used below: HR < 100 is z0, 100-119 z1, 120-139 z2,
# 140-159 z3, 160-179 z4, 180+ z5.
LIMITS = dict(
    z0_threshold_hr=100, z1_threshold_hr=120, z2_threshold_hr=140,
    z3_threshold_hr=160, z4_threshold_hr=180, z5_threshold_hr=200,
)


def add(db, athlete_id, category, start, duration_s=3600, elevation=None,
        hr=None, limits=True):
    """Add an activity; `hr` (a list, 1 sample per second) adds its recording."""
    activity = models.Activity(
        athlete_id=athlete_id, source="test", name="t", sport=category,
        sport_category=category, start_time=start, duration_s=duration_s,
        elevationGain_m=elevation, **(LIMITS if limits else {}),
    )
    if hr is not None:
        activity.detail = models.ActivityDetail(
            samples={"time_s": list(range(len(hr))), "heart_rate": hr}
        )
    db.add(activity)
    db.commit()


def test_every_sport_has_a_suffix():
    from app.sports import SPORTS
    assert set(SPORTS) == set(reports.SPORT_SUFFIX)


def test_week_starts_on_monday():
    assert reports.monday_of(date(2025, 3, 16)) == date(2025, 3, 10)  # Sunday
    assert reports.monday_of(date(2025, 3, 10)) == date(2025, 3, 10)  # Monday


def test_months_before_clamps_the_day():
    assert reports.months_before(date(2025, 3, 31), 1) == date(2025, 2, 28)
    assert reports.months_before(date(2025, 2, 10), 4) == date(2024, 10, 10)


def test_time_in_zones_skips_pauses():
    # 5 s at 90 bpm (z0), then a 1000 s pause, then 3 s at 150 (z3).
    seconds = reports.time_in_zones(
        [0, 1, 2, 3, 4, 1004, 1005, 1006],
        [90, 90, 90, 90, 90, 150, 150, 150],
        [100, 120, 140, 160, 180, 200],
    )
    assert seconds == [4, 0, 0, 2, 0, 0]


def test_time_in_zones_without_limits_is_none():
    assert reports.time_in_zones([0, 1, 2], [100, 100, 100], None) is None


def test_recalculate_all_builds_weeks(db):
    athlete = make_athlete(db)
    # Monday 10 March and Sunday 16 March 2025: same week.
    add(db, athlete.id, "running", datetime(2025, 3, 10, 8), 3600, 500,
        hr=[130] * 61)  # 60 s in z2
    add(db, athlete.id, "backcountry_skiing", datetime(2025, 3, 16, 8), 7200, 1500)
    # Next week.
    add(db, athlete.id, "strength", datetime(2025, 3, 17, 8), 1800)

    result = reports.recalculate_weekly(db, athlete.id, "all")
    assert result["weeks_written"] == 2

    weeks = {w.week: w for w in db.query(models.WeeklySummary).all()}
    w1 = weeks[date(2025, 3, 10)]
    assert w1.total_time == 10800
    assert w1.total_time_running == 3600
    assert w1.total_time_bc == 7200
    assert w1.number_activities == 2
    assert w1.total_elevationGain == 2000
    assert w1.total__elevationGain_bc == 1500
    assert w1.z2_time == 60 and w1.z2_time_running == 60
    assert w1.z2_time_bc == 0  # no recording: no zone time

    w2 = weeks[date(2025, 3, 17)]
    assert w2.total_time_strength == 1800
    assert w2.total_time == 1800


def test_activity_without_thresholds_has_no_zone_time(db):
    athlete = make_athlete(db)
    add(db, athlete.id, "running", datetime(2025, 3, 10, 8), 100,
        hr=[130] * 101, limits=False)
    reports.recalculate_weekly(db, athlete.id, "all")
    week = db.query(models.WeeklySummary).one()
    assert week.total_time == 100
    assert week.z2_time == 0


def test_recalculate_new_only_rebuilds_from_latest_week(db):
    athlete = make_athlete(db)
    add(db, athlete.id, "running", datetime(2025, 3, 3, 8), 1000)
    add(db, athlete.id, "running", datetime(2025, 3, 10, 8), 1000)
    reports.recalculate_weekly(db, athlete.id, "all")

    add(db, athlete.id, "running", datetime(2025, 3, 11, 8), 500)  # latest week
    result = reports.recalculate_weekly(db, athlete.id, "new")

    assert result["since"] == date(2025, 3, 10)
    assert result["weeks_written"] == 1
    weeks = {w.week: w.total_time for w in db.query(models.WeeklySummary).all()}
    assert weeks == {date(2025, 3, 3): 1000, date(2025, 3, 10): 1500}


def test_recalculate_all_is_idempotent_and_per_athlete(db):
    anna, marco = make_athlete(db, "Anna"), make_athlete(db, "Marco")
    add(db, anna.id, "running", datetime(2025, 3, 10, 8), 1000)
    add(db, marco.id, "running", datetime(2025, 3, 10, 8), 2000)
    reports.recalculate_weekly(db, anna.id, "all")
    reports.recalculate_weekly(db, marco.id, "all")
    reports.recalculate_weekly(db, anna.id, "all")  # again: no duplicates

    assert db.query(models.WeeklySummary).count() == 2


def test_weekly_report_fills_empty_weeks(db):
    athlete = make_athlete(db)
    add(db, athlete.id, "running", datetime(2025, 3, 3, 8), 1000)
    add(db, athlete.id, "running", datetime(2025, 3, 17, 8), 2000)
    reports.recalculate_weekly(db, athlete.id, "all")

    rows = reports.get_weekly_report(db, athlete.id, date(2025, 3, 1), date(2025, 3, 20))

    assert [r["week"] for r in rows] == ["2025-02-24", "2025-03-03", "2025-03-10", "2025-03-17"]
    assert [r["total_time"] for r in rows] == [0, 1000, 0, 2000]


def test_sum_weeks_adds_the_window(db):
    athlete = make_athlete(db)
    add(db, athlete.id, "running", datetime(2025, 3, 3, 8), 1000, 100)
    add(db, athlete.id, "running", datetime(2025, 3, 17, 8), 2000, 50)
    add(db, athlete.id, "cycling", datetime(2025, 3, 17, 9), 500)
    reports.recalculate_weekly(db, athlete.id, "all")

    rows = reports.get_weekly_report(db, athlete.id, date(2025, 3, 1), date(2025, 3, 20))
    totals = reports.sum_weeks(rows)

    assert totals["total_time"] == 3500
    assert totals["total_time_running"] == 3000
    assert totals["number_activities"] == 3
    assert totals["total_elevationGain"] == 150


def test_weekly_endpoints(client, db):
    athlete = make_athlete(db)
    add(db, athlete.id, "running", datetime(2025, 3, 10, 8), 1000)

    response = client.post(f"/athletes/{athlete.id}/reports/weekly/recalculate?mode=all")
    assert response.status_code == 200
    assert response.json()["weeks_written"] == 1

    response = client.get(
        f"/athletes/{athlete.id}/reports/weekly?start=2025-03-10&end=2025-03-12"
    )
    assert response.status_code == 200
    report = response.json()
    assert report["weeks"][0]["total_time_running"] == 1000
    assert report["totals"]["total_time_running"] == 1000

    assert client.get(
        f"/athletes/{athlete.id}/reports/weekly?start=2025-04-01&end=2025-03-01"
    ).status_code == 400
    assert client.post("/athletes/999/reports/weekly/recalculate").status_code == 404
