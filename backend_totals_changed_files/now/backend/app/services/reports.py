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


# ---------- column names (suffix None = the total over all sports) ----------

def time_field(suffix: str | None) -> str:
    return "total_time" if suffix is None else f"total_time_{suffix}"


def count_field(suffix: str | None) -> str:
    return "number_activities" if suffix is None else f"number_activities_{suffix}"


def elevation_field(suffix: str | None) -> str:
    # NOTE: the sport columns have a DOUBLE underscore in models.py
    # (total__elevationGain_running). It is kept as it is, here and in the
    # frontend (utils/report.js).
    return "total_elevationGain" if suffix is None else f"total__elevationGain_{suffix}"


def zone_field(zone: int, suffix: str | None) -> str:
    return f"z{zone}_time" if suffix is None else f"z{zone}_time_{suffix}"


# ---------- dates ----------

def monday_of(day: date) -> date:
    """The Monday of the week containing `day`."""
    return day - timedelta(days=day.weekday())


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


def add_activity_to_week(
    week: dict,
    sport_category: str,
    duration_s: int,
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
        elevation = elevation_field(suffix)
        if elevation in week:
            week[elevation] += elevation_gain_m or 0

        if zone_seconds is not None:
            for zone, seconds in enumerate(zone_seconds):
                name = zone_field(zone, suffix)
                if name in week:
                    week[name] += seconds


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
            week, row.sport_category, row.duration_s, row.elevationGain_m, zone_seconds
        )
    return weeks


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


def sum_weeks(report: list[dict]) -> dict:
    """Totals of a weekly report over its whole window: every numeric
    field summed over the weeks, e.g. {"total_time": ..., "z2_time": ...}.
    These are the numbers of the report table and of the class pie."""
    return {name: sum(week[name] for week in report) for name in FIELD_NAMES}
