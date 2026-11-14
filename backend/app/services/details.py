"""Time-series details of activities: download once, then serve from cache.

No HTTP code here (same rule as the other services).
"""
from dataclasses import asdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models
from ..providers import ActivityProvider, get_provider


class DetailsNotAvailable(Exception):
    """This activity cannot have details (test data, manual entry...).
    The router turns it into a 404."""


def activities_missing_details(db: Session, athlete_id: int, source: str) -> list[models.Activity]:
    """Activities of this athlete and source that still have no details,
    newest first (so if a download is interrupted, the most useful
    activities are already there).

    In SQL this is a classic "anti-join": LEFT JOIN the details table and
    keep the rows where the join found NOTHING (detail id IS NULL).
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
    """Return the samples of an activity, downloading them if needed.

    `provider` is optional. The download loop passes ITS provider, so one
    login is reused for hundreds of activities. If omitted (opening a
    single activity in the app) we create one from the activity's source.
    """
    # 1) Cache hit: no request to the provider.
    if activity.detail is not None:
        return activity.detail.samples

    # 2) Only activities that came from a real provider can have details.
    if activity.external_id is None:
        raise DetailsNotAvailable("This activity has no external id: no details to download.")
    if provider is None:
        try:
            provider = get_provider(activity.source, activity.athlete_id)
        except ValueError:
            raise DetailsNotAvailable(
                f"Activities from source '{activity.source}' have no detailed data."
            )

    # 3) Download (may raise ProviderError, handled by the caller).
    details = provider.fetch_activity_details(activity.external_id, activity.duration_s)

    # 4) Store as a JSON-friendly dictionary.
    samples = asdict(details)
    activity.detail = models.ActivityDetail(samples=samples)
    db.commit()
    return samples
