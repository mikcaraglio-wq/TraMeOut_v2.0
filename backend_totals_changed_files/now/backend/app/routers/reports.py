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
    return reports_service.recalculate_weekly(db, athlete_id, mode)


# The weeks and the totals are dictionaries (about 60 numeric fields, named
# like the columns of the weeks table), so we don't repeat them all in a schema.
@router.get(
    "/athletes/{athlete_id}/reports/weekly",
    response_model=dict[str, Any],
)
def weekly_report(
    athlete_id: int,
    start: date | None = None,
    end: date | None = None,
    db: Session = Depends(get_db),
):
    """The weekly report of a time window (default: the past 4 months):
    {"weeks": [one dictionary per week], "totals": {the sums over the weeks}}."""
    get_athlete_or_404(athlete_id, db)
    if start is not None and end is not None and start > end:
        raise HTTPException(status_code=400, detail="'start' must not be after 'end'.")
    weeks = reports_service.get_weekly_report(db, athlete_id, start, end)
    return {"weeks": weeks, "totals": reports_service.sum_weeks(weeks)}
