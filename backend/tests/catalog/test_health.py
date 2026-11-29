import asyncio

import httpx
from sqlalchemy.exc import OperationalError

from services.catalog.app.api.dependencies import get_health_service
from services.catalog.app.main import app
from services.catalog.app.repositories.health import DatabaseHealthRepository


class StubHealthService:
    def __init__(self, database_available: bool) -> None:
        self._database_available = database_available

    def database_is_available(self) -> bool:
        return self._database_available


def get(path: str) -> httpx.Response:
    async def request() -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as client:
            return await client.get(path)

    return asyncio.run(request())


def test_liveness_is_independent_of_database() -> None:
    response = get("/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness_returns_dependency_status() -> None:
    app.dependency_overrides[get_health_service] = lambda: StubHealthService(True)
    try:
        response = get("/health/ready")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "dependencies": {"postgresql": "ok"},
    }


def test_readiness_returns_503_without_exposing_connection_details() -> None:
    app.dependency_overrides[get_health_service] = lambda: StubHealthService(False)
    try:
        response = get("/health/ready")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 503
    assert response.json() == {
        "status": "not_ready",
        "dependencies": {"postgresql": "unavailable"},
    }


def test_openapi_documentation_is_available() -> None:
    response = get("/openapi.json")

    assert response.status_code == 200
    assert response.json()["info"]["title"] == "LankaBiz AI Catalog Service"
    assert "/health/ready" in response.json()["paths"]


def test_database_probe_logs_failure_without_connection_details(
    caplog,
) -> None:
    class UnavailableEngine:
        def connect(self) -> None:
            raise OperationalError(
                "SELECT 1",
                {},
                Exception("password=private-value"),
            )

    repository = DatabaseHealthRepository(UnavailableEngine())

    assert repository.is_available() is False
    assert "OperationalError" in caplog.text
    assert "private-value" not in caplog.text
