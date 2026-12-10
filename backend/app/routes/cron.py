"""Called by the host's cron service once a day (Vercel Cron), as a backup to catching up on open."""

import hmac

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..errors import AppError
from ..services.occurrences import run_scheduler

router = APIRouter(prefix="/api/cron", tags=["cron"])


@router.get("/daily")
def daily(request: Request, db: Session = Depends(get_db)):
    secret = get_settings().cron_secret
    sent = request.headers.get("authorization", "")
    if not secret or not hmac.compare_digest(sent, f"Bearer {secret}"):
        raise AppError(401, "Not allowed")
    return {"created": run_scheduler(db)}
