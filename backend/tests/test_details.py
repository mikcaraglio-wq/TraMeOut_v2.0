"""Tests of the recording pipeline: download, store raw, parse, cache, rebuild."""
import pytest
from sqlalchemy import func, select

from app import models
from app.providers.base import ProviderError
from app.providers.fake import FakeProvider
from app.services import details as details_service
from app.services.sync import sync_athlete
from tests.helpers import add_activity, make_athlete


def first_fake_activity(db, athlete):
    """Import the fake activities and return one of them."""
    sync_athlete(db, athlete.id, FakeProvider(athlete.id), only_new=False)
    return db.scalars(
        select(models.Activity).where(models.Activity.athlete_id == athlete.id)
    ).first()


def must_not_be_called(self, *args):
    raise AssertionError("The provider was called again!")


def test_details_are_downloaded_once_then_served_from_cache(db, monkeypatch):
    athlete = make_athlete(db)
    activity = first_fake_activity(db, athlete)

    first = details_service.get_activity_details(db, activity)
    n = len(first["time_s"])
    assert n > 10
    # Every channel must have the same length as the time axis.
    assert all(len(column) == n for column in first.values())

    # Sabotage the provider: asking it again would fail the test.
    monkeypatch.setattr(FakeProvider, "download_recording", must_not_be_called)

    assert details_service.get_activity_details(db, activity) == first


def test_the_raw_recording_is_stored_too(db):
    athlete = make_athlete(db)
    activity = first_fake_activity(db, athlete)
    details_service.get_activity_details(db, activity)

    raw = db.get(models.ActivityRaw, activity.id)
    assert raw is not None
    assert raw.format == "fake_json"
    assert len(raw.data) > 100


def test_parse_failure_keeps_the_raw_and_does_not_download_again(db, monkeypatch):
    athlete = make_athlete(db)
    activity = first_fake_activity(db, athlete)
    real_parse = details_service.parse_recording

    def broken_parser(*args):
        raise ProviderError("parser bug")

    # 1) The download works but the parser fails.
    monkeypatch.setattr(details_service, "parse_recording", broken_parser)
    with pytest.raises(ProviderError):
        details_service.get_activity_details(db, activity)

    assert db.get(models.ActivityRaw, activity.id) is not None  # raw is safe
    assert db.get(models.ActivityDetail, activity.id) is None   # no series yet

    # 2) "Fix the parser" and forbid any new download.
    monkeypatch.setattr(details_service, "parse_recording", real_parse)
    monkeypatch.setattr(FakeProvider, "download_recording", must_not_be_called)

    samples = details_service.get_activity_details(db, activity)
    assert len(samples["time_s"]) > 10


def test_rebuild_regenerates_series_from_raw_without_the_provider(db, monkeypatch):
    athlete = make_athlete(db)
    activity = first_fake_activity(db, athlete)
    original = details_service.get_activity_details(db, activity)

    # Damage the derived data (the raw recording stays intact).
    detail = db.get(models.ActivityDetail, activity.id)
    detail.samples = {"corrupted": True}
    db.commit()

    monkeypatch.setattr(FakeProvider, "download_recording", must_not_be_called)
    rebuilt, failed = details_service.rebuild_all(db)

    assert (rebuilt, failed) == (1, 0)
    assert db.get(models.ActivityDetail, activity.id).samples == original


def test_activity_from_unknown_source_has_no_details(db):
    athlete = make_athlete(db)
    add_activity(db, athlete.id)  # helper uses source="test", not a provider
    activity = db.scalars(select(models.Activity)).one()

    with pytest.raises(details_service.DetailsNotAvailable):
        details_service.get_activity_details(db, activity)


def test_deleting_athlete_deletes_raw_and_details(db):
    athlete = make_athlete(db)
    activity = first_fake_activity(db, athlete)
    details_service.get_activity_details(db, activity)
    assert db.scalar(select(func.count(models.ActivityRaw.activity_id))) == 1
    assert db.scalar(select(func.count(models.ActivityDetail.activity_id))) == 1

    db.delete(athlete)
    db.commit()

    assert db.scalar(select(func.count(models.ActivityRaw.activity_id))) == 0
    assert db.scalar(select(func.count(models.ActivityDetail.activity_id))) == 0


def test_activities_missing_details_finds_only_those_without(db):
    athlete = make_athlete(db)
    sync_athlete(db, athlete.id, FakeProvider(athlete.id), only_new=False)
    total = db.scalar(select(func.count(models.Activity.id)))

    missing = details_service.activities_missing_details(db, athlete.id, "fake")
    assert len(missing) == total  # nothing downloaded yet

    details_service.get_activity_details(db, missing[0])

    missing_after = details_service.activities_missing_details(db, athlete.id, "fake")
    assert len(missing_after) == total - 1
