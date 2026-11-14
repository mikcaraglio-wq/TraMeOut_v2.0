"""Schemas define what data enters and leaves the API.

Why separate from models.py? Models = how data is STORED.
Schemas = how data is EXCHANGED with the outside world.
They are often similar, but not always (e.g. you never send a password back).
"""
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AthleteBase(BaseModel):
    """Fields shared by creation and reading."""
    name: str = Field(min_length=1, max_length=100)
    sex: Literal["M", "F"]
    birth_date: date
    max_hr: int | None = Field(default=None, gt=0, lt=260)
    anaerobic_threshold_hr: int | None = Field(default=None, gt=0, lt=260)
    aerobic_threshold_hr: int | None = Field(default=None, gt=0, lt=260)


class AthleteCreate(AthleteBase):
    """Body of POST /athletes. Identical to the base for now."""
    pass


class AthleteRead(AthleteBase):
    """What the API returns: the base fields plus the database id."""
    id: int

    # Allows building this schema directly from a SQLAlchemy object.
    model_config = ConfigDict(from_attributes=True)


class ActivityRead(BaseModel):
    """What the API returns for an activity.

    There is no ActivityCreate: activities are not created by the user
    through a form, they are imported from providers (step 9).
    """
    id: int
    athlete_id: int
    source: str
    name: str
    sport: str
    start_time: datetime
    duration_s: int
    distance_m: float | None
    avg_hr: int | None

    model_config = ConfigDict(from_attributes=True)


class AthleteStats(BaseModel):
    """What GET /athletes/{id}/stats returns.

    No `from_attributes` here: the service returns a plain dictionary,
    and Pydantic can read dictionaries without any special setting.
    """
    total_time_s: int
    running_time_s: int
    activity_count: int

  
class YearlyRunning(BaseModel):
    """One bar of the chart: running time in one calendar year."""
    year: int
    running_time_s: int

  
class SyncResult(BaseModel):
    """What the sync endpoint returns, to tell the user what happened."""
    fetched: int   # activities the provider returned
    added: int     # of those, how many were new
    skipped: int   # of those, how many we already had
