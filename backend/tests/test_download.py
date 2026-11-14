"""Tests of the background download logic (called directly, no HTTP)."""
import pytest
from sqlalchemy import func, select

from app import models
from app.providers.base import ProviderError, RateLimitError
from app.providers.fake import FakeProvider
from app.services import download
from app.services.download import DownloadStatus, run_download
from tests.helpers import make_athlete


def count(db, model):
    return db.scalar(select(func.count()).select_from(model))


def run(db, athlete, provider):
    """Run a download and return its final status."""
    status = DownloadStatus(state="running")
    run_download(db, athlete.id, provider, only_new=False, status=status)
    return status


def test_download_gets_activities_and_all_recordings(db):
    athlete = make_athlete(db)
    status = run(db, athlete, FakeProvider(athlete.id))

    assert status.state == "done"
    assert status.added > 0
    assert status.total == status.done == status.added
    assert count(db, models.ActivityDetail) == count(db, models.Activity)
    assert count(db, models.ActivityRaw) == count(db, models.Activity)


def test_second_download_has_nothing_to_do(db):
    athlete = make_athlete(db)
    run(db, athlete, FakeProvider(athlete.id))

    status = run(db, athlete, FakeProvider(athlete.id))

    assert status.added == 0
    assert status.total == 0  # no activity is missing its recording


class LimitedProvider(FakeProvider):
    """Behaves like Garmin hitting its rate limit after a few requests."""

    def __init__(self, athlete_id, allowed):
        super().__init__(athlete_id)
        self.allowed = allowed
        self.calls = 0

    def download_recording(self, external_id, duration_s):
        if self.calls >= self.allowed:
            raise RateLimitError("Too many requests.")
        self.calls += 1
        return super().download_recording(external_id, duration_s)


def test_rate_limit_stops_cleanly_and_next_run_resumes(db):
    athlete = make_athlete(db)

    first = run(db, athlete, LimitedProvider(athlete.id, allowed=3))
    assert first.state == "done"
    assert first.done == 3
    assert "Stopped early" in first.message
    assert count(db, models.ActivityDetail) == 3

    # A later run, no longer limited, finishes ONLY what is missing.
    second = run(db, athlete, FakeProvider(athlete.id))
    assert second.total == first.total - 3
    assert second.done == second.total
    assert count(db, models.ActivityDetail) == count(db, models.Activity)


class OneBadActivityProvider(FakeProvider):
    """Fails for ONE activity only."""

    bad_id = None

    def download_recording(self, external_id, duration_s):
        if external_id == self.bad_id:
            raise ProviderError("corrupt recording")
        return super().download_recording(external_id, duration_s)


def test_one_failing_activity_does_not_stop_the_others(db):
    athlete = make_athlete(db)
    provider = OneBadActivityProvider(athlete.id)
    provider.bad_id = next(iter(provider.fetch_activities())).external_id

    status = run(db, athlete, provider)

    assert status.state == "done"
    assert status.failed == 1
    assert status.done == status.total - 1


class DownProvider(FakeProvider):
    def fetch_activities(self, since=None):
        raise ProviderError("Service unavailable")


def test_failure_in_the_first_phase_marks_the_download_failed(db):
    athlete = make_athlete(db)
    status = run(db, athlete, DownProvider(athlete.id))

    assert status.state == "failed"
    assert status.message == "Service unavailable"


def test_second_download_for_same_athlete_is_refused_while_running():
    download.begin(1)
    with pytest.raises(download.AlreadyRunning):
        download.begin(1)
    download.begin(2)  # another athlete is independent
