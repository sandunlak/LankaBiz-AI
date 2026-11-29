from fastapi import Request

from services.catalog.app.core.config import Settings
from services.catalog.app.db.session import get_engine
from services.catalog.app.repositories.health import DatabaseHealthRepository
from services.catalog.app.services.health import HealthService


def get_health_service(request: Request) -> HealthService:
    settings: Settings = request.app.state.settings
    return HealthService(
        database=DatabaseHealthRepository(get_engine(settings.database_url))
    )
