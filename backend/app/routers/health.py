"""Health endpoints.

/api/live    liveness: the process is up. No database call, so the hosting
             platform's frequent probe neither wakes a sleeping database nor
             restarts the app because of a brief database hiccup.
/api/health  readiness: the process is up AND can reach the database.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db import get_db

router = APIRouter(tags=["health"])


@router.get("/live")
def live() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/health")
def health(db: Session = Depends(get_db)) -> dict[str, str]:
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        # 503 Service Unavailable: the API is running but a dependency is not.
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="database unreachable",
        )
    return {"status": "ok", "database": "ok"}
