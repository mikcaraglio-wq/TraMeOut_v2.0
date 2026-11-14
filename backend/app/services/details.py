"""Recordings and time series of activities.

Flow for one activity:
  download the recording -> store it (raw) -> parse it -> store the series

No HTTP code here (same rule as the other services).
"""
import logging
from dataclasses import asdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models
from ..parsers import parse_recording
from ..providers import ActivityProvider, ProviderError, get_provider

logger = logging.getLogger(__name__)


class DetailsNotAvailable(Exception):
    """This activity cannot have details (test data, manual entry...).
    The router turns it into a 404."""


def activities_missing_details(db: Session, athlete_id: int, source: str) -> list[models.Activity]:
    """Activities of this athlete and source that still have no series,
    newest first (if a download is interrupted, the most useful
    activities are already there).

    In SQL this is an "anti-join": LEFT JOIN the details table and keep
    the rows where the join found NOTHING (detail id IS NULL).
    """
    query = (
        select(models.Activity)
        .outerjoin(
            models.ActivityDetail,
            models.ActivityDetail.activity_id == models.Activity.id,
        )
        .where(
            models.Activity.athlete_id == athlete_id,
            models.Activity.source == source,
            models.Activity.external_id.is_not(None),
            models.ActivityDetail.activity_id.is_(None),
        )
        .order_by(models.Activity.start_time.desc())
    )
    return db.scalars(query).all()


def get_activity_details(
    db: Session, activity: models.Activity, provider: ActivityProvider | None = None
) -> dict:
    """Return the samples of an activity, doing whatever is still needed:
    download the recording, parse it, store both.

    `provider` is optional. The download loop passes ITS provider, so one
    login is reused for hundreds of activities. If omitted (opening one
    activity in the app) we create one from the activity's source.
    """
    # 1) Already done: no download, no parsing.
    if activity.detail is not None:
        return activity.detail.samples

    if activity.external_id is None:
        raise DetailsNotAvailable("This activity has no external id: no details to download.")

    # 2) Do we already have the raw recording? (An earlier run may have
    #    downloaded it and then failed while parsing.) If so, use it and
    #    NEVER contact the source again.
    if activity.raw is not None:
        recording_format, data = activity.raw.format, activity.raw.data
    else:
        if provider is None:
            try:
                provider = get_provider(activity.source, activity.athlete_id)
            except ValueError:
                raise DetailsNotAvailable(
                    f"Activities from source '{activity.source}' have no detailed data."
                )

        # May raise ProviderError / RateLimitError: handled by the caller.
        recording = provider.download_recording(activity.external_id, activity.duration_s)

        # Store the raw data and COMMIT NOW, before parsing. If the parser
        # fails below, the download is not lost.
        activity.raw = models.ActivityRaw(format=recording.format, data=recording.data)
        db.commit()
        recording_format, data = recording.format, recording.data

    # 3) Parse and store the derived series.
    samples = asdict(parse_recording(recording_format, data))
    activity.detail = models.ActivityDetail(samples=samples)
    db.commit()
    return samples


def rebuild_all(db: Session) -> tuple[int, int]:
    """Regenerate EVERY derived series from the stored raw recordings,
    without contacting any source. Returns (rebuilt, failed).

    Use it after improving a parser (new channel, fixed key name).
    """
    rebuilt = failed = 0
    activity_ids = db.scalars(select(models.ActivityRaw.activity_id)).all()

    for activity_id in activity_ids:
        raw = db.get(models.ActivityRaw, activity_id)
        try:
            samples = asdict(parse_recording(raw.format, raw.data))
        except ProviderError as e:
            logger.warning("Cannot rebuild activity %s: %s", activity_id, e)
            failed += 1
            continue

        detail = db.get(models.ActivityDetail, activity_id)
        if detail is not None:
            detail.samples = samples  # assignment => SQLAlchemy sees the change
        else:
            detail = models.ActivityDetail(activity_id=activity_id, samples=samples)
            db.add(detail)
        db.commit()

        # Free memory (the raw blob can be large), but ONLY the two objects
        # this function loaded. expunge_all() would also detach objects that
        # belong to the caller, which is what broke the test.
        db.expunge(raw)
        db.expunge(detail)
        rebuilt += 1

    return rebuilt, failed
