"""Tests of the complete activity summaries stored during the sync."""
from sqlalchemy import func, select

from app import models
from app.providers.fake import FakeProvider
from app.services.sync import sync_athlete
from tests.helpers import make_athlete


def count(db, model):
    return db.scalar(select(func.count()).select_from(model))


def test_new_activities_get_their_complete_summary(db):
    athlete = make_athlete(db)
    result = sync_athlete(db, athlete.id, FakeProvider(athlete.id), only_new=False)

    assert count(db, models.ActivitySummary) == result["added"]
    summary = db.scalars(select(models.ActivitySummary)).first()
    assert "maxHR" in summary.data


def test_a_second_sync_changes_no_summary(db):
    athlete = make_athlete(db)
    sync_athlete(db, athlete.id, FakeProvider(athlete.id), only_new=False)

    second = sync_athlete(db, athlete.id, FakeProvider(athlete.id), only_new=False)

    assert second["added"] == 0
    assert second["updated"] == 0  # nothing changed, nothing rewritten


def test_a_missing_summary_is_filled_in_by_a_later_sync(db):
    athlete = make_athlete(db)
    first = sync_athlete(db, athlete.id, FakeProvider(athlete.id), only_new=False)

    # Simulate an activity downloaded before summaries were stored.
    db.delete(db.scalars(select(models.ActivitySummary)).first())
    db.commit()
    assert count(db, models.ActivitySummary) == first["added"] - 1

    result = sync_athlete(db, athlete.id, FakeProvider(athlete.id), only_new=False)

    assert result["added"] == 0
    assert result["updated"] == 1
    assert count(db, models.ActivitySummary) == first["added"]


class ChangedProvider(FakeProvider):
    """The source now reports a different value, as Garmin does when it
    refines a training load."""

    def fetch_activities(self, since=None):
        for item in super().fetch_activities(since):
            item.raw = {**item.raw, "maxHR": item.raw["maxHR"] + 1}
            yield item


def test_a_changed_summary_is_refreshed(db):
    athlete = make_athlete(db)
    first = sync_athlete(db, athlete.id, FakeProvider(athlete.id), only_new=False)

    result = sync_athlete(db, athlete.id, ChangedProvider(athlete.id), only_new=False)

    assert result["updated"] == first["added"]


class NoSummaryProvider(FakeProvider):
    def fetch_activities(self, since=None):
        for item in super().fetch_activities(since):
            item.raw = None
            yield item


def test_a_provider_without_summaries_still_works(db):
    athlete = make_athlete(db)
    result = sync_athlete(db, athlete.id, NoSummaryProvider(athlete.id), only_new=False)

    assert result["added"] > 0
    assert count(db, models.ActivitySummary) == 0


def test_deleting_athlete_deletes_summaries(db):
    athlete = make_athlete(db)
    sync_athlete(db, athlete.id, FakeProvider(athlete.id), only_new=False)

    db.delete(athlete)
    db.commit()

    assert count(db, models.ActivitySummary) == 0
