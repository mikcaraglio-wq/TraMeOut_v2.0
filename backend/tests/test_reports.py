"""Tests of the weekly, monthly, quadrimesterly and yearly reports
(services/reports.py and its endpoints)."""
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
        hr=None, limits=True, distance=None):
    """Add an activity; `hr` (a list, 1 sample per second) adds its recording."""
    activity = models.Activity(
        athlete_id=athlete_id, source="test", name="t", sport=category,
        sport_category=category, start_time=start, duration_s=duration_s,
        elevationGain_m=elevation, distance_m=distance,
        **(LIMITS if limits else {}),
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
    assert w1.total_elevationGain_bc == 1500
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

    assert [r["period"] for r in rows] == ["2025-02-24", "2025-03-03", "2025-03-10", "2025-03-17"]
    assert [r["total_time"] for r in rows] == [0, 1000, 0, 2000]


def test_weekly_endpoints(client, db):
    athlete = make_athlete(db)
    add(db, athlete.id, "running", datetime(2025, 3, 10, 8), 1000)

    response = client.post(f"/athletes/{athlete.id}/reports/all/recalculate?mode=all")
    assert response.status_code == 200
    assert response.json()["weeks_written"] == 1

    response = client.get(
        f"/athletes/{athlete.id}/reports/weekly?start=2025-03-10&end=2025-03-12"
    )
    assert response.status_code == 200
    assert response.json()[0]["total_time_running"] == 1000


# ---------- helpers: first day of each period ----------

def test_first_day_of_month_and_year():
    assert reports.first_day_of_month(date(2025, 3, 31)) == date(2025, 3, 1)
    assert reports.first_day_of_year(date(2025, 12, 31)) == date(2025, 1, 1)


def test_quadrimesters_are_jan_may_and_sep():
    first = reports.first_day_of_quadrimester
    assert first(date(2025, 1, 1)) == date(2025, 1, 1)
    assert first(date(2025, 4, 30)) == date(2025, 1, 1)   # last day of the 1st
    assert first(date(2025, 5, 1)) == date(2025, 5, 1)    # first day of the 2nd
    assert first(date(2025, 8, 31)) == date(2025, 5, 1)
    assert first(date(2025, 9, 1)) == date(2025, 9, 1)
    assert first(date(2025, 12, 31)) == date(2025, 9, 1)


# ---------- zones and sports: the small pure functions ----------

LIMIT_LIST = [100, 120, 140, 160, 180, 200]


def test_zone_of_hr_limits_belong_to_the_zone_above():
    assert reports.zone_of_hr(None, LIMIT_LIST) is None
    assert reports.zone_of_hr(99, LIMIT_LIST) == 0
    assert reports.zone_of_hr(100, LIMIT_LIST) == 1   # the lower limit is IN the zone
    assert reports.zone_of_hr(179, LIMIT_LIST) == 4
    assert reports.zone_of_hr(180, LIMIT_LIST) == 5
    assert reports.zone_of_hr(250, LIMIT_LIST) == 5   # above max HR is still zone 5


def test_time_in_zones_needs_two_samples_and_some_heart_rate():
    assert reports.time_in_zones([0], [130], LIMIT_LIST) is None
    assert reports.time_in_zones([0, 1, 2], [None, None, None], LIMIT_LIST) is None


def test_unknown_sport_counts_as_other():
    week = reports._empty_week()
    reports.add_activity_to_week(week, "swimming", 100, None, None, None)
    assert week["total_time_other"] == 100
    assert week["number_activities_other"] == 1
    assert week["total_time"] == 100


# ---------- distance and elevation ----------

def test_distance_and_elevation_are_summed_per_sport(db):
    athlete = make_athlete(db)
    add(db, athlete.id, "running", datetime(2025, 3, 10, 8), 3600, 300, distance=10_000)
    add(db, athlete.id, "cycling", datetime(2025, 3, 11, 8), 3600, 700, distance=30_000)
    add(db, athlete.id, "strength", datetime(2025, 3, 12, 8), 1800)  # no distance column
    reports.recalculate_weekly(db, athlete.id, "all")

    week = db.query(models.WeeklySummary).one()
    assert week.total_distance == 40_000
    assert week.total_distance_running == 10_000
    assert week.total_distance_cycling == 30_000
    assert week.total_elevationGain == 1000
    assert week.total_elevationGain_running == 300
    assert week.total_elevationGain_cycling == 700
    assert week.number_activities == 3


# ---------- weeks across a year boundary ----------

def test_week_of_new_year_starts_in_the_previous_year(db):
    athlete = make_athlete(db)
    add(db, athlete.id, "running", datetime(2025, 1, 1, 8), 1000)  # a Wednesday
    reports.recalculate_weekly(db, athlete.id, "all")

    rows = reports.get_weekly_report(db, athlete.id, date(2025, 1, 1), date(2025, 1, 1))

    assert [r["period"] for r in rows] == ["2024-12-30"]
    assert rows[0]["total_time"] == 1000


# ---------- monthly ----------

def test_monthly_report_fills_empty_months(db):
    athlete = make_athlete(db)
    add(db, athlete.id, "running", datetime(2025, 1, 15, 8), 1000)
    add(db, athlete.id, "running", datetime(2025, 1, 31, 23, 30), 500)  # same month
    add(db, athlete.id, "running", datetime(2025, 3, 20, 8), 2000)
    result = reports.recalculate_monthly(db, athlete.id, "all")
    assert result["months_written"] == 2

    rows = reports.get_monthly_report(db, athlete.id, date(2025, 1, 10), date(2025, 3, 25))

    assert [r["period"] for r in rows] == ["2025-01-01", "2025-02-01", "2025-03-01"]
    assert [r["total_time"] for r in rows] == [1500, 0, 2000]
    assert [r["number_activities"] for r in rows] == [2, 0, 1]


def test_monthly_report_goes_over_the_new_year(db):
    athlete = make_athlete(db)
    add(db, athlete.id, "running", datetime(2024, 12, 31, 8), 1000)
    add(db, athlete.id, "running", datetime(2025, 1, 1, 8), 2000)
    reports.recalculate_monthly(db, athlete.id, "all")

    rows = reports.get_monthly_report(db, athlete.id, date(2024, 12, 1), date(2025, 1, 31))

    assert [r["period"] for r in rows] == ["2024-12-01", "2025-01-01"]
    assert [r["total_time"] for r in rows] == [1000, 2000]


def test_monthly_new_only_rebuilds_from_latest_month(db):
    athlete = make_athlete(db)
    add(db, athlete.id, "running", datetime(2025, 2, 10, 8), 1000)
    add(db, athlete.id, "running", datetime(2025, 3, 10, 8), 1000)
    reports.recalculate_monthly(db, athlete.id, "all")

    add(db, athlete.id, "running", datetime(2025, 3, 20, 8), 500)
    result = reports.recalculate_monthly(db, athlete.id, "new")

    assert result["since"] == date(2025, 3, 1)
    assert result["months_written"] == 1
    months = {m.month: m.total_time for m in db.query(models.MonthlySummary).all()}
    assert months == {date(2025, 2, 1): 1000, date(2025, 3, 1): 1500}


def test_monthly_zone_time_adds_up_the_weeks(db):
    athlete = make_athlete(db)
    # Two different weeks of March, 60 s in z2 each.
    add(db, athlete.id, "running", datetime(2025, 3, 3, 8), 3600, hr=[130] * 61)
    add(db, athlete.id, "running", datetime(2025, 3, 12, 8), 3600, hr=[130] * 61)
    reports.recalculate_weekly(db, athlete.id, "all")
    reports.recalculate_monthly(db, athlete.id, "all")

    month = db.query(models.MonthlySummary).one()
    assert month.z2_time == 120
    assert month.z2_time_running == 120
    assert db.query(models.WeeklySummary).count() == 2


# ---------- quadrimesterly ----------

def test_quadrimesterly_report_fills_empty_quadrimesters(db):
    athlete = make_athlete(db)
    add(db, athlete.id, "running", datetime(2025, 2, 10, 8), 1000)   # Jan-Apr
    add(db, athlete.id, "running", datetime(2025, 10, 5, 8), 2000)   # Sep-Dec
    result = reports.recalculate_quadrimesterly(db, athlete.id, "all")
    assert result["quadrimesters_written"] == 2

    rows = reports.get_quadrimesterly_report(
        db, athlete.id, date(2025, 1, 1), date(2025, 12, 31)
    )

    assert [r["period"] for r in rows] == ["2025-01-01", "2025-05-01", "2025-09-01"]
    assert [r["total_time"] for r in rows] == [1000, 0, 2000]


def test_quadrimester_boundary_is_the_first_of_may(db):
    athlete = make_athlete(db)
    add(db, athlete.id, "running", datetime(2025, 4, 30, 23, 59), 1000)
    add(db, athlete.id, "running", datetime(2025, 5, 1, 0, 0), 2000)
    reports.recalculate_quadrimesterly(db, athlete.id, "all")

    rows = {q.quadrimester: q.total_time for q in db.query(models.QuadrimesterlySummary)}

    assert rows == {date(2025, 1, 1): 1000, date(2025, 5, 1): 2000}


def test_quadrimesterly_new_only_rebuilds_from_latest_quadrimester(db):
    athlete = make_athlete(db)
    add(db, athlete.id, "running", datetime(2025, 2, 10, 8), 1000)
    add(db, athlete.id, "running", datetime(2025, 6, 10, 8), 1000)
    reports.recalculate_quadrimesterly(db, athlete.id, "all")

    add(db, athlete.id, "running", datetime(2025, 7, 1, 8), 500)
    result = reports.recalculate_quadrimesterly(db, athlete.id, "new")

    assert result["since"] == date(2025, 5, 1)
    assert result["quadrimesters_written"] == 1
    rows = {q.quadrimester: q.total_time for q in db.query(models.QuadrimesterlySummary)}
    assert rows == {date(2025, 1, 1): 1000, date(2025, 5, 1): 1500}


# ---------- yearly ----------

def test_yearly_report_fills_empty_years(db):
    athlete = make_athlete(db)
    add(db, athlete.id, "running", datetime(2023, 6, 1, 8), 1000)
    add(db, athlete.id, "running", datetime(2025, 2, 1, 8), 2000)
    result = reports.recalculate_yearly(db, athlete.id, "all")
    assert result["years_written"] == 2

    rows = reports.get_yearly_report(db, athlete.id, date(2023, 3, 1), date(2025, 9, 1))

    assert [r["period"] for r in rows] == ["2023-01-01", "2024-01-01", "2025-01-01"]
    assert [r["total_time"] for r in rows] == [1000, 0, 2000]


def test_yearly_boundary_is_the_first_of_january(db):
    athlete = make_athlete(db)
    add(db, athlete.id, "running", datetime(2024, 12, 31, 23, 59), 1000)
    add(db, athlete.id, "running", datetime(2025, 1, 1, 0, 0), 2000)
    reports.recalculate_yearly(db, athlete.id, "all")

    rows = {y.year: y.total_time for y in db.query(models.YearlySummary)}

    assert rows == {date(2024, 1, 1): 1000, date(2025, 1, 1): 2000}


def test_yearly_new_only_rebuilds_from_latest_year(db):
    athlete = make_athlete(db)
    add(db, athlete.id, "running", datetime(2024, 5, 1, 8), 1000)
    add(db, athlete.id, "running", datetime(2025, 5, 1, 8), 1000)
    reports.recalculate_yearly(db, athlete.id, "all")

    add(db, athlete.id, "running", datetime(2025, 6, 1, 8), 500)
    result = reports.recalculate_yearly(db, athlete.id, "new")

    assert result["since"] == date(2025, 1, 1)
    assert result["years_written"] == 1
    rows = {y.year: y.total_time for y in db.query(models.YearlySummary)}
    assert rows == {date(2024, 1, 1): 1000, date(2025, 1, 1): 1500}


# ---------- default windows (end given, start left out) ----------

def test_default_windows_of_each_report(db):
    athlete = make_athlete(db)
    end = date(2025, 6, 15)

    weekly = reports.get_weekly_report(db, athlete.id, end=end)           # past 4 months
    monthly = reports.get_monthly_report(db, athlete.id, end=end)         # past 18 months
    quadri = reports.get_quadrimesterly_report(db, athlete.id, end=end)   # past 12 quadrimesters
    yearly = reports.get_yearly_report(db, athlete.id, end=end)           # past 4 years

    assert (weekly[0]["period"], weekly[-1]["period"]) == ("2025-02-10", "2025-06-09")
    assert (monthly[0]["period"], monthly[-1]["period"]) == ("2023-12-01", "2025-06-01")
    assert (quadri[0]["period"], quadri[-1]["period"]) == ("2021-05-01", "2025-05-01")
    assert (yearly[0]["period"], yearly[-1]["period"]) == ("2021-01-01", "2025-01-01")
    assert [len(weekly), len(monthly), len(quadri), len(yearly)] == [18, 19, 13, 5]


# ---------- recalculate_all ----------

def test_recalculate_all_without_activities_writes_nothing(db):
    athlete = make_athlete(db)

    assert reports.recalculate_all(db, athlete.id, "all") == {
        "mode": "all", "weeks_written": 0, "months_written": 0,
        "quadrimesters_written": 0, "years_written": 0, "since": None,
    }
    assert reports.recalculate_all(db, athlete.id, "new")["weeks_written"] == 0


def test_recalculate_all_builds_the_four_reports(db):
    athlete = make_athlete(db)
    # Two different weeks, same month, quadrimester and year.
    add(db, athlete.id, "running", datetime(2025, 3, 10, 8), 1000)
    add(db, athlete.id, "running", datetime(2025, 3, 17, 8), 2000)

    result = reports.recalculate_all(db, athlete.id, "all")

    assert result["mode"] == "all"
    assert result["weeks_written"] == 2
    assert result["months_written"] == 1
    assert result["quadrimesters_written"] == 1
    assert result["years_written"] == 1
    assert db.query(models.MonthlySummary).one().total_time == 3000
    assert db.query(models.QuadrimesterlySummary).one().total_time == 3000
    assert db.query(models.YearlySummary).one().total_time == 3000


def test_recalculate_all_new_updates_the_latest_period_of_each_report(db):
    athlete = make_athlete(db)
    add(db, athlete.id, "running", datetime(2025, 3, 10, 8), 1000)
    add(db, athlete.id, "running", datetime(2025, 3, 17, 8), 2000)
    reports.recalculate_all(db, athlete.id, "all")

    add(db, athlete.id, "running", datetime(2025, 3, 18, 8), 500)  # the latest week
    reports.recalculate_all(db, athlete.id, "new")

    weeks = {w.week: w.total_time for w in db.query(models.WeeklySummary)}
    assert weeks == {date(2025, 3, 10): 1000, date(2025, 3, 17): 2500}
    # Still one row per period (nothing duplicated), with the new total.
    assert db.query(models.MonthlySummary).one().total_time == 3500
    assert db.query(models.QuadrimesterlySummary).one().total_time == 3500
    assert db.query(models.YearlySummary).one().total_time == 3500


def test_recalculate_all_is_idempotent_and_per_athlete_in_every_table(db):
    anna, marco = make_athlete(db, "Anna"), make_athlete(db, "Marco")
    add(db, anna.id, "running", datetime(2025, 3, 10, 8), 1000)
    add(db, marco.id, "running", datetime(2025, 3, 10, 8), 2000)

    reports.recalculate_all(db, anna.id, "all")
    reports.recalculate_all(db, marco.id, "all")
    reports.recalculate_all(db, anna.id, "all")  # again: no duplicates

    for table in (models.WeeklySummary, models.MonthlySummary,
                  models.QuadrimesterlySummary, models.YearlySummary):
        assert db.query(table).count() == 2, table.__tablename__
    assert db.query(models.MonthlySummary).filter_by(athlete_id=marco.id).one().total_time == 2000


def test_deleting_athlete_deletes_all_their_reports(db):
    athlete = make_athlete(db)
    add(db, athlete.id, "running", datetime(2025, 3, 10, 8), 1000)
    reports.recalculate_all(db, athlete.id, "all")

    db.delete(athlete)
    db.commit()

    for table in (models.WeeklySummary, models.MonthlySummary,
                  models.QuadrimesterlySummary, models.YearlySummary):
        assert db.query(table).count() == 0, table.__tablename__


# ---------- endpoints ----------

# report name in the URL -> a window around 10 March 2025 that holds exactly
# one period, and the first day of that period.
WINDOWS = {
    "weekly": ("2025-03-10", "2025-03-12", "2025-03-10"),
    "monthly": ("2025-03-01", "2025-03-31", "2025-03-01"),
    "quadrimesterly": ("2025-01-01", "2025-04-30", "2025-01-01"),
    "yearly": ("2025-01-01", "2025-12-31", "2025-01-01"),
}


def test_recalculate_endpoint_answers_with_every_count(client, db):
    athlete = make_athlete(db)
    add(db, athlete.id, "running", datetime(2025, 3, 10, 8), 1000)

    response = client.post(f"/athletes/{athlete.id}/reports/all/recalculate?mode=all")

    assert response.status_code == 200
    assert response.json() == {
        "mode": "all", "weeks_written": 1, "months_written": 1,
        "quadrimesters_written": 1, "years_written": 1, "since": None,
    }


def test_recalculate_endpoint_defaults_to_new_and_checks_the_mode(client, db):
    athlete = make_athlete(db)
    url = f"/athletes/{athlete.id}/reports/all/recalculate"

    assert client.post(url).json()["mode"] == "new"
    assert client.post(url + "?mode=bogus").status_code == 422
    assert client.post("/athletes/999/reports/all/recalculate").status_code == 404


def test_the_four_report_endpoints(client, db):
    athlete = make_athlete(db)
    add(db, athlete.id, "running", datetime(2025, 3, 10, 8), 1000)
    client.post(f"/athletes/{athlete.id}/reports/all/recalculate?mode=all")

    for name, (start, end, period) in WINDOWS.items():
        response = client.get(
            f"/athletes/{athlete.id}/reports/{name}?start={start}&end={end}"
        )
        assert response.status_code == 200, name
        rows = response.json()
        assert [r["period"] for r in rows] == [period], name
        assert rows[0]["total_time"] == 1000, name
        assert rows[0]["total_time_running"] == 1000, name


def test_report_endpoints_use_a_default_window(client, db):
    athlete = make_athlete(db)
    for name in WINDOWS:
        response = client.get(f"/athletes/{athlete.id}/reports/{name}")
        assert response.status_code == 200, name
        assert len(response.json()) > 0, name  # empty periods are filled in


def test_report_endpoints_reject_a_reversed_window_and_unknown_athletes(client, db):
    athlete = make_athlete(db)
    for name in WINDOWS:
        url = f"/athletes/{athlete.id}/reports/{name}"
        assert client.get(url + "?start=2025-04-01&end=2025-03-01").status_code == 400, name
        assert client.get("/athletes/999/reports/" + name).status_code == 404, name
