"""HTTP endpoint that starts a download of activities."""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import schemas
from ..database import get_db
from ..providers import DEFAULT_PROVIDER, ProviderError, get_provider
from ..services import sync as sync_service
from .athletes import get_athlete_or_404

router = APIRouter(tags=["sync"])


# POST, not GET: this action CHANGES data (it adds rows to the database).
# GET must never change anything.
# `mode` and `provider` are not in the path, so FastAPI treats them as
# query parameters:  POST /athletes/1/sync?mode=new&provider=fake
# Literal[...] makes FastAPI reject any other value with a 422.
@router.post("/athletes/{athlete_id}/sync", response_model=schemas.SyncResult)
def sync_athlete(
    athlete_id: int,
    mode: Literal["all", "new"] = "new",
    provider: str = DEFAULT_PROVIDER,
    db: Session = Depends(get_db),
):
    """Download activities of one athlete from a provider."""
    get_athlete_or_404(athlete_id, db)

    try:
        source = get_provider(provider, athlete_id)
    except ValueError as e:
        # Unknown provider name: the client asked for something invalid.
        raise HTTPException(status_code=400, detail=str(e))

    try:
        return sync_service.sync_athlete(db, athlete_id, source, only_new=(mode == "new"))
    except ProviderError as e:
        # 502 Bad Gateway: OUR server is fine, the server behind it failed.
        raise HTTPException(status_code=502, detail=str(e))
