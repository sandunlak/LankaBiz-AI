from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from services.catalog.app.api.dependencies import get_health_service
from services.catalog.app.schemas.health import (
    HealthResponse,
    ReadinessResponse,
)
from services.catalog.app.services.health import HealthService

router = APIRouter(tags=["health"])


@router.get("/health/live", response_model=HealthResponse)
def liveness() -> HealthResponse:
    return HealthResponse(status="ok")


@router.get("/health/ready", response_model=ReadinessResponse)
def readiness(
    health_service: HealthService = Depends(get_health_service),
) -> ReadinessResponse | JSONResponse:
    if not health_service.database_is_available():
        response = ReadinessResponse(
            status="not_ready",
            dependencies={"postgresql": "unavailable"},
        )
        return JSONResponse(
            status_code=503,
            content=response.model_dump(),
        )

    return ReadinessResponse(
        status="ready",
        dependencies={"postgresql": "ok"},
    )
