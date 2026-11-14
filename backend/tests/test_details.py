"""Tests of the activity details: service (cache) and Garmin translation."""
import pytest
from sqlalchemy import func, select

from app import models
from app.providers.base import ProviderError
from app.providers.fake import FakeProvider
from app.providers.garmin import GarminProvider
from app.services import details as details_service
from app.services.sync import sync_athlete
from tests.helpers import add_activity, make_athlete


def first_fake_activity(db, athlete):
    """Import the fake activities and return one of them."""
    sync_athlete(db, athlete.id, FakeProvider(athlete.id), only_new=False)
    return db.scalars(
        select(models.Activity).where(models.Activity.athlete_id == athlete.id)
    ).first()


def test_details_are_downloaded_once_then_served_from_cache(db, monkeypatch):
    athlete = make_athlete(db)
    activity = first_fake_activity(db, athlete)

    first = details_service.get_activity_details(db, activity)
    n = len(first["time_s"])
    assert n > 10
    # All the columns must have the same length.
    assert len(first["heart_rate"]) == len(first["speed_ms"]) == len(first["altitude_m"]) == n

    # Now sabotage the provider: if the service asked it again, the test fails.
    def must_not_be_called(self, *args):
        raise AssertionError("The provider was called a second time!")

    monkeypatch.setattr(FakeProvider, "fetch_activity_details", must_not_be_called)

    second = details_service.get_activity_details(db, activity)
    assert second == first  # same data, read from the database


def test_activity_from_unknown_source_has_no_details(db):
    athlete = make_athlete(db)
    add_activity(db, athlete.id)  # helper uses source="test", not a provider
    activity = db.scalars(select(models.Activity)).one()
