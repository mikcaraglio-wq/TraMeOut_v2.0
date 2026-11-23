"""Imports the activity LIST from a provider: stores the new activities
and keeps their complete summaries up to date.

Like the other services: no HTTP code here. It receives a database
session and an already-built provider, and returns plain data.
"""
from dataclasses import asdict

from sqlalchemy import func, select
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from .. import models
from ..providers import ActivityProvider
from .thresholds import get_thresholds_for_sport



def sync_athlete(
    db: Session, athlete_id: int, provider: ActivityProvider, only_new: bool
) -> dict:
    """Import activities of one athlete. Returns counts for the user.

    only_new=False: ask the provider for everything.
    only_new=True:  ask only for what is newer than our latest activity
                    from this provider.
    Running a sync twice never creates duplicates (it is "idempotent").

    For activities we ALREADY have, the complete summary is created if it
    is missing and replaced if the source's record has changed. That is
    how summaries reach activities downloaded before they were stored,
    with the same single request.
    """
    athlete = db.get(models.Athlete, athlete_id)

    same_source = (
        models.Activity.athlete_id == athlete_id,
        models.Activity.source == provider.name,
    )

    since = None
    # since = datetime.now() - timedelta(days=30)
    if only_new:
        # Latest start time we already have from THIS provider (None if none).
        since = db.scalar(select(func.max(models.Activity.start_time)).where(*same_source))

    # list() forces the provider to produce everything now. If it fails
    # half-way (ProviderError) nothing has been added to the database yet.
    fetched = list(provider.fetch_activities(since))

    # external_id -> database id, for the activities we already have.
    known = {
        external_id: activity_id
        for activity_id, external_id in db.execute(
            select(models.Activity.id, models.Activity.external_id).where(*same_source)
        )
        if external_id is not None
    }
    # Their stored summaries, by activity id.
    summaries = {
        s.activity_id: s
        for s in db.scalars(
            select(models.ActivitySummary)
            .join(models.Activity, models.Activity.id == models.ActivitySummary.activity_id)
            .where(*same_source)
        )
    }

    added = 0
    updated = 0
    new_ids: set[str] = set()  # guards against repeats inside `fetched`

    for item in fetched:
        if item.external_id in new_ids:
            continue

        # asdict(item) -> {"external_id": ..., "name": ..., "raw": {...}}.
        # `raw` is not a column of Activity: it goes to its own table.
        fields = asdict(item)
        raw = fields.pop("raw")

        activity_id = known.get(item.external_id)
        if activity_id is None:
            # A NEW activity. ** unpacks the dictionary into keyword
            # arguments: it works because the ProviderActivity fields have
            # the same names as the Activity columns.
            fields.update(get_thresholds_for_sport(athlete, item.sport_category))
            activity = models.Activity(athlete_id=athlete_id, source=provider.name, **fields)
            if raw is not None:
                activity.summary = models.ActivitySummary(data=raw)
            db.add(activity)
            new_ids.add(item.external_id)
            added += 1
        elif raw is not None:
            # An activity we already have: complete or refresh its summary.
            stored = summaries.get(activity_id)
            if stored is None:
                db.add(models.ActivitySummary(activity_id=activity_id, data=raw))
                updated += 1
            elif stored.data != raw:
                stored.data = raw  # assignment => SQLAlchemy sees the change
                updated += 1

    db.commit()  # one commit for the whole batch: all saved or none
    return {
        "fetched": len(fetched),
        "added": added,
        "skipped": len(fetched) - added,   # already present
        "updated": updated,                # of those, summaries created or refreshed
    }
