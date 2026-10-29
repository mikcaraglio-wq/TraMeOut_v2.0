"""HTTP endpoints related to athletes."""
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db

# All routes in this file will start with /athletes
router = APIRouter(prefix="/athletes", tags=["athletes"])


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
