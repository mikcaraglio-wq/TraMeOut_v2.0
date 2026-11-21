"""Weekly reports: one row per athlete per week in the `weeks` table
(models.WeeklySummary), computed from the athlete's activities.

Same rules as the other services: no HTTP code, plain data in and out.

Two operations:
  - recalculate_weekly(): (re)build rows from the activities
        mode "all": throw away every weekly row and rebuild from ALL activities
        mode "new": rebuild only from the latest stored week onwards
  - get_weekly_report(): read the rows of a time window, with the weeks
        that had no activity filled in with zeros (so a chart has no holes)

Weeks start on MONDAY; WeeklySummary.week holds that Monday.

Heart-rate zone times need the activity's recording (ActivityDetail) and
its zone thresholds. An activity without them still counts in time,
number and elevation, but adds nothing to the zone times.
"""
import calendar
from datetime import date, datetime, time, timedelta
from typing import Iterator

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from .. import models

# Our sport (app/sports.py) -> suffix used in the WeeklySummary column names.
SPORT_SUFFIX = {
    "running": "running",
    "cycling": "cycling",
    "strength": "strength",
    "flexibility": "flexibility",
    "climbing": "climbing",
    "backcountry_skiing": "bc",
    "cross_country_skiing": "Xski",
    "other": "other",
}

# Every numeric column of the weekly table (everything except the keys).
FIELD_NAMES = [
    column.name
    for column in models.WeeklySummary.__table__.columns
    if column.name not in ("id", "athlete_id", "week")
]

DEFAULT_WINDOW_MONTHS = 4
DEFAULT_WINDOW_MONTHS2 = 18
DEFAULT_WINDOW_MONTHS3 = 48


# ---------- column names (suffix None = the total over all sports) ----------

def time_field(suffix: str | None) -> str:
    return "total_time" if suffix is None else f"total_time_{suffix}"


def count_field(suffix: str | None) -> str:
    return "number_activities" if suffix is None else f"number_activities_{suffix}"

def distance_field(suffix: str | None) -> str:
    return "total_distance" if suffix is None else f"total_distance_{suffix}"    

def elevation_field(suffix: str | None) -> str:
    return "total_elevationGain" if suffix is None else f"total_elevationGain_{suffix}"

def zone_field(zone: int, suffix: str | None) -> str:
    return f"z{zone}_time" if suffix is None else f"z{zone}_time_{suffix}"


# ---------- dates ----------

def monday_of(day: date) -> date:
    """The Monday of the week containing `day`."""
    return day - timedelta(days=day.weekday())

def first_day_of_month(day:date) -> date:
    """ The first day of the month containing the `day`. """
    return day.replace(day=1)

def first_day_of_quadrimester(day:date) -> date:
    """ The first day of the quadrimester containing the `day`. """
    quad_start_month = ((day.month - 1) // 4) * 4 + 1
    return day.replace(month=quad_start_month, day=1)

def first_day_of_year(day:date) -> date:
    """ The first day of the month containing the `day`. """
    return day.replace(month=1, day=1)

def months_before(day: date, months: int) -> date:
    """`day` minus a number of calendar months (31 March - 1 month = 28/29 Feb)."""
    index = day.year * 12 + (day.month - 1) - months
    year, month = divmod(index, 12)
    month += 1
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def _mondays(first: date, last: date) -> Iterator[date]:
    current = first
    while current <= last:
        yield current
        current += timedelta(days=7)

def _months(first: date, last: date) -> Iterator[date]:
    current = first
    while current <= last:
        yield current
        if current.month == 12:
            current = current.replace(year=current.year + 1, month=1)
        else:
            current = current.replace(month=current.month + 1)

def _quadrimesters(first: date, last: date) -> Iterator[date]:
    current = first
    while current <= last:
        yield current
        if current.month == 9:
            current = current.replace(year=current.year + 1, month=1)
        else:
            current = current.replace(month=current.month + 4)

def _years(first: date, last: date) -> Iterator[date]:
    current = first
    while current <= last:
        yield current
        current = current.replace(year=current.year + 1)


# ---------- heart-rate zones ----------

def zone_of_hr(hr: int | None, limits: list[int]) -> int | None:
    """Zone 0-5 of a heart rate (same rule as the frontend, utils/zones.js):
    the lower limit of a zone belongs to that zone, above max HR is zone 5."""
    if hr is None:
        return None
    for zone in range(5):
        if hr < limits[zone]:
            return zone
    return 5


def time_in_zones(
    time_s: list[int], heart_rate: list[int | None], limits: list[int] | None
) -> list[int] | None:
    """Seconds spent in each zone [z0..z5], or None if there is nothing to
    count. Same algorithm as timeInZones() in the frontend: every sample owns
    the time until the NEXT one, and an interval much longer than usual
    (a paused watch) is not counted."""
    if not limits or len(time_s) < 2:
        return None

    intervals = [time_s[i] - time_s[i - 1] for i in range(1, len(time_s))]
    median = sorted(intervals)[len(intervals) // 2]
    max_interval = max(10, 5 * median)

    seconds = [0] * 6
    for i, interval in enumerate(intervals):
        zone = zone_of_hr(heart_rate[i], limits)
        if zone is None or interval < 0 or interval > max_interval:
            continue
        seconds[zone] += interval

    return seconds if sum(seconds) > 0 else None


# ---------- computing ----------

def _empty_week() -> dict:
    return {name: 0 for name in FIELD_NAMES}

def _empty_month() -> dict:
    return {name: 0 for name in FIELD_NAMES}

def _empty_quadrimester() -> dict:
    return {name: 0 for name in FIELD_NAMES}

def _empty_year() -> dict:
    return {name: 0 for name in FIELD_NAMES}



def add_activity_to_week(
    week: dict,
    sport_category: str,
    duration_s: int,
    distance_m: float | None,
    elevation_gain_m: float | None,
    zone_seconds: list[int] | None,
) -> None:
    """Add one activity to a week's totals (a dict keyed by column name),
    both to the overall total and to its own sport."""
    sport_suffix = SPORT_SUFFIX.get(sport_category, "other")

    for suffix in (None, sport_suffix):
        week[time_field(suffix)] += duration_s
        week[count_field(suffix)] += 1

        # Not every sport has every column (no elevation for strength...).
        distance = distance_field(suffix)
        if distance in week:
            week[distance] += distance_m or 0

        elevation = elevation_field(suffix)
        if elevation in week:
            week[elevation] += elevation_gain_m or 0

        if zone_seconds is not None:
            for zone, seconds in enumerate(zone_seconds):
                name = zone_field(zone, suffix)
                if name in week:
                    week[name] += seconds

def add_activity_to_month(
    month: dict,
    sport_category: str,
    duration_s: int,
    distance_m: float | None,
    elevation_gain_m: float | None,
    zone_seconds: list[int] | None,
) -> None:
    """Add one activity to a month's totals (a dict keyed by column name),
    both to the overall total and to its own sport."""
    sport_suffix = SPORT_SUFFIX.get(sport_category, "other")

    for suffix in (None, sport_suffix):
        month[time_field(suffix)] += duration_s
        month[count_field(suffix)] += 1

        # Not every sport has every column (no elevation for strength...).
        distance = distance_field(suffix)
        if distance in month:
            month[distance] += distance_m or 0

        elevation = elevation_field(suffix)
        if elevation in month:
            month[elevation] += elevation_gain_m or 0

        if zone_seconds is not None:
            for zone, seconds in enumerate(zone_seconds):
                name = zone_field(zone, suffix)
                if name in month:
                    month[name] += seconds

def add_activity_to_quadrimester(
    quadrimester: dict,
    sport_category: str,
    duration_s: int,
    distance_m: float | None,
    elevation_gain_m: float | None,
    zone_seconds: list[int] | None,
) -> None:
    """Add one activity to a month's totals (a dict keyed by column name),
    both to the overall total and to its own sport."""
    sport_suffix = SPORT_SUFFIX.get(sport_category, "other")

    for suffix in (None, sport_suffix):
        quadrimester[time_field(suffix)] += duration_s
        quadrimester[count_field(suffix)] += 1

        # Not every sport has every column (no elevation for strength...).
        distance = distance_field(suffix)
        if distance in quadrimester:
            quadrimester[distance] += distance_m or 0

        elevation = elevation_field(suffix)
        if elevation in quadrimester:
            quadrimester[elevation] += elevation_gain_m or 0

        if zone_seconds is not None:
            for zone, seconds in enumerate(zone_seconds):
                name = zone_field(zone, suffix)
                if name in quadrimester:
                    quadrimester[name] += seconds

def add_activity_to_year(
    year: dict,
    sport_category: str,
    duration_s: int,
    distance_m: float | None,
    elevation_gain_m: float | None,
    zone_seconds: list[int] | None,
) -> None:
    """Add one activity to a month's totals (a dict keyed by column name),
    both to the overall total and to its own sport."""
    sport_suffix = SPORT_SUFFIX.get(sport_category, "other")

    for suffix in (None, sport_suffix):
        year[time_field(suffix)] += duration_s
        year[count_field(suffix)] += 1

        # Not every sport has every column (no elevation for strength...).
        distance = distance_field(suffix)
        if distance in year:
            year[distance] += distance_m or 0

        elevation = elevation_field(suffix)
        if elevation in year:
            year[elevation] += elevation_gain_m or 0

        if zone_seconds is not None:
            for zone, seconds in enumerate(zone_seconds):
                name = zone_field(zone, suffix)
                if name in year:
                    year[name] += seconds




def _activity_rows(db: Session, athlete_id: int, since: datetime | None):
    """One row per activity with only what we need, streamed in small
    batches. Selecting columns (not Activity objects) keeps memory flat even
    with thousands of activities and their recordings."""
    A, D = models.Activity, models.ActivityDetail
    query = (
        select(
            A.start_time,
            A.sport_category,
            A.duration_s,
            A.distance_m,
            A.elevationGain_m,
            A.z0_threshold_hr,
            A.z1_threshold_hr,
            A.z2_threshold_hr,
            A.z3_threshold_hr,
            A.z4_threshold_hr,
            A.z5_threshold_hr,
            D.samples,
        )
        .outerjoin(D, D.activity_id == A.id)
        .where(A.athlete_id == athlete_id)
    )
    if since is not None:
        query = query.where(A.start_time >= since)
    return db.execute(query.execution_options(yield_per=100))


def compute_weeks(db: Session, athlete_id: int, since: date | None) -> dict[date, dict]:
    """{monday: {column: value}} for every week with at least one activity,
    from `since` (a Monday) onwards; everything if `since` is None."""
    since_dt = datetime.combine(since, time.min) if since else None
    weeks: dict[date, dict] = {}

    for row in _activity_rows(db, athlete_id, since_dt):
        limits = [
            row.z0_threshold_hr, row.z1_threshold_hr, row.z2_threshold_hr,
            row.z3_threshold_hr, row.z4_threshold_hr, row.z5_threshold_hr,
        ]
        if any(limit is None for limit in limits):
            limits = None

        zone_seconds = None
        if limits is not None and row.samples:
            zone_seconds = time_in_zones(
                row.samples.get("time_s", []), row.samples.get("heart_rate", []), limits
            )

        monday = monday_of(row.start_time.date())
        week = weeks.setdefault(monday, _empty_week())
        add_activity_to_week(
            week, row.sport_category, row.duration_s, row.distance_m, row.elevationGain_m, zone_seconds
        )
    return weeks

def compute_months(db: Session, athlete_id: int, since: date | None) -> dict[date, dict]:
    """{first_month_day: {column: value}} for every month with at least one activity,
    from `since` (first month day) onwards; everything if `since` is None."""
    since_dt = datetime.combine(since, time.min) if since else None
    months: dict[date, dict] = {}

    for row in _activity_rows(db, athlete_id, since_dt):
        limits = [
            row.z0_threshold_hr, row.z1_threshold_hr, row.z2_threshold_hr,
            row.z3_threshold_hr, row.z4_threshold_hr, row.z5_threshold_hr,
        ]
        if any(limit is None for limit in limits):
            limits = None

        zone_seconds = None
        if limits is not None and row.samples:
            zone_seconds = time_in_zones(
                row.samples.get("time_s", []), row.samples.get("heart_rate", []), limits
            )

        first_month_day = first_day_of_month(row.start_time.date())
        month = months.setdefault(first_month_day , _empty_month())
        add_activity_to_month(
            month, row.sport_category, row.duration_s, row.distance_m, row.elevationGain_m, zone_seconds
        )
    return months

def compute_quadrimesters(db: Session, athlete_id: int, since: date | None) -> dict[date, dict]:
    """{first_quadrimester_day: {column: value}} for every quadrimester with at least one activity,
    from `since` (first quadrimester day) onwards; everything if `since` is None."""
    since_dt = datetime.combine(since, time.min) if since else None
    quadrimesters: dict[date, dict] = {}

    for row in _activity_rows(db, athlete_id, since_dt):
        limits = [
            row.z0_threshold_hr, row.z1_threshold_hr, row.z2_threshold_hr,
            row.z3_threshold_hr, row.z4_threshold_hr, row.z5_threshold_hr,
        ]
        if any(limit is None for limit in limits):
            limits = None

        zone_seconds = None
        if limits is not None and row.samples:
            zone_seconds = time_in_zones(
                row.samples.get("time_s", []), row.samples.get("heart_rate", []), limits
            )

        first_quadrimester_day = first_day_of_quadrimester(row.start_time.date())
        quadrimester = quadrimesters.setdefault(first_quadrimester_day , _empty_quadrimester())
        add_activity_to_quadrimester(
            quadrimester, row.sport_category, row.duration_s, row.distance_m, row.elevationGain_m, zone_seconds
        )
    return quadrimesters

def compute_years(db: Session, athlete_id: int, since: date | None) -> dict[date, dict]:
    """{first_year_day: {column: value}} for every year with at least one activity,
    from `since` (first year day) onwards; everything if `since` is None."""
    since_dt = datetime.combine(since, time.min) if since else None
    years: dict[date, dict] = {}

    for row in _activity_rows(db, athlete_id, since_dt):
        limits = [
            row.z0_threshold_hr, row.z1_threshold_hr, row.z2_threshold_hr,
            row.z3_threshold_hr, row.z4_threshold_hr, row.z5_threshold_hr,
        ]
        if any(limit is None for limit in limits):
            limits = None

        zone_seconds = None
        if limits is not None and row.samples:
            zone_seconds = time_in_zones(
                row.samples.get("time_s", []), row.samples.get("heart_rate", []), limits
            )

        first_year_day = first_day_of_year(row.start_time.date())
        year = years.setdefault(first_year_day , _empty_year())
        add_activity_to_year(
            year, row.sport_category, row.duration_s, row.distance_m, row.elevationGain_m, zone_seconds
        )
    return years




def recalculate_weekly(db: Session, athlete_id: int, mode: str) -> dict:
    """Rebuild the athlete's weekly rows. Returns what was done.

    mode "all": delete every row and recompute from all activities.
    mode "new": keep the weeks before the latest stored one; delete the
                latest stored week and everything after it, and recompute
                from there. The latest week is recomputed because it was
                probably still incomplete last time. With no stored weeks
                this is the same as "all".

    Delete and insert happen in ONE transaction: a failure leaves the old
    rows untouched.
    """
    W = models.WeeklySummary
    since: date | None = None
    if mode == "new":
        since = db.scalar(select(func.max(W.week)).where(W.athlete_id == athlete_id))

    weeks = compute_weeks(db, athlete_id, since)

    stale = delete(W).where(W.athlete_id == athlete_id)
    if since is not None:
        stale = stale.where(W.week >= since)
    db.execute(stale)

    db.add_all(
        W(athlete_id=athlete_id, week=monday, **values)
        for monday, values in sorted(weeks.items())
    )
    db.commit()
    return {"mode": mode, "weeks_written": len(weeks), "since": since}

def recalculate_monthly(db: Session, athlete_id: int, mode: str) -> dict:
    """Rebuild the athlete's monthly rows. Returns what was done.

    mode "all": delete every row and recompute from all activities.
    mode "new": keep the months before the latest stored one; delete the
                latest stored month and everything after it, and recompute
                from there. The latest month is recomputed because it was
                probably still incomplete last time. With no stored months
                this is the same as "all".

    Delete and insert happen in ONE transaction: a failure leaves the old
    rows untouched.
    """
    M = models.MonthlySummary
    since: date | None = None
    if mode == "new":
        since = db.scalar(select(func.max(M.month)).where(M.athlete_id == athlete_id))

    months = compute_months(db, athlete_id, since)

    stale = delete(M).where(M.athlete_id == athlete_id)
    if since is not None:
        stale = stale.where(M.month >= since)
    db.execute(stale)

    db.add_all(
        M(athlete_id=athlete_id, month=first_month_day, **values)
        for first_month_day, values in sorted(months.items())
    )
    db.commit()
    return {"mode": mode, "months_written": len(months), "since": since}

def recalculate_quadrimesterly(db: Session, athlete_id: int, mode: str) -> dict:
    """Rebuild the athlete's quadrimesterly rows. Returns what was done.

    mode "all": delete every row and recompute from all activities.
    mode "new": keep the quadrimesters before the latest stored one; delete the
                latest stored quadrimester and everything after it, and recompute
                from there. The latest quadrimester is recomputed because it was
                probably still incomplete last time. With no stored quadrimesters
                this is the same as "all".

    Delete and insert happen in ONE transaction: a failure leaves the old
    rows untouched.
    """
    Q = models.QuadrimesterlySummary
    since: date | None = None
    if mode == "new":
        since = db.scalar(select(func.max(Q.quadrimester)).where(Q.athlete_id == athlete_id))

    quadrimesters = compute_quadrimesters(db, athlete_id, since)

    stale = delete(Q).where(Q.athlete_id == athlete_id)
    if since is not None:
        stale = stale.where(Q.quadrimester >= since)
    db.execute(stale)

    db.add_all(
        Q(athlete_id=athlete_id, quadrimester=first_quadrimester_day, **values)
        for first_quadrimester_day, values in sorted(quadrimesters.items())
    )
    db.commit()
    return {"mode": mode, "quadrimesters_written": len(quadrimesters), "since": since}

def recalculate_yearly(db: Session, athlete_id: int, mode: str) -> dict:
    """Rebuild the athlete's yearly rows. Returns what was done.

    mode "all": delete every row and recompute from all activities.
    mode "new": keep the years before the latest stored one; delete the
                latest stored year and everything after it, and recompute
                from there. The latest year is recomputed because it was
                probably still incomplete last time. With no stored years
                this is the same as "all".

    Delete and insert happen in ONE transaction: a failure leaves the old
    rows untouched.
    """
    Y = models.YearlySummary
    since: date | None = None
    if mode == "new":
        since = db.scalar(select(func.max(Y.year)).where(Y.athlete_id == athlete_id))

    years = compute_years(db, athlete_id, since)

    stale = delete(M).where(Y.athlete_id == athlete_id)
    if since is not None:
        stale = stale.where(Y.year >= since)
    db.execute(stale)

    db.add_all(
        Y(athlete_id=athlete_id, year=first_year_day, **values)
        for first_year_day, values in sorted(years.items())
    )
    db.commit()
    return {"mode": mode, "years_written": len(years), "since": since}

def recalculate_all (db: Session, athlete_id: int, mode: str) -> dict:
    dict1 = recalculate_weekly(db, athlete_id, mode)
    dict2 = recalculate_monthly(db, athlete_id, mode)
    dict3 = recalculate_quadrimesterly(db, athlete_id, mode)
    dict4 = recalculate_yearly(db, athlete_id, mode)
    return dict1 | dict2 | dict3 | dict4


# ---------- reading ----------

def get_weekly_report(
    db: Session, athlete_id: int, start: date | None = None, end: date | None = None
) -> list[dict]:
    """Rows of the weeks that overlap [start, end], oldest first, one per
    week: weeks without activities are included with every value 0.

    Default window: the past 4 months. Each row is
    {"week": "2025-03-10", "total_time": ..., ...}.
    """
    end = end or date.today()
    start = start or months_before(end, DEFAULT_WINDOW_MONTHS)
    first, last = monday_of(start), monday_of(end)

    W = models.WeeklySummary
    stored = {
        row.week: row
        for row in db.scalars(
            select(W).where(W.athlete_id == athlete_id, W.week >= first, W.week <= last)
        )
    }

    report = []
    for monday in _mondays(first, last):
        row = stored.get(monday)
        values = {
            name: (getattr(row, name) or 0) if row is not None else 0
            for name in FIELD_NAMES
        }
        report.append({"week": monday.isoformat(), **values})
    return report

def get_monthly_report(
    db: Session, athlete_id: int, start: date | None = None, end: date | None = None
) -> list[dict]:
    """Rows of the months that overlap [start, end], oldest first, one per
    month: months without activities are included with every value 0.

    Default window: the past 18 months. Each row is
    {"month": "2025-03-01", "total_time": ..., ...}.
    """
    end = end or date.today()
    start = start or months_before(end, DEFAULT_WINDOW_MONTHS2)
    first, last = first_day_of_month(start), first_day_of_month(end)

    M = models.MonthlySummary
    stored = {
        row.month: row
        for row in db.scalars(
            select(M).where(M.athlete_id == athlete_id, M.month >= first, M.month <= last)
        )
    }

    report = []
    for first_month_day in _months(first, last):
        row = stored.get(first_month_day)
        values = {
            name: (getattr(row, name) or 0) if row is not None else 0
            for name in FIELD_NAMES
        }
        report.append({"month": first_month_day.isoformat(), **values})
    return report

def get_quadrimesterly_report(
    db: Session, athlete_id: int, start: date | None = None, end: date | None = None
) -> list[dict]:
    """Rows of the quadrimesters that overlap [start, end], oldest first, one per
    quadrimester: quadrimesters without activities are included with every value 0.

    Default window: the past 12 quadrimesters. Each row is
    {"quadrimester": "2025-04-01", "total_time": ..., ...}.
    """
    end = end or date.today()
    start = start or months_before(end, DEFAULT_WINDOW_MONTHS3)
    first, last = first_day_of_quadrimester(start), first_day_of_quadrimester(end)

    Q = models.QuadrimesterlySummary
    stored = {
        row.quadrimester: row
        for row in db.scalars(
            select(Q).where(Q.athlete_id == athlete_id, Q.quadrimester >= first, Q.quadrimester <= last)
        )
    }

    report = []
    for first_quadrimester_day in _quadrimesters(first, last):
        row = stored.get(first_quadrimester_day)
        values = {
            name: (getattr(row, name) or 0) if row is not None else 0
            for name in FIELD_NAMES
        }
        report.append({"quadrimester": first_quadrimester_day.isoformat(), **values})
    return report

def get_yearly_report(
    db: Session, athlete_id: int, start: date | None = None, end: date | None = None
) -> list[dict]:
    """Rows of the years that overlap [start, end], oldest first, one per
    year: years without activities are included with every value 0.

    Default window: the past 4 years. Each row is
    {"year": "2025-01-01", "total_time": ..., ...}.
    """
    end = end or date.today()
    start = start or months_before(end, DEFAULT_WINDOW_MONTHS3)
    first, last = first_day_of_year(start), first_day_of_year(end)

    Y = models.YearlySummary
    stored = {
        row.year: row
        for row in db.scalars(
            select(Y).where(Y.athlete_id == athlete_id, Y.year >= first, Y.year <= last)
        )
    }

    report = []
    for first_year_day in _years(first, last):
        row = stored.get(first_year_day)
        values = {
            name: (getattr(row, name) or 0) if row is not None else 0
            for name in FIELD_NAMES
        }
        report.append({"year": first_year_day.isoformat(), **values})
    return report