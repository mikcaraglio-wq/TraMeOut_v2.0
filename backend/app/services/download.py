"""Background download: the activity list first, then the recording of
every activity that doesn't have one yet.

Two ideas to keep in mind:
  - run_download() does the real work and takes everything it needs as
    arguments, so tests can call it directly and synchronously.
  - The progress of each athlete's download lives in a dictionary in
    memory. If the server restarts the progress is lost, but nothing else
    is: the data is in the database, and starting again simply continues
    with what is still missing.
"""
import logging
import threading
import time
from dataclasses import asdict, dataclass
from typing import Callable

from sqlalchemy.orm import Session

from ..providers import ActivityProvider, ProviderError, RateLimitError
from . import details as details_service
from .sync import sync_athlete

logger = logging.getLogger(__name__)


@dataclass
class DownloadStatus:
    """Progress of one athlete's download, as shown to the user."""
    state: str = "idle"   # "idle" | "running" | "done" | "failed"
    phase: str = ""       # "summaries" | "details"
    added: int = 0        # new activities found in the list
    total: int = 0        # activities whose recording we must download
    done: int = 0         # recordings downloaded so far
    failed: int = 0       # recordings that failed (retried next time)
    message: str = ""     # explanation: error, or "stopped early"...


class AlreadyRunning(Exception):
    """A download for this athlete is already in progress."""


_statuses: dict[int, DownloadStatus] = {}
# Two requests could arrive at the same moment, in different threads.
# The lock makes "check, then register" one indivisible step.
_lock = threading.Lock()


def get_status(athlete_id: int) -> dict:
    """Current progress as a plain dictionary (a COPY, safe to return)."""
    return asdict(_statuses.get(athlete_id, DownloadStatus()))


def begin(athlete_id: int) -> DownloadStatus:
    """Register a new running download. Called by the router BEFORE the
    background work starts, so the answer already says "running" and a
    second click is refused."""
    with _lock:
        current = _statuses.get(athlete_id)
        if current is not None and current.state == "running":
            raise AlreadyRunning()
        status = DownloadStatus(state="running", phase="summaries")
        _statuses[athlete_id] = status
        return status


def run_in_background(
    session_factory: Callable[[], Session],
    athlete_id: int,
    provider: ActivityProvider,
    only_new: bool,
    status: DownloadStatus,
) -> None:
    """Entry point of the background task: opens its OWN database session,
    runs the download, and always closes the session."""
    db = session_factory()
    try:
        run_download(db, athlete_id, provider, only_new, status)
    finally:
        db.close()


def run_download(
    db: Session,
    athlete_id: int,
    provider: ActivityProvider,
    only_new: bool,
    status: DownloadStatus,
) -> None:
    """The real work. It never raises: whatever happens, `status` ends as
    "done" or "failed", so the user never sees a download stuck on
    "running" forever."""
    try:
        # Phase 1: the activity list (one request, fast).
        status.phase = "summaries"
        status.added = sync_athlete(db, athlete_id, provider, only_new)["added"]

        # Phase 2: recordings of EVERY activity still missing one. This
        # includes activities from earlier, interrupted downloads, which
        # is what makes the whole process resumable.
        status.phase = "details"
        todo = details_service.activities_missing_details(db, athlete_id, provider.name)
        status.total = len(todo)

        for activity in todo:
            try:
                details_service.get_activity_details(db, activity, provider)
                status.done += 1
            except RateLimitError as e:
                # Continuing would only produce more errors (and may get the
                # account blocked for longer): stop here. The remaining
                # activities are picked up by the next download.
                remaining = status.total - status.done - status.failed
                status.message = (
                    f"Stopped early: {e} {remaining} activities still need "
                    "their details. Run the download again later."
                )
                break
            except ProviderError as e:
                # One bad activity must not stop the others.
                db.rollback()
                status.failed += 1
                logger.warning("Details of activity %s failed: %s", activity.external_id, e)

            time.sleep(provider.detail_pause_s)  # be gentle with the source

        status.state = "done"

    except ProviderError as e:
        # Typically the first phase: "not connected to Garmin", wrong login...
        status.state = "failed"
        status.message = str(e)
    except Exception as e:
        # A bug of ours. Log the traceback and report it, instead of
        # letting the background thread die silently.
        logger.exception("Unexpected error in the background download")
        status.state = "failed"
        status.message = f"Unexpected error: {e}"
