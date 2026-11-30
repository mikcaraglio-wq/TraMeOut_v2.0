"""Schemas define what data enters and leaves the API.

Why separate from models.py? Models = how data is STORED.
Schemas = how data is EXCHANGED with the outside world.
"""
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


# ---------- Athletes ----------

class AthleteBase(BaseModel):
    """Fields shared by creation and reading."""
    name: str = Field(min_length=1, max_length=100)
    sex: Literal["M", "F"]
    birth_date: date
    max_hr: int | None = Field(default=None, gt=0, lt=260)
    anaerobic_threshold_hr: int | None = Field(default=None, gt=0, lt=260)
    aerobic_threshold_hr: int | None = Field(default=None, gt=0, lt=260)


class AthleteCreate(AthleteBase):
    """Body of POST /athletes and PUT /athletes/{id}."""
    pass


class AthleteRead(AthleteBase):
    """What the API returns: the base fields plus the database id."""
    id: int

    # Allows building this schema directly from a SQLAlchemy object.
    model_config = ConfigDict(from_attributes=True)


# ---------- Activities ---------- 

class ActivityBase(BaseModel):
    """Fields shared by creation and reading."""
    athlete_id: int
    source: str = Field(min_length=1, max_length=20)
    name: str = Field(min_length=1, max_length=200)
    sport: str = Field(min_length=1, max_length=30)
    sport_category: str = Field(min_length=1, max_length=30)
    description: str = Field(min_length=0, max_length=400, default="")
    start_time: datetime
    duration_s: int
    distance_m: float | None = Field(default=None)
    elevationGain_m: float | None = Field(default=None)
    avg_hr: int | None = Field(default=None, gt=0, lt=260)
    z5_threshold_hr: int | None = Field(default=None, gt=0, lt=260)
    z4_threshold_hr: int | None = Field(default=None, gt=0, lt=260)
    z3_threshold_hr: int | None = Field(default=None, gt=0, lt=260)
    z2_threshold_hr: int | None = Field(default=None, gt=0, lt=260)
    z1_threshold_hr: int | None = Field(default=None, gt=0, lt=260)
    z0_threshold_hr: int | None = Field(default=None, gt=0, lt=260)

class ActivityCreate(ActivityBase):
    """Body of POST /activities and PUT /activities/{id}."""
    pass

class ActivityRead(ActivityBase):
    """What the API returns: the base fields plus the database id."""
    id: int

    # Allows building this schema directly from a SQLAlchemy object.
    model_config = ConfigDict(from_attributes=True)



class ActivityDetailRead(BaseModel):
    """Time series of one activity. All lists have the same length;
    None means "no reading" (or "this device has no such sensor")."""
    time_s: list[int]
    heart_rate: list[int | None]
    speed_ms: list[float | None]
    altitude_m: list[float | None]
    distance_m: list[float | None]
    latitude: list[float | None]
    longitude: list[float | None]
    cadence: list[int | None]
    power: list[int | None]
    respiration_rate: list[int | None]
    vertical_speed: list[float | None]


# ---------- Reports ----------

class ReportRecalculation(BaseModel):
    """What a report recalculation did."""
    mode: Literal["all", "new"]
    weeks_written: int
    months_written: int
    quadrimesters_written: int
    years_written: int
    since: date | None  # first Monday that was rebuilt (None = everything)


# ---------- Download progress ----------

class SyncStatus(BaseModel):
    """Progress of an athlete's download (see services/download.py)."""
    state: Literal["idle", "running", "done", "failed"]
    phase: str
    added: int
    total: int
    done: int
    failed: int
    message: str
