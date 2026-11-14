"""Tests of the sync service (the activity list), using FakeProvider."""
import pytest
from sqlalchemy import func, select

from app import models
from app.providers.base import ActivityProvider, ProviderError
from app.providers.fake import FakeProvider
from app.services.sync import sync_athlete
from tests.helpers import make_athlete


def count_activities(db):
    return db.scalar(select(func.count(models.Activity.id)))


def test_first_sync_adds_everything(db):
    athlete = make_athlete(db)
    result = sync_athlete(db, athlete.id, FakeProvider(athlete.id), only_new=False)

    assert result["fetched"] > 0
    assert result["added"] == result["fetched"]
    assert result["skipped"] == 0
    assert count_activities(db) == result["added"]


def test_sync_twice_creates_no_duplicates(db):
    """Idempotence: the second run must change nothing."""
    athlete = make_athlete(db)
    provider = FakeProvider(athlete.id)

    first = sync_athlete(db, athlete.id, provider, only_new=False)
    second = sync_athlete(db, athlete.id, provider, only_new=False)

    assert second["added"] == 0
    assert second["skipped"] == first["fetched"]
    assert count_activities(db) == first["added"]


def test_only_new_downloads_just_the_missing_recent_ones(db):
    athlete = make_athlete(db)
    provider = FakeProvider(athlete.id)
    sync_athlete(db, athlete.id, provider, only_new=False)

    # Simulate "5 new workouts appeared": delete our 5 newest.
    newest = db.scalars(
        select(models.Activity)
        .where(models.Activity.athlete_id == athlete.id)
        .order_by(models.Activity.start_time.desc())
        .limit(5)
    ).all()
    for activity in newest:
        db.delete(activity)
    db.commit()

    result = sync_athlete(db, athlete.id, provider, only_new=True)

    # The provider was asked only for what is newer than what we kept.
    assert result["fetched"] == 5
    assert result["added"] == 5


def test_same_external_id_is_allowed_for_different_athletes(db):
    """The unique rule is per athlete: two athletes can both own a
    fake-20250101 activity."""
    anna = make_athlete(db, "Anna")
    marco = make_athlete(db, "Marco")

    first = sync_athlete(db, anna.id, FakeProvider(anna.id), only_new=False)
    second = sync_athlete(db, marco.id, FakeProvider(marco.id), only_new=False)

    assert second["added"] == first["added"]


class BrokenProvider(ActivityProvider):
    """A provider that always fails, to test the error path."""

    name = "broken"

    def fetch_activities(self, since=None):
        raise ProviderError("Service unavailable")

    def download_recording(self, external_id, duration_s):
        raise ProviderError("Service unavailable")


def test_provider_failure_saves_nothing(db):
    athlete = make_athlete(db)

    # pytest.raises passes only if the code inside raises that exception.
    with pytest.raises(ProviderError):
        sync_athlete(db, athlete.id, BrokenProvider(athlete.id), only_new=False)

    assert count_activities(db) == 0
