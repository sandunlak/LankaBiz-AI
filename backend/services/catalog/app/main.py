from fastapi import FastAPI

from shared.permission_context import PermissionContextConfig
from services.catalog.app.api.routes.catalog import router as catalog_router
from services.catalog.app.api.routes.health import router as health_router
from services.catalog.app.core.config import Settings, get_settings
from services.catalog.app.core.logging import configure_logging


def create_app(settings: Settings | None = None) -> FastAPI:
    app_settings = settings or get_settings()
    configure_logging(app_settings.log_level)

    application = FastAPI(
        title="LankaBiz AI Catalog Service",
        description="Catalog management API.",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )
    application.state.settings = app_settings
    application.state.permission_context = PermissionContextConfig(
        issuer=app_settings.permission_context_issuer,
        audience=app_settings.permission_context_audience,
        public_key_path=app_settings.permission_context_public_key_path,
    )
    application.include_router(health_router)
    application.include_router(catalog_router, prefix="/api/v1")
    return application


app = create_app()
