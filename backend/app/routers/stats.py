"""HTTP endpoints for statistics.

The routers are deliberately thin: they check the athlete exists, call
the service, and return the result. The real work happens in
services/stats.py.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import schemas
from ..database import get_db
from ..services import stats as stats_service
from .athletes import get_athlete_or_404

router = APIRouter(tags=["stats"])


@router.get("/athletes/{athlete_id}/stats", response_model=schemas.AthleteStats)
def athlete_stats(athlete_id: int, db: Session = Depends(get_db)):
    """Collected statistics of one athlete."""
    # 404 if the athlete doesn't exist (otherwise we'd return zeros,
    # which would hide a wrong id).
    get_athlete_or_404(athlete_id, db)
    return stats_service.get_athlete_stats(db, athlete_id)


# NEW in step 8.
# response_model=list[...] : the response is a list of YearlyRunning objects.
@router.get(
    "/athletes/{athlete_id}/stats/running-per-year",
    response_model=list[schemas.YearlyRunning],
)
def running_per_year(athlete_id: int, db: Session = Depends(get_db)):
    """Total running time for each year, for the yearly chart."""
    get_athlete_or_404(athlete_id, db)
    return stats_service.get_running_time_per_year(db, athlete_id)
