import logging

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from services.retail_operations.app.db.session import get_db_session

router = APIRouter(tags=["health"])
logger = logging.getLogger(__name__)


@router.get("/health/live")
def liveness() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/health/ready")
def readiness(session: Session = Depends(get_db_session)):
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError as error:
        logger.warning(
            "Retail Operations readiness database probe failed (%s)",
            type(error).__name__,
        )
        return JSONResponse(
            status_code=503,
            content={
                "status": "not_ready",
                "dependencies": {"postgresql": "unavailable"},
            },
        )
    return {"status": "ready", "dependencies": {"postgresql": "ok"}}
