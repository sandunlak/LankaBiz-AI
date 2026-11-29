from fastapi import FastAPI

from shared.permission_context import PermissionContextConfig
from services.retail_operations.app.api.routes.health import router as health_router
from services.retail_operations.app.api.routes.suppliers import router as suppliers_router
from services.retail_operations.app.core.config import Settings, get_settings
from services.retail_operations.app.core.logging import configure_logging


def create_app(settings: Settings | None = None) -> FastAPI:
    app_settings = settings or get_settings()
    configure_logging(app_settings.log_level)
    application = FastAPI(
        title="LankaBiz AI Retail Operations Service",
        description="Supplier management and purchase history API.",
        version="0.1.0",
    )
    application.state.settings = app_settings
    application.state.permission_context = PermissionContextConfig(
        issuer=app_settings.permission_context_issuer,
        audience=app_settings.permission_context_audience,
        public_key_path=app_settings.permission_context_public_key_path,
    )
    application.include_router(health_router)
    application.include_router(suppliers_router, prefix="/api/v1")
    return application


app = create_app()
