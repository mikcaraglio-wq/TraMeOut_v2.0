"""HTTP endpoints for statistics.

The router is deliberately thin: it checks the athlete exists, calls the
service, and returns the result. The real work happens in services/stats.py.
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
