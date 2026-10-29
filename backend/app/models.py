"""Database tables. One class = one table, one attribute = one column."""
from datetime import date

from sqlalchemy import Date, String
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class Athlete(Base):
    __tablename__ = "athletes"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    sex: Mapped[str] = mapped_column(String(1))  # "M" or "F"
    birth_date: Mapped[date] = mapped_column(Date)

    # Heart-rate values in bpm. Optional (nullable) because you may not
    # know them yet when you create the athlete.
    max_hr: Mapped[int | None] = mapped_column(default=None)
    anaerobic_threshold_hr: Mapped[int | None] = mapped_column(default=None)
    aerobic_threshold_hr: Mapped[int | None] = mapped_column(default=None)
