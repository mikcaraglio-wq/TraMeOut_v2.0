"""Downloads activities from a provider and stores the new ones.

Like the stats service: no HTTP code here. It receives a database session
and an already-built provider, and returns plain data.
"""
from dataclasses import asdict

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models
from ..providers import ActivityProvider


def sync_athlete(
    db: Session, athlete_id: int, provider: ActivityProvider, only_new: bool
) -> dict:
    """Import activities of one athlete. Returns counts for the user.

    only_new=False: ask the provider for everything.
    only_new=True:  ask only for what is newer than our latest activity
                    from this provider.
    In both cases activities we already have are skipped, so running a
    sync twice never creates duplicates (it is "idempotent").
    """
    same_source = (
        models.Activity.athlete_id == athlete_id,
        models.Activity.source == provider.name,
    )

    since = None
    if only_new:
        # Latest start time we already have from THIS provider. If there are
        # none, max() gives NULL -> None -> the provider returns everything.
        since = db.scalar(select(func.max(models.Activity.start_time)).where(*same_source))

    # list() forces the provider to produce everything now. If it fails
    # half-way (ProviderError) nothing has been added to the database yet.
    fetched = list(provider.fetch_activities(since))

    # Ids we already store, as a set: checking `x in set` is very fast.
    known_ids = set(db.scalars(select(models.Activity.external_id).where(*same_source)))

    added = 0
    for item in fetched:
        if item.external_id in known_ids:
            continue
        db.add(
            # asdict(item) -> {"external_id": ..., "name": ..., ...}
            # ** unpacks it into keyword arguments. This works because
            # ProviderActivity fields have the same names as the columns.
            models.Activity(athlete_id=athlete_id, source=provider.name, **asdict(item))
        )
        known_ids.add(item.external_id)  # guards against repeats inside `fetched`
        added += 1

    db.commit()  # one commit for the whole batch: all saved or none
    return {"fetched": len(fetched), "added": added, "skipped": len(fetched) - added}
