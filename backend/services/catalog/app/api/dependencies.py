from functools import lru_cache

from services.catalog.app.core.config import Settings, get_settings
from services.catalog.app.db.session import get_engine
from services.catalog.app.repositories.health import DatabaseHealthRepository
from services.catalog.app.services.health import HealthService


@lru_cache
def get_health_service() -> HealthService:
    settings: Settings = get_settings()
    return HealthService(
        database=DatabaseHealthRepository(get_engine(settings.database_url))
    )
