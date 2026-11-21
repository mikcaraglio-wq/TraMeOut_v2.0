"""Database tables. One class = one table, one attribute = one column."""
from datetime import date, datetime

from sqlalchemy import (
    JSON,
    Date,
    DateTime,
    ForeignKey,
    LargeBinary,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class Athlete(Base):
    __tablename__ = "athletes"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    sex: Mapped[str] = mapped_column(String(1))  # "M" or "F"
    birth_date: Mapped[date] = mapped_column(Date)

    # Heart-rate values in bpm. Optional (nullable).
    max_hr: Mapped[int | None] = mapped_column(default=None)
    anaerobic_threshold_hr: Mapped[int | None] = mapped_column(default=None)
    aerobic_threshold_hr: Mapped[int | None] = mapped_column(default=None)

    # `athlete.activities`: this athlete's Activity objects. Deleting an
    # athlete deletes their activities too (cascade).
    activities: Mapped[list["Activity"]] = relationship(
        back_populates="athlete", cascade="all, delete-orphan"
    )

    weeks: Mapped[list["WeeklySummary"]] = relationship(
        back_populates="athlete", cascade="all, delete-orphan"
    )

    months: Mapped[list["MonthlySummary"]] = relationship(
        back_populates="athlete", cascade="all, delete-orphan"
    )

    quadrimesters: Mapped[list["QuadrimesterlySummary"]] = relationship(
        back_populates="athlete", cascade="all, delete-orphan"
    )

    years: Mapped[list["YearlySummary"]] = relationship(
        back_populates="athlete", cascade="all, delete-orphan"
    )

class Activity(Base):
    __tablename__ = "activities"

    # The same (athlete, source, external_id) cannot appear twice. This
    # protects us from importing the same activity two times. NULL external
    # ids (manual/test activities) never clash.
    __table_args__ = (
        UniqueConstraint("athlete_id", "source", "external_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    # Foreign key to athletes.id. index=True makes "all activities of
    # athlete X" fast.
    athlete_id: Mapped[int] = mapped_column(ForeignKey("athletes.id"), index=True)

    # Where the activity comes from: "garmin", "suunto", "fake"...
    source: Mapped[str] = mapped_column(String(20))
    # The id in the original system (text, because providers differ).
    external_id: Mapped[str | None] = mapped_column(String(50), default=None)

    name: Mapped[str] = mapped_column(String(200))
    sport: Mapped[str] = mapped_column(String(30))  # "trail running", "indoor cycling"...
    sport_category: Mapped[str] = mapped_column(String(30))  # "running", "cycling"...
    description: Mapped[str] = mapped_column(String(400), nullable=False, default="", server_default="")

    # Local time of the activity, without timezone. Indexed: we always
    # sort and filter by it.
    start_time: Mapped[datetime] = mapped_column(DateTime, index=True)

    duration_s: Mapped[int] = mapped_column()                       # seconds
    distance_m: Mapped[float | None] = mapped_column(default=None)  # meters
    elevationGain_m: Mapped[float | None] = mapped_column(default=None)  # meters
    avg_hr: Mapped[int | None] = mapped_column(default=None)        # bpm
    # --- HR thresholds at time of activity ---
    z5_threshold_hr: Mapped[int | None] = mapped_column(default=None)        # bpm upper limit = max athlete hr
    z4_threshold_hr: Mapped[int | None] = mapped_column(default=None)        # bpm 
    z3_threshold_hr: Mapped[int | None] = mapped_column(default=None)        # bpm anaerobic threshold hr
    z2_threshold_hr: Mapped[int | None] = mapped_column(default=None)        # bpm aerobic threshold hr
    z1_threshold_hr: Mapped[int | None] = mapped_column(default=None)        # bpm
    z0_threshold_hr: Mapped[int | None] = mapped_column(default=None)        # bpm

    athlete: Mapped["Athlete"] = relationship(back_populates="activities")

    # The derived time series and the raw recording they come from. Both
    # are None until downloaded. Deleting an activity deletes them, and
    # deleting an athlete deletes the activities, so the whole chain is
    # cleaned up automatically.
    detail: Mapped["ActivityDetail | None"] = relationship(
        back_populates="activity", cascade="all, delete-orphan"
    )
    raw: Mapped["ActivityRaw | None"] = relationship(
        back_populates="activity", cascade="all, delete-orphan"
    )
    # Garmin's complete summary record for this activity (None until synced).
    summary: Mapped["ActivitySummary | None"] = relationship(
        back_populates="activity", cascade="all, delete-orphan"
    )

class ActivityRaw(Base):
    """The recording of an activity EXACTLY as the source gave it.

    This is the source of truth. It lives in its own table, so queries on
    activities never load these blobs unless asked. Everything in
    ActivityDetail can be rebuilt from this table.
    """
    __tablename__ = "activity_raw"

    activity_id: Mapped[int] = mapped_column(
        ForeignKey("activities.id"), primary_key=True
    )
    # Which parser can read `data` ("garmin_json_gz", "fake_json"...).
    format: Mapped[str] = mapped_column(String(20))
    data: Mapped[bytes] = mapped_column(LargeBinary)

    activity: Mapped["Activity"] = relationship(back_populates="raw")

class ActivityDetail(Base):
    """DERIVED data: the clean time series of ONE activity, stored as a
    JSON document (time_s plus one list per channel, see ActivityDetails
    in providers/base.py). Can be regenerated from ActivityRaw.
    """
    __tablename__ = "activity_details"

    activity_id: Mapped[int] = mapped_column(
        ForeignKey("activities.id"), primary_key=True
    )
    samples: Mapped[dict] = mapped_column(JSON)

    activity: Mapped["Activity"] = relationship(back_populates="detail")

class ActivitySummary(Base):
    """The COMPLETE summary record of an activity, exactly as the source
    sent it (for Garmin: about a hundred fields such as elevationGain, maxHR,
    calories, training effect...). One JSON document per activity, in its
    own table so that listing activities doesn't load it.
    """
    __tablename__ = "activity_summary"

    activity_id: Mapped[int] = mapped_column(
        ForeignKey("activities.id"), primary_key=True
    )
    data: Mapped[dict] = mapped_column(JSON)

    activity: Mapped["Activity"] = relationship(back_populates="summary")

class WeeklySummary(Base):
    __tablename__ = "weeks"

    # The same (athlete, week) cannot appear twice. 
    # This protects us from having the same weekly report two times. 
    # NULL external ids (manual/test activities) never clash.
    __table_args__ = (
        UniqueConstraint("athlete_id", "week"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    # Foreign key to athletes.id. index=True makes "all activities of athlete X" fast.
    athlete_id: Mapped[int] = mapped_column(ForeignKey("athletes.id"), index=True)

    week: Mapped[date] = mapped_column(Date)

    total_time: Mapped[int | None] = mapped_column(default = None)      # total time that week, seconds
    total_time_running: Mapped[int | None] = mapped_column(default = None)      # total time that week, seconds
    total_time_cycling: Mapped[int | None] = mapped_column(default = None)      # total time that week, seconds
    total_time_bc: Mapped[int | None] = mapped_column(default = None)      # total time that week, seconds
    total_time_Xski: Mapped[int | None] = mapped_column(default = None)      # total time that week, seconds
    total_time_strength: Mapped[int | None] = mapped_column(default = None)      # total time that week, seconds
    total_time_flexibility: Mapped[int | None] = mapped_column(default = None)      # total time that week, seconds
    total_time_climbing: Mapped[int | None] = mapped_column(default = None)      # total time that week, seconds
    total_time_other: Mapped[int | None] = mapped_column(default = None)      # total time that week, seconds

    number_activities: Mapped[int | None] = mapped_column(default = None)
    number_activities_running: Mapped[int | None] = mapped_column(default = None)
    number_activities_cycling: Mapped[int | None] = mapped_column(default = None)
    number_activities_bc: Mapped[int | None] = mapped_column(default = None)
    number_activities_Xski: Mapped[int | None] = mapped_column(default = None)
    number_activities_strength: Mapped[int | None] = mapped_column(default = None)
    number_activities_flexibility: Mapped[int | None] = mapped_column(default = None)
    number_activities_climbing: Mapped[int | None] = mapped_column(default = None)
    number_activities_other: Mapped[int | None] = mapped_column(default = None)

    total_distance: Mapped[float | None] = mapped_column(default = None)
    total_distance_running: Mapped[float | None] = mapped_column(default = None)
    total_distance_cycling: Mapped[float | None] = mapped_column(default = None)
    total_distance_bc: Mapped[float | None] = mapped_column(default = None)
    total_distance_Xski: Mapped[float | None] = mapped_column(default = None)
    total_distance_climbing: Mapped[float | None] = mapped_column(default = None)
    total_distance_other: Mapped[float | None] = mapped_column(default = None)

    total_elevationGain: Mapped[float | None] = mapped_column(default = None)
    total_elevationGain_running: Mapped[float | None] = mapped_column(default = None)
    total_elevationGain_cycling: Mapped[float | None] = mapped_column(default = None)
    total_elevationGain_bc: Mapped[float | None] = mapped_column(default = None)
    total_elevationGain_Xski: Mapped[float | None] = mapped_column(default = None)
    total_elevationGain_climbing: Mapped[float | None] = mapped_column(default = None)
    total_elevationGain_other: Mapped[float | None] = mapped_column(default = None)

    z0_time: Mapped[int | None] = mapped_column(default=None)   # total time in z0, seconds
    z1_time: Mapped[int | None] = mapped_column(default=None)   # total time in z1, seconds
    z2_time: Mapped[int | None] = mapped_column(default=None)   # total time in z2, seconds
    z3_time: Mapped[int | None] = mapped_column(default=None)   # total time in z3, seconds
    z4_time: Mapped[int | None] = mapped_column(default=None)   # total time in z4, seconds
    z5_time: Mapped[int | None] = mapped_column(default=None)   # total time in z5, seconds

    z0_time_running: Mapped[int | None] = mapped_column(default=None)   # total time in z0, seconds
    z1_time_running: Mapped[int | None] = mapped_column(default=None)   # total time in z1, seconds
    z2_time_running: Mapped[int | None] = mapped_column(default=None)   # total time in z2, seconds
    z3_time_running: Mapped[int | None] = mapped_column(default=None)   # total time in z3, seconds
    z4_time_running: Mapped[int | None] = mapped_column(default=None)   # total time in z4, seconds
    z5_time_running: Mapped[int | None] = mapped_column(default=None)   # total time in z5, seconds

    z0_time_cycling: Mapped[int | None] = mapped_column(default=None)   # total time in z0, seconds
    z1_time_cycling: Mapped[int | None] = mapped_column(default=None)   # total time in z1, seconds
    z2_time_cycling: Mapped[int | None] = mapped_column(default=None)   # total time in z2, seconds
    z3_time_cycling: Mapped[int | None] = mapped_column(default=None)   # total time in z3, seconds
    z4_time_cycling: Mapped[int | None] = mapped_column(default=None)   # total time in z4, seconds
    z5_time_cycling: Mapped[int | None] = mapped_column(default=None)   # total time in z5, seconds

    z0_time_bc: Mapped[int | None] = mapped_column(default=None)   # total time in z0, seconds
    z1_time_bc: Mapped[int | None] = mapped_column(default=None)   # total time in z1, seconds
    z2_time_bc: Mapped[int | None] = mapped_column(default=None)   # total time in z2, seconds
    z3_time_bc: Mapped[int | None] = mapped_column(default=None)   # total time in z3, seconds
    z4_time_bc: Mapped[int | None] = mapped_column(default=None)   # total time in z4, seconds
    z5_time_bc: Mapped[int | None] = mapped_column(default=None)   # total time in z5, seconds

    z0_time_Xski: Mapped[int | None] = mapped_column(default=None)   # total time in z0, seconds
    z1_time_Xski: Mapped[int | None] = mapped_column(default=None)   # total time in z1, seconds
    z2_time_Xski: Mapped[int | None] = mapped_column(default=None)   # total time in z2, seconds
    z3_time_Xski: Mapped[int | None] = mapped_column(default=None)   # total time in z3, seconds
    z4_time_Xski: Mapped[int | None] = mapped_column(default=None)   # total time in z4, seconds
    z5_time_Xski: Mapped[int | None] = mapped_column(default=None)   # total time in z5, seconds

    z0_time_other: Mapped[int | None] = mapped_column(default=None)   # total time in z0, seconds
    z1_time_other: Mapped[int | None] = mapped_column(default=None)   # total time in z1, seconds
    z2_time_other: Mapped[int | None] = mapped_column(default=None)   # total time in z2, seconds
    z3_time_other: Mapped[int | None] = mapped_column(default=None)   # total time in z3, seconds
    z4_time_other: Mapped[int | None] = mapped_column(default=None)   # total time in z4, seconds
    z5_time_other: Mapped[int | None] = mapped_column(default=None)   # total time in z5, seconds

    athlete: Mapped["Athlete"] = relationship(back_populates="weeks")

class MonthlySummary(Base):
    __tablename__ = "months"

    # The same (athlete, month) cannot appear twice. 
    # This protects us from having the same monthly report two times. 
    # NULL external ids (manual/test activities) never clash.
    __table_args__ = (
        UniqueConstraint("athlete_id", "month"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    # Foreign key to athletes.id. index=True makes "all activities of athlete X" fast.
    athlete_id: Mapped[int] = mapped_column(ForeignKey("athletes.id"), index=True)

    month: Mapped[date] = mapped_column(Date)

    total_time: Mapped[int | None] = mapped_column(default = None)      # total time that month, seconds
    total_time_running: Mapped[int | None] = mapped_column(default = None)      # total time that month, seconds
    total_time_cycling: Mapped[int | None] = mapped_column(default = None)      # total time that month, seconds
    total_time_bc: Mapped[int | None] = mapped_column(default = None)      # total time that month, seconds
    total_time_Xski: Mapped[int | None] = mapped_column(default = None)      # total time that month, seconds
    total_time_strength: Mapped[int | None] = mapped_column(default = None)      # total time that month, seconds
    total_time_flexibility: Mapped[int | None] = mapped_column(default = None)      # total time that month, seconds
    total_time_climbing: Mapped[int | None] = mapped_column(default = None)      # total time that month, seconds
    total_time_other: Mapped[int | None] = mapped_column(default = None)      # total time that month, seconds

    number_activities: Mapped[int | None] = mapped_column(default = None)
    number_activities_running: Mapped[int | None] = mapped_column(default = None)
    number_activities_cycling: Mapped[int | None] = mapped_column(default = None)
    number_activities_bc: Mapped[int | None] = mapped_column(default = None)
    number_activities_Xski: Mapped[int | None] = mapped_column(default = None)
    number_activities_strength: Mapped[int | None] = mapped_column(default = None)
    number_activities_flexibility: Mapped[int | None] = mapped_column(default = None)
    number_activities_climbing: Mapped[int | None] = mapped_column(default = None)
    number_activities_other: Mapped[int | None] = mapped_column(default = None)

    total_distance: Mapped[float | None] = mapped_column(default = None)
    total_distance_running: Mapped[float | None] = mapped_column(default = None)
    total_distance_cycling: Mapped[float | None] = mapped_column(default = None)
    total_distance_bc: Mapped[float | None] = mapped_column(default = None)
    total_distance_Xski: Mapped[float | None] = mapped_column(default = None)
    total_distance_climbing: Mapped[float | None] = mapped_column(default = None)
    total_distance_other: Mapped[float | None] = mapped_column(default = None)

    total_elevationGain: Mapped[float | None] = mapped_column(default = None)
    total_elevationGain_running: Mapped[float | None] = mapped_column(default = None)
    total_elevationGain_cycling: Mapped[float | None] = mapped_column(default = None)
    total_elevationGain_bc: Mapped[float | None] = mapped_column(default = None)
    total_elevationGain_Xski: Mapped[float | None] = mapped_column(default = None)
    total_elevationGain_climbing: Mapped[float | None] = mapped_column(default = None)
    total_elevationGain_other: Mapped[float | None] = mapped_column(default = None)

    z0_time: Mapped[int | None] = mapped_column(default=None)   # total time in z0, seconds
    z1_time: Mapped[int | None] = mapped_column(default=None)   # total time in z1, seconds
    z2_time: Mapped[int | None] = mapped_column(default=None)   # total time in z2, seconds
    z3_time: Mapped[int | None] = mapped_column(default=None)   # total time in z3, seconds
    z4_time: Mapped[int | None] = mapped_column(default=None)   # total time in z4, seconds
    z5_time: Mapped[int | None] = mapped_column(default=None)   # total time in z5, seconds

    z0_time_running: Mapped[int | None] = mapped_column(default=None)   # total time in z0, seconds
    z1_time_running: Mapped[int | None] = mapped_column(default=None)   # total time in z1, seconds
    z2_time_running: Mapped[int | None] = mapped_column(default=None)   # total time in z2, seconds
    z3_time_running: Mapped[int | None] = mapped_column(default=None)   # total time in z3, seconds
    z4_time_running: Mapped[int | None] = mapped_column(default=None)   # total time in z4, seconds
    z5_time_running: Mapped[int | None] = mapped_column(default=None)   # total time in z5, seconds

    z0_time_cycling: Mapped[int | None] = mapped_column(default=None)   # total time in z0, seconds
    z1_time_cycling: Mapped[int | None] = mapped_column(default=None)   # total time in z1, seconds
    z2_time_cycling: Mapped[int | None] = mapped_column(default=None)   # total time in z2, seconds
    z3_time_cycling: Mapped[int | None] = mapped_column(default=None)   # total time in z3, seconds
    z4_time_cycling: Mapped[int | None] = mapped_column(default=None)   # total time in z4, seconds
    z5_time_cycling: Mapped[int | None] = mapped_column(default=None)   # total time in z5, seconds

    z0_time_bc: Mapped[int | None] = mapped_column(default=None)   # total time in z0, seconds
    z1_time_bc: Mapped[int | None] = mapped_column(default=None)   # total time in z1, seconds
    z2_time_bc: Mapped[int | None] = mapped_column(default=None)   # total time in z2, seconds
    z3_time_bc: Mapped[int | None] = mapped_column(default=None)   # total time in z3, seconds
    z4_time_bc: Mapped[int | None] = mapped_column(default=None)   # total time in z4, seconds
    z5_time_bc: Mapped[int | None] = mapped_column(default=None)   # total time in z5, seconds

    z0_time_Xski: Mapped[int | None] = mapped_column(default=None)   # total time in z0, seconds
    z1_time_Xski: Mapped[int | None] = mapped_column(default=None)   # total time in z1, seconds
    z2_time_Xski: Mapped[int | None] = mapped_column(default=None)   # total time in z2, seconds
    z3_time_Xski: Mapped[int | None] = mapped_column(default=None)   # total time in z3, seconds
    z4_time_Xski: Mapped[int | None] = mapped_column(default=None)   # total time in z4, seconds
    z5_time_Xski: Mapped[int | None] = mapped_column(default=None)   # total time in z5, seconds

    z0_time_other: Mapped[int | None] = mapped_column(default=None)   # total time in z0, seconds
    z1_time_other: Mapped[int | None] = mapped_column(default=None)   # total time in z1, seconds
    z2_time_other: Mapped[int | None] = mapped_column(default=None)   # total time in z2, seconds
    z3_time_other: Mapped[int | None] = mapped_column(default=None)   # total time in z3, seconds
    z4_time_other: Mapped[int | None] = mapped_column(default=None)   # total time in z4, seconds
    z5_time_other: Mapped[int | None] = mapped_column(default=None)   # total time in z5, seconds

    athlete: Mapped["Athlete"] = relationship(back_populates="months")

class QuadrimesterlySummary(Base):
    __tablename__ = "quadrimesters"

    # The same (athlete, quadrimester) cannot appear twice. 
    # This protects us from having the same quadrimesterly report two times. 
    # NULL external ids (manual/test activities) never clash.
    __table_args__ = (
        UniqueConstraint("athlete_id", "quadrimester"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    # Foreign key to athletes.id. index=True makes "all activities of athlete X" fast.
    athlete_id: Mapped[int] = mapped_column(ForeignKey("athletes.id"), index=True)

    quadrimester: Mapped[date] = mapped_column(Date)

    total_time: Mapped[int | None] = mapped_column(default = None)      # total time that quadrimester, seconds
    total_time_running: Mapped[int | None] = mapped_column(default = None)      # total time that quadrimester, seconds
    total_time_cycling: Mapped[int | None] = mapped_column(default = None)      # total time that quadrimester, seconds
    total_time_bc: Mapped[int | None] = mapped_column(default = None)      # total time that quadrimester, seconds
    total_time_Xski: Mapped[int | None] = mapped_column(default = None)      # total time that quadrimester, seconds
    total_time_strength: Mapped[int | None] = mapped_column(default = None)      # total time that quadrimester, seconds
    total_time_flexibility: Mapped[int | None] = mapped_column(default = None)      # total time that quadrimester, seconds
    total_time_climbing: Mapped[int | None] = mapped_column(default = None)      # total time that quadrimester, seconds
    total_time_other: Mapped[int | None] = mapped_column(default = None)      # total time that quadrimester, seconds

    number_activities: Mapped[int | None] = mapped_column(default = None)
    number_activities_running: Mapped[int | None] = mapped_column(default = None)
    number_activities_cycling: Mapped[int | None] = mapped_column(default = None)
    number_activities_bc: Mapped[int | None] = mapped_column(default = None)
    number_activities_Xski: Mapped[int | None] = mapped_column(default = None)
    number_activities_strength: Mapped[int | None] = mapped_column(default = None)
    number_activities_flexibility: Mapped[int | None] = mapped_column(default = None)
    number_activities_climbing: Mapped[int | None] = mapped_column(default = None)
    number_activities_other: Mapped[int | None] = mapped_column(default = None)

    total_distance: Mapped[float | None] = mapped_column(default = None)
    total_distance_running: Mapped[float | None] = mapped_column(default = None)
    total_distance_cycling: Mapped[float | None] = mapped_column(default = None)
    total_distance_bc: Mapped[float | None] = mapped_column(default = None)
    total_distance_Xski: Mapped[float | None] = mapped_column(default = None)
    total_distance_climbing: Mapped[float | None] = mapped_column(default = None)
    total_distance_other: Mapped[float | None] = mapped_column(default = None)

    total_elevationGain: Mapped[float | None] = mapped_column(default = None)
    total_elevationGain_running: Mapped[float | None] = mapped_column(default = None)
    total_elevationGain_cycling: Mapped[float | None] = mapped_column(default = None)
    total_elevationGain_bc: Mapped[float | None] = mapped_column(default = None)
    total_elevationGain_Xski: Mapped[float | None] = mapped_column(default = None)
    total_elevationGain_climbing: Mapped[float | None] = mapped_column(default = None)
    total_elevationGain_other: Mapped[float | None] = mapped_column(default = None)

    z0_time: Mapped[int | None] = mapped_column(default=None)   # total time in z0, seconds
    z1_time: Mapped[int | None] = mapped_column(default=None)   # total time in z1, seconds
    z2_time: Mapped[int | None] = mapped_column(default=None)   # total time in z2, seconds
    z3_time: Mapped[int | None] = mapped_column(default=None)   # total time in z3, seconds
    z4_time: Mapped[int | None] = mapped_column(default=None)   # total time in z4, seconds
    z5_time: Mapped[int | None] = mapped_column(default=None)   # total time in z5, seconds

    z0_time_running: Mapped[int | None] = mapped_column(default=None)   # total time in z0, seconds
    z1_time_running: Mapped[int | None] = mapped_column(default=None)   # total time in z1, seconds
    z2_time_running: Mapped[int | None] = mapped_column(default=None)   # total time in z2, seconds
    z3_time_running: Mapped[int | None] = mapped_column(default=None)   # total time in z3, seconds
    z4_time_running: Mapped[int | None] = mapped_column(default=None)   # total time in z4, seconds
    z5_time_running: Mapped[int | None] = mapped_column(default=None)   # total time in z5, seconds

    z0_time_cycling: Mapped[int | None] = mapped_column(default=None)   # total time in z0, seconds
    z1_time_cycling: Mapped[int | None] = mapped_column(default=None)   # total time in z1, seconds
    z2_time_cycling: Mapped[int | None] = mapped_column(default=None)   # total time in z2, seconds
    z3_time_cycling: Mapped[int | None] = mapped_column(default=None)   # total time in z3, seconds
    z4_time_cycling: Mapped[int | None] = mapped_column(default=None)   # total time in z4, seconds
    z5_time_cycling: Mapped[int | None] = mapped_column(default=None)   # total time in z5, seconds

    z0_time_bc: Mapped[int | None] = mapped_column(default=None)   # total time in z0, seconds
    z1_time_bc: Mapped[int | None] = mapped_column(default=None)   # total time in z1, seconds
    z2_time_bc: Mapped[int | None] = mapped_column(default=None)   # total time in z2, seconds
    z3_time_bc: Mapped[int | None] = mapped_column(default=None)   # total time in z3, seconds
    z4_time_bc: Mapped[int | None] = mapped_column(default=None)   # total time in z4, seconds
    z5_time_bc: Mapped[int | None] = mapped_column(default=None)   # total time in z5, seconds

    z0_time_Xski: Mapped[int | None] = mapped_column(default=None)   # total time in z0, seconds
    z1_time_Xski: Mapped[int | None] = mapped_column(default=None)   # total time in z1, seconds
    z2_time_Xski: Mapped[int | None] = mapped_column(default=None)   # total time in z2, seconds
    z3_time_Xski: Mapped[int | None] = mapped_column(default=None)   # total time in z3, seconds
    z4_time_Xski: Mapped[int | None] = mapped_column(default=None)   # total time in z4, seconds
    z5_time_Xski: Mapped[int | None] = mapped_column(default=None)   # total time in z5, seconds

    z0_time_other: Mapped[int | None] = mapped_column(default=None)   # total time in z0, seconds
    z1_time_other: Mapped[int | None] = mapped_column(default=None)   # total time in z1, seconds
    z2_time_other: Mapped[int | None] = mapped_column(default=None)   # total time in z2, seconds
    z3_time_other: Mapped[int | None] = mapped_column(default=None)   # total time in z3, seconds
    z4_time_other: Mapped[int | None] = mapped_column(default=None)   # total time in z4, seconds
    z5_time_other: Mapped[int | None] = mapped_column(default=None)   # total time in z5, seconds

    athlete: Mapped["Athlete"] = relationship(back_populates="quadrimesters")

class YearlySummary(Base):
    __tablename__ = "years"

    # The same (athlete, year) cannot appear twice. 
    # This protects us from having the same yearly report two times. 
    # NULL external ids (manual/test activities) never clash.
    __table_args__ = (
        UniqueConstraint("athlete_id", "year"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    # Foreign key to athletes.id. index=True makes "all activities of athlete X" fast.
    athlete_id: Mapped[int] = mapped_column(ForeignKey("athletes.id"), index=True)

    year: Mapped[date] = mapped_column(Date)

    total_time: Mapped[int | None] = mapped_column(default = None)      # total time that year, seconds
    total_time_running: Mapped[int | None] = mapped_column(default = None)      # total time that year, seconds
    total_time_cycling: Mapped[int | None] = mapped_column(default = None)      # total time that year, seconds
    total_time_bc: Mapped[int | None] = mapped_column(default = None)      # total time that year, seconds
    total_time_Xski: Mapped[int | None] = mapped_column(default = None)      # total time that year, seconds
    total_time_strength: Mapped[int | None] = mapped_column(default = None)      # total time that year, seconds
    total_time_flexibility: Mapped[int | None] = mapped_column(default = None)      # total time that year, seconds
    total_time_climbing: Mapped[int | None] = mapped_column(default = None)      # total time that year, seconds
    total_time_other: Mapped[int | None] = mapped_column(default = None)      # total time that year, seconds

    number_activities: Mapped[int | None] = mapped_column(default = None)
    number_activities_running: Mapped[int | None] = mapped_column(default = None)
    number_activities_cycling: Mapped[int | None] = mapped_column(default = None)
    number_activities_bc: Mapped[int | None] = mapped_column(default = None)
    number_activities_Xski: Mapped[int | None] = mapped_column(default = None)
    number_activities_strength: Mapped[int | None] = mapped_column(default = None)
    number_activities_flexibility: Mapped[int | None] = mapped_column(default = None)
    number_activities_climbing: Mapped[int | None] = mapped_column(default = None)
    number_activities_other: Mapped[int | None] = mapped_column(default = None)

    total_distance: Mapped[float | None] = mapped_column(default = None)
    total_distance_running: Mapped[float | None] = mapped_column(default = None)
    total_distance_cycling: Mapped[float | None] = mapped_column(default = None)
    total_distance_bc: Mapped[float | None] = mapped_column(default = None)
    total_distance_Xski: Mapped[float | None] = mapped_column(default = None)
    total_distance_climbing: Mapped[float | None] = mapped_column(default = None)
    total_distance_other: Mapped[float | None] = mapped_column(default = None)

    total_elevationGain: Mapped[float | None] = mapped_column(default = None)
    total_elevationGain_running: Mapped[float | None] = mapped_column(default = None)
    total_elevationGain_cycling: Mapped[float | None] = mapped_column(default = None)
    total_elevationGain_bc: Mapped[float | None] = mapped_column(default = None)
    total_elevationGain_Xski: Mapped[float | None] = mapped_column(default = None)
    total_elevationGain_climbing: Mapped[float | None] = mapped_column(default = None)
    total_elevationGain_other: Mapped[float | None] = mapped_column(default = None)

    z0_time: Mapped[int | None] = mapped_column(default=None)   # total time in z0, seconds
    z1_time: Mapped[int | None] = mapped_column(default=None)   # total time in z1, seconds
    z2_time: Mapped[int | None] = mapped_column(default=None)   # total time in z2, seconds
    z3_time: Mapped[int | None] = mapped_column(default=None)   # total time in z3, seconds
    z4_time: Mapped[int | None] = mapped_column(default=None)   # total time in z4, seconds
    z5_time: Mapped[int | None] = mapped_column(default=None)   # total time in z5, seconds

    z0_time_running: Mapped[int | None] = mapped_column(default=None)   # total time in z0, seconds
    z1_time_running: Mapped[int | None] = mapped_column(default=None)   # total time in z1, seconds
    z2_time_running: Mapped[int | None] = mapped_column(default=None)   # total time in z2, seconds
    z3_time_running: Mapped[int | None] = mapped_column(default=None)   # total time in z3, seconds
    z4_time_running: Mapped[int | None] = mapped_column(default=None)   # total time in z4, seconds
    z5_time_running: Mapped[int | None] = mapped_column(default=None)   # total time in z5, seconds

    z0_time_cycling: Mapped[int | None] = mapped_column(default=None)   # total time in z0, seconds
    z1_time_cycling: Mapped[int | None] = mapped_column(default=None)   # total time in z1, seconds
    z2_time_cycling: Mapped[int | None] = mapped_column(default=None)   # total time in z2, seconds
    z3_time_cycling: Mapped[int | None] = mapped_column(default=None)   # total time in z3, seconds
    z4_time_cycling: Mapped[int | None] = mapped_column(default=None)   # total time in z4, seconds
    z5_time_cycling: Mapped[int | None] = mapped_column(default=None)   # total time in z5, seconds

    z0_time_bc: Mapped[int | None] = mapped_column(default=None)   # total time in z0, seconds
    z1_time_bc: Mapped[int | None] = mapped_column(default=None)   # total time in z1, seconds
    z2_time_bc: Mapped[int | None] = mapped_column(default=None)   # total time in z2, seconds
    z3_time_bc: Mapped[int | None] = mapped_column(default=None)   # total time in z3, seconds
    z4_time_bc: Mapped[int | None] = mapped_column(default=None)   # total time in z4, seconds
    z5_time_bc: Mapped[int | None] = mapped_column(default=None)   # total time in z5, seconds

    z0_time_Xski: Mapped[int | None] = mapped_column(default=None)   # total time in z0, seconds
    z1_time_Xski: Mapped[int | None] = mapped_column(default=None)   # total time in z1, seconds
    z2_time_Xski: Mapped[int | None] = mapped_column(default=None)   # total time in z2, seconds
    z3_time_Xski: Mapped[int | None] = mapped_column(default=None)   # total time in z3, seconds
    z4_time_Xski: Mapped[int | None] = mapped_column(default=None)   # total time in z4, seconds
    z5_time_Xski: Mapped[int | None] = mapped_column(default=None)   # total time in z5, seconds

    z0_time_other: Mapped[int | None] = mapped_column(default=None)   # total time in z0, seconds
    z1_time_other: Mapped[int | None] = mapped_column(default=None)   # total time in z1, seconds
    z2_time_other: Mapped[int | None] = mapped_column(default=None)   # total time in z2, seconds
    z3_time_other: Mapped[int | None] = mapped_column(default=None)   # total time in z3, seconds
    z4_time_other: Mapped[int | None] = mapped_column(default=None)   # total time in z4, seconds
    z5_time_other: Mapped[int | None] = mapped_column(default=None)   # total time in z5, seconds

    athlete: Mapped["Athlete"] = relationship(back_populates="years")