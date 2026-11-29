"""HTTP endpoints related to activities."""
from datetime import date, datetime, time, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session
from typing import Any

from .. import models, schemas
from ..database import get_db
from ..providers import ProviderError
from ..services import details as details_service
from .athletes import get_athlete_or_404


# No prefix: this router serves several URL families, so each route
# writes its full path.
router = APIRouter(tags=["activities"])


def get_activity_or_404(activity_id: int, db: Session) -> models.Activity:
    """Fetch an activity or answer 404 (same idea as get_athlete_or_404)."""
    activity = db.get(models.Activity, activity_id)
    if activity is None:
        raise HTTPException(status_code=404, detail="Activity not found")
    return activity


@router.get(
    "/athletes/{athlete_id}/activities",
    response_model=list[schemas.ActivityRead],
)
def list_activities(
    athlete_id: int,
    start: date | None = None,
    end: date | None = None,
    sport_category: str | None = None,
    limit: int | None = Query(default=None, ge=1),
    db: Session = Depends(get_db),
):
    """Activities of one athlete, most recent first.

    All filters are optional and can be combined (no filter = everything):
      start, end:     only activities on these days (both included)
      sport_category: only this activity class ("running", "cycling"...)
      limit:          only the N most recent of those that match
    """
    get_athlete_or_404(athlete_id, db)
    if start is not None and end is not None and start > end:
        raise HTTPException(status_code=400, detail="'start' must not be after 'end'.")

    query = select(models.Activity).where(models.Activity.athlete_id == athlete_id)
    if start is not None:
        query = query.where(models.Activity.start_time >= datetime.combine(start, time.min))
    if end is not None:
        # start_time has a time of day: "up to the end of that day" means
        # "before the beginning of the next one".
        query = query.where(
            models.Activity.start_time < datetime.combine(end + timedelta(days=1), time.min)
        )
    if sport_category is not None:
        query = query.where(models.Activity.sport_category == sport_category)

    query = query.order_by(models.Activity.start_time.desc())
    if limit is not None:
        query = query.limit(limit)
    return db.scalars(query).all()


@router.get("/activities/{activity_id}", response_model=schemas.ActivityRead)
def get_activity(activity_id: int, db: Session = Depends(get_db)):
    """One activity summary, used by the detail page."""
    return get_activity_or_404(activity_id, db)


@router.put("/activities/{activitye_id}", response_model=schemas.ActivityRead)
def update_activity(
    activity_id: int, data: schemas.ActivityCreate, db: Session = Depends(get_db)
):
    """Replace all the editable fields of an activity.

    PUT means "send the complete new version", so we reuse the same
    schema as creation.
    """
    activity = get_activity_or_404(activity_id, db)
    for field, value in data.model_dump().items():
        setattr(activity, field, value)  # activity.name = "...", etc.
    db.commit()
    db.refresh(activity)
    return activity


@router.get(
    "/activities/{activity_id}/details",
    response_model=schemas.ActivityDetailRead,
)
def get_activity_details(activity_id: int, db: Session = Depends(get_db)):
    """Time series (heart rate, speed, GPS, cadence...). If the recording
    was not downloaded yet, the first call downloads it; later calls read
    the stored copy. (A GET that fills a cache: the answer is the same
    every time, so this is acceptable.)"""
    activity = get_activity_or_404(activity_id, db)
    try:
        return details_service.get_activity_details(db, activity)
    except details_service.DetailsNotAvailable as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ProviderError as e:
        # 502: our server is fine, the server behind it failed.
        raise HTTPException(status_code=502, detail=str(e))


@router.get("/activities/{activity_id}/summary", response_model=dict[str, Any])
def get_activity_summary(activity_id: int, db: Session = Depends(get_db)):
    """The complete summary record the source gave for this activity
    (a dictionary whose keys depend on the source). No extra request to
    the source: it was stored during the download."""
    activity = get_activity_or_404(activity_id, db)
    if activity.summary is None:
        raise HTTPException(
            status_code=404,
            detail="No complete summary stored for this activity. "
            "Click 'Download all' for the athlete to fetch it.",
        )
    return activity.summary.data
