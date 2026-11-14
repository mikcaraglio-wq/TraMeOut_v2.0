"""Statistics computed from an athlete's activities.

This is the "business logic" layer. Rules for this folder:
  - no HTTP code here (no HTTPException, no routers)
  - functions receive what they need (a database session, an id)
    and return plain data

Because of that, the same functions can later be called from a router,
a script, or a test, without changes.
"""
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from .. import models

# The sport name that counts as "running". It is a constant so that the
# string appears in ONE place: if we ever rename it, we change it here.
# This is our own vocabulary: each provider translates its sport names
# into ours (step 9), so the rest of the app can rely on it.
RUNNING = "running"


def get_athlete_stats(db: Session, athlete_id: int) -> dict:
    """Total time (all sports) and running time of one athlete, in seconds."""

    # SQL equivalent of: SUM(CASE WHEN sport = 'running' THEN duration_s ELSE 0 END)
    # For every row, `case` gives the duration if the sport is running and
    # 0 otherwise. Summing those values gives the total running time.
    running_time = func.sum(
        case((models.Activity.sport == RUNNING, models.Activity.duration_s), else_=0)
    )

    # One single query returns three numbers.
    # func.coalesce(x, 0) means "x, or 0 if x is NULL". It is needed because
    # SUM over zero rows returns NULL in SQL, and an athlete without
    # activities must show 0, not "nothing".
    query = select(
        func.coalesce(func.sum(models.Activity.duration_s), 0),
        func.coalesce(running_time, 0),
        func.count(models.Activity.id),
    ).where(models.Activity.athlete_id == athlete_id)

    # .one() = "I expect exactly one row". An aggregate query without
    # GROUP BY always returns exactly one row, so this is safe.
    total_s, running_s, activity_count = db.execute(query).one()

    return {
        "total_time_s": total_s,
        "running_time_s": running_s,
        "activity_count": activity_count,
    }
    
def get_running_time_per_year(db: Session, athlete_id: int) -> list[dict]:
    """Running time per calendar year, in seconds.

    Returns a list sorted by year, WITHOUT holes: a year with no running
    between two years with running appears with 0 seconds.
        [{"year": 2023, "running_time_s": 50000},
         {"year": 2024, "running_time_s": 0},
         {"year": 2025, "running_time_s": 72000}]
    """
    # SQLite has no YEAR() function. strftime("%Y", date) extracts the year
    # as TEXT, e.g. "2025". (On PostgreSQL we would use extract(year ...);
    # this is one of the details that change when you change database.)
    year = func.strftime("%Y", models.Activity.start_time)

    query = (
        select(year, func.sum(models.Activity.duration_s))
        .where(models.Activity.athlete_id == athlete_id)
        .where(models.Activity.sport == RUNNING)
        .group_by(year)  # one output row per distinct year
    )

    # Build a dictionary {year: seconds}. The year arrives as text, so
    # we convert it to int: numbers sort and compare correctly,
    # while the text "999" would sort after "2025".
    seconds_by_year = {int(y): total for y, total in db.execute(query).all()}

    # No running at all: nothing to fill in.
    if not seconds_by_year:
        return []

    # Walk through EVERY year between the first and the last one.
    # range() excludes its end, hence the + 1.
    # dict.get(key, 0) returns 0 when the year is not in the dictionary:
    # that is how the holes get filled.
    first, last = min(seconds_by_year), max(seconds_by_year)
    return [
        {"year": y, "running_time_s": seconds_by_year.get(y, 0)}
        for y in range(first, last + 1)
    ]
