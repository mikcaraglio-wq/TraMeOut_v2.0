"""HTTP endpoints related to athletes."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db

# All routes in this file will start with /athletes
router = APIRouter(prefix="/athletes", tags=["athletes"])


def get_athlete_or_404(athlete_id: int, db: Session) -> models.Athlete:
    """Helper used by several endpoints: fetch an athlete or answer 404.

    HTTPException stops the function immediately and FastAPI sends the
    error to the client with the given status code.
    """
    athlete = db.get(models.Athlete, athlete_id)
    if athlete is None:
        raise HTTPException(status_code=404, detail="Athlete not found")
    return athlete


@router.get("", response_model=list[schemas.AthleteRead])
def list_athletes(db: Session = Depends(get_db)):
    """Return all athletes."""
    return db.scalars(select(models.Athlete)).all()


@router.post("", response_model=schemas.AthleteRead, status_code=201)
def create_athlete(data: schemas.AthleteCreate, db: Session = Depends(get_db)):
    """Create a new athlete from the JSON body."""
    athlete = models.Athlete(**data.model_dump())
    db.add(athlete)
    db.commit()
    db.refresh(athlete)  # reloads the object so it contains the new id
    return athlete


@router.get("/{athlete_id}", response_model=schemas.AthleteRead)
def get_athlete(athlete_id: int, db: Session = Depends(get_db)):
    """Return a single athlete (used by the edit page)."""
    return get_athlete_or_404(athlete_id, db)


@router.put("/{athlete_id}", response_model=schemas.AthleteRead)
def update_athlete(
    athlete_id: int, data: schemas.AthleteCreate, db: Session = Depends(get_db)
):
    """Replace all the editable fields of an athlete.

    PUT means "send the complete new version", so we reuse the same
    schema as creation.
    """
    athlete = get_athlete_or_404(athlete_id, db)
    for field, value in data.model_dump().items():
        setattr(athlete, field, value)  # athlete.name = "...", etc.
    db.commit()
    db.refresh(athlete)
    return athlete


@router.delete("/{athlete_id}", status_code=204)
def delete_athlete(athlete_id: int, db: Session = Depends(get_db)):
    """Delete an athlete. 204 = success, nothing to send back."""
    athlete = get_athlete_or_404(athlete_id, db)
    db.delete(athlete)
    db.commit()
