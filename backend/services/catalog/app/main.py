from fastapi import FastAPI

from services.catalog.app.api.routes.health import router as health_router
from services.catalog.app.core.config import Settings, get_settings
from services.catalog.app.core.logging import configure_logging


def create_app(settings: Settings | None = None) -> FastAPI:
    app_settings = settings or get_settings()
    configure_logging(app_settings.log_level)

    application = FastAPI(
        title="LankaBiz AI Catalog Service",
        description="Catalog service API foundation.",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )
    application.include_router(health_router)
    return application


app = create_app()
