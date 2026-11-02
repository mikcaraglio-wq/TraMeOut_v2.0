"""HTTP endpoints related to activities."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db

# Reusing the helper from the athletes router.
from .athletes import get_athlete_or_404

# No prefix here: this router serves two different URL families
#   /athletes/{athlete_id}/activities   (the list, nested under an athlete)
#   /activities/{activity_id}           (one activity, addressed directly)
# so each route below writes its full path.
router = APIRouter(tags=["activities"])


@router.get(
    "/athletes/{athlete_id}/activities",
    response_model=list[schemas.ActivityRead],
)
def list_activities(athlete_id: int, db: Session = Depends(get_db)):
    """All activities of one athlete, most recent first."""
    # Answers 404 if the athlete doesn't exist. Without this check, an
    # unknown athlete would silently return an empty list, which hides bugs.
    get_athlete_or_404(athlete_id, db)

    query = (
        select(models.Activity)
        .where(models.Activity.athlete_id == athlete_id)
        .order_by(models.Activity.start_time.desc())  # newest first
    )
    return db.scalars(query).all()


# NEW in step 6
@router.get("/activities/{activity_id}", response_model=schemas.ActivityRead)
def get_activity(activity_id: int, db: Session = Depends(get_db)):
    """One activity, used by the detail page."""
    # db.get() looks a row up by primary key and returns None if not found.
    activity = db.get(models.Activity, activity_id)
    if activity is None:
        raise HTTPException(status_code=404, detail="Activity not found")
    return activity
