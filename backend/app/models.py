"""Database tables. One class = one table, one attribute = one column."""
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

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

    # NEW: a "relationship" is NOT a column. It is a Python-side shortcut:
    # `athlete.activities` gives the list of this athlete's Activity objects.
    #
    # cascade="all, delete-orphan" means: when an athlete is deleted,
    # all their activities are deleted too (otherwise we'd be left with
    # activities belonging to nobody).
    #
    # The quotes around "Activity" are needed because that class is
    # defined further down in this file.
    activities: Mapped[list["Activity"]] = relationship(
        back_populates="athlete", cascade="all, delete-orphan"
    )


class Activity(Base):
    __tablename__ = "activities"

    # A table-level rule: the same (athlete, source, external_id) cannot
    # appear twice. This protects us from importing the same Garmin
    # activity two times. For manual/test activities external_id is NULL,
    # and SQL allows many NULLs in a unique constraint, so they don't clash.
    __table_args__ = (
        UniqueConstraint("athlete_id", "source", "external_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    # Foreign key: this column holds the id of a row in the athletes table.
    # index=True makes lookups "all activities of athlete X" fast.
    athlete_id: Mapped[int] = mapped_column(ForeignKey("athletes.id"), index=True)

    # Where the activity comes from: "garmin", "suunto", "seed"...
    source: Mapped[str] = mapped_column(String(20))
    # The activity's id in the original system (stored as text because
    # different providers use different formats). NULL for manual data.
    external_id: Mapped[str | None] = mapped_column(String(50), default=None)

    name: Mapped[str] = mapped_column(String(200))
    sport: Mapped[str] = mapped_column(String(30))  # "running", "cycling"...

    # Index on start_time because we always sort and filter by it.
    # Stored without timezone, as the local time of the activity.
    start_time: Mapped[datetime] = mapped_column(DateTime, index=True)

    duration_s: Mapped[int] = mapped_column()           # seconds
    distance_m: Mapped[float | None] = mapped_column(default=None)  # meters
    avg_hr: Mapped[int | None] = mapped_column(default=None)        # bpm

    # The other side of the relationship: `activity.athlete`.
    athlete: Mapped["Athlete"] = relationship(back_populates="activities")
