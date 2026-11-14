"""HTTP endpoints that start a download and report its progress."""
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import schemas
from ..database import get_db, get_session_factory
from ..providers import DEFAULT_PROVIDER, get_provider
from ..services import download as download_service
from .athletes import get_athlete_or_404

router = APIRouter(tags=["sync"])


# status_code=202 "Accepted": we received the order and started working,
# but the work is NOT finished. The client asks later how it is going.
@router.post(
    "/athletes/{athlete_id}/sync",
    response_model=schemas.SyncStatus,
    status_code=202,
)
def start_sync(
    athlete_id: int,
    background_tasks: BackgroundTasks,
    mode: Literal["all", "new"] = "new",
    provider: str = DEFAULT_PROVIDER,
    db: Session = Depends(get_db),
    session_factory=Depends(get_session_factory),
):
    """Start downloading activities and their recordings in the background."""
    get_athlete_or_404(athlete_id, db)

    # Validate everything we CAN validate before starting.
    try:
        source = get_provider(provider, athlete_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    try:
        status = download_service.begin(athlete_id)
    except download_service.AlreadyRunning:
        # 409 Conflict: the request is fine, but clashes with the current state.
        raise HTTPException(
            status_code=409, detail="A download is already running for this athlete."
        )

    # BackgroundTasks runs this function AFTER the response has been sent,
    # so the browser gets its answer immediately.
    background_tasks.add_task(
        download_service.run_in_background,
        session_factory,
        athlete_id,
        source,
        mode == "new",
        status,
    )
    return download_service.get_status(athlete_id)


@router.get("/athletes/{athlete_id}/sync/status", response_model=schemas.SyncStatus)
def sync_status(athlete_id: int, db: Session = Depends(get_db)):
    """Progress of the athlete's download (the frontend polls this)."""
    get_athlete_or_404(athlete_id, db)
    return download_service.get_status(athlete_id)
