"""HTTP endpoints for the periodic reports (for now: weekly).

Thin, like the other routers: check the athlete, call the service.
Monthly and yearly reports will get their own pair of endpoints here.
"""
from datetime import date
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import schemas
from ..database import get_db
from ..services import reports as reports_service
from .athletes import get_athlete_or_404

router = APIRouter(tags=["reports"])


@router.post(
    "/athletes/{athlete_id}/reports/weekly/recalculate",
    response_model=schemas.ReportRecalculation,
)
def recalculate_weekly(
    athlete_id: int,
    mode: Literal["all", "new"] = "new",
    db: Session = Depends(get_db),
):
    """mode=all: rebuild every week from all activities.
    mode=new: recompute from the latest stored week onwards."""
    get_athlete_or_404(athlete_id, db)
    return reports_service.recalculate_all(db, athlete_id, mode)


# One dictionary per week (about 70 numeric fields, named like the columns
# of the weeks table), so we don't repeat them all in a schema.
@router.get(
    "/athletes/{athlete_id}/reports/weekly",
    response_model=list[dict[str, Any]],
)
def weekly_report(
    athlete_id: int,
    start: date | None = None,
    end: date | None = None,
    db: Session = Depends(get_db),
):
    """The weekly rows of a time window (default: the past 4 months)."""
    get_athlete_or_404(athlete_id, db)
    if start is not None and end is not None and start > end:
        raise HTTPException(status_code=400, detail="'start' must not be after 'end'.")
    return reports_service.get_weekly_report(db, athlete_id, start, end)


# One dictionary per month (about 70 numeric fields, named like the columns
# of the months table), so we don't repeat them all in a schema.
@router.get(
    "/athletes/{athlete_id}/reports/monthly",
    response_model=list[dict[str, Any]],
)
def monthly_report(
    athlete_id: int,
    start: date | None = None,
    end: date | None = None,
    db: Session = Depends(get_db),
):
    """The monthly rows of a time window (default: the past 18 months)."""
    get_athlete_or_404(athlete_id, db)
    if start is not None and end is not None and start > end:
        raise HTTPException(status_code=400, detail="'start' must not be after 'end'.")
    return reports_service.get_monthly_report(db, athlete_id, start, end)

# One dictionary per quadrimester (about 70 numeric fields, named like the columns
# of the quadrimesters table), so we don't repeat them all in a schema.
@router.get(
    "/athletes/{athlete_id}/reports/quadrimesterly",
    response_model=list[dict[str, Any]],
)
def quadrimesterly_report(
    athlete_id: int,
    start: date | None = None,
    end: date | None = None,
    db: Session = Depends(get_db),
):
    """The quadrimesterly rows of a time window (default: the past 12 quadrimesters)."""
    get_athlete_or_404(athlete_id, db)
    if start is not None and end is not None and start > end:
        raise HTTPException(status_code=400, detail="'start' must not be after 'end'.")
    return reports_service.get_quadrimesterly_report(db, athlete_id, start, end)

# One dictionary per year (about 70 numeric fields, named like the columns
# of the years table), so we don't repeat them all in a schema.
@router.get(
    "/athletes/{athlete_id}/reports/yearly",
    response_model=list[dict[str, Any]],
)
def yearly_report(
    athlete_id: int,
    start: date | None = None,
    end: date | None = None,
    db: Session = Depends(get_db),
):
    """The yearly rows of a time window (default: the past 4 years)."""
    get_athlete_or_404(athlete_id, db)
    if start is not None and end is not None and start > end:
        raise HTTPException(status_code=400, detail="'start' must not be after 'end'.")
    return reports_service.get_yearly_report(db, athlete_id, start, end)