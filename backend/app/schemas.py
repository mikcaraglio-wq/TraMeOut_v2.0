"""Schemas define what data enters and leaves the API.

Why separate from models.py? Models = how data is STORED.
Schemas = how data is EXCHANGED with the outside world.
They are often similar, but not always (e.g. you never send a password back).
"""
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AthleteBase(BaseModel):
    """Fields shared by creation and reading."""
    name: str = Field(min_length=1, max_length=100)
    sex: Literal["M", "F"]
    birth_date: date
    max_hr: int | None = Field(default=None, gt=60, lt=230)
    anaerobic_threshold_hr: int | None = Field(default=None, gt=50, lt=200)
    aerobic_threshold_hr: int | None = Field(default=None, gt=40, lt=190)


class AthleteCreate(AthleteBase):
    """Body of POST /athletes. Identical to the base for now."""
    pass


class AthleteRead(AthleteBase):
    """What the API returns: the base fields plus the database id."""
    id: int

    # Allows building this schema directly from a SQLAlchemy object.
    model_config = ConfigDict(from_attributes=True)
