from datetime import date, timedelta
from pathlib import Path
from typing import Callable

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from services.catalog.app.core.config import Settings
from services.catalog.app.db.base import Base
from services.catalog.app.db.session import get_db_session
from services.catalog.app.main import create_app
from services.catalog.app.models import ServiceAuditLog
from shared.permission_context import PermissionContextConfig
from tests.conftest import http_request, install_sqlite_session_override


@pytest.fixture
def catalog_context(
    permission_keys: tuple[str, Path],
) -> tuple[object, sessionmaker[Session], object]:
    _, public_path = permission_keys
    app = create_app(
        Settings(
            permission_context_issuer="https://authorization.test",
            permission_context_public_key_path=public_path,
        )
    )
    engine, session_factory = install_sqlite_session_override(
        app,
        Base,
        get_db_session,
    )
    yield app, session_factory, engine
    app.dependency_overrides.clear()
    engine.dispose()


def test_catalog_requires_valid_permission_context(
    catalog_context: tuple[object, sessionmaker[Session], object],
    token_factory: Callable[..., str],
) -> None:
    app, _, _ = catalog_context
    no_token = http_request(app, "GET", "/api/v1/products")
    forbidden = http_request(
        app,
        "POST",
        "/api/v1/categories",
        token=token_factory(["catalog:read"]),
        json={"name": "Produce"},
    )
    bad_audience = http_request(
        app,
        "GET",
        "/api/v1/products",
        token=token_factory(["catalog:read"], audience="lankabiz-retail-operations"),
    )
    long_lived = http_request(
        app,
        "GET",
        "/api/v1/products",
        token=token_factory(["catalog:read"], lifetime_seconds=301),
    )

    assert no_token.status_code == 401
    assert forbidden.status_code == 403
    assert bad_audience.status_code == 401
    assert long_lived.status_code == 401


def test_catalog_fails_closed_when_permission_verification_is_unconfigured(
    catalog_context: tuple[object, sessionmaker[Session], object],
    token_factory: Callable[..., str],
) -> None:
    app, _, _ = catalog_context
    app.state.permission_context = PermissionContextConfig(
        issuer="https://authorization.test",
        audience="lankabiz-catalog",
        public_key_path=None,
    )

    response = http_request(
        app,
        "GET",
        "/api/v1/products",
        token=token_factory(["catalog:read"]),
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "Authorization is not configured."


def test_categories_can_be_renamed_without_creating_duplicates(
    catalog_context: tuple[object, sessionmaker[Session], object],
    token_factory: Callable[..., str],
) -> None:
    app, _, _ = catalog_context
    manager = token_factory(["catalog:read", "catalog:manage"])
    category = http_request(
        app,
        "POST",
        "/api/v1/categories",
        token=manager,
        json={"name": "Frozen"},
    ).json()
    existing = http_request(
        app,
        "POST",
        "/api/v1/categories",
        token=manager,
        json={"name": "Bakery"},
    ).json()
    renamed = http_request(
        app,
        "PATCH",
        f"/api/v1/categories/{category['category_id']}",
        token=manager,
        json={"name": "Chilled"},
    )
    duplicate = http_request(
        app,
        "PATCH",
        f"/api/v1/categories/{category['category_id']}",
        token=manager,
        json={"name": existing["name"]},
    )

    assert renamed.status_code == 200
    assert renamed.json()["name"] == "Chilled"
    assert duplicate.status_code == 409


def test_product_category_price_search_and_deactivation(
    catalog_context: tuple[object, sessionmaker[Session], object],
    token_factory: Callable[..., str],
) -> None:
    app, session_factory, _ = catalog_context
    manager = token_factory(["catalog:read", "catalog:manage"])
    category_response = http_request(
        app,
        "POST",
        "/api/v1/categories",
        token=manager,
        json={"name": " Pantry "},
    )
    category = category_response.json()
    product_response = http_request(
        app,
        "POST",
        "/api/v1/products",
        token=manager,
        json={
            "sku": "RICE001",
            "product_name": "Red Rice",
            "category_id": category["category_id"],
            "unit_code": "kg",
            "reorder_level": "4.000",
            "selling_price_lkr": "310.00",
            "cost_price_lkr": "250.00",
            "valid_from": date.today().isoformat(),
        },
    )
    product = product_response.json()
    next_price_response = http_request(
        app,
        "POST",
        f"/api/v1/products/{product['product_id']}/prices",
        token=manager,
        json={
            "selling_price_lkr": "325.00",
            "cost_price_lkr": "260.00",
            "valid_from": (date.today() + timedelta(days=1)).isoformat(),
        },
    )
    search_response = http_request(
        app,
        "GET",
        "/api/v1/products?search=rice",
        token=manager,
    )
    update_response = http_request(
        app,
        "PATCH",
        f"/api/v1/products/{product['product_id']}",
        token=manager,
        json={"is_active": False},
    )
    active_only_response = http_request(
        app,
        "GET",
        "/api/v1/products",
        token=manager,
    )
    inactive_response = http_request(
        app,
        "GET",
        "/api/v1/products?is_active=false",
        token=manager,
    )
    all_statuses_response = http_request(
        app,
        "GET",
        "/api/v1/products?include_inactive=true",
        token=manager,
    )

    assert category_response.status_code == 201
    assert isinstance(category["category_id"], str)
    assert product_response.status_code == 201
    assert isinstance(product["product_id"], str)
    assert isinstance(product["category"]["category_id"], str)
    assert product["category"]["name"] == "Pantry"
    assert product["selling_price_lkr"] == "310.00"
    assert next_price_response.status_code == 201
    assert isinstance(next_price_response.json()["product_id"], str)
    assert search_response.json()["total"] == 1
    assert update_response.json()["is_active"] is False
    assert active_only_response.json()["total"] == 0
    assert inactive_response.json()["total"] == 1
    assert all_statuses_response.json()["total"] == 1
    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(ServiceAuditLog)) == 4


def test_catalog_rejects_duplicates_invalid_values_and_missing_category(
    catalog_context: tuple[object, sessionmaker[Session], object],
    token_factory: Callable[..., str],
) -> None:
    app, _, _ = catalog_context
    manager = token_factory(["catalog:read", "catalog:manage"])
    category = http_request(
        app,
        "POST",
        "/api/v1/categories",
        token=manager,
        json={"name": "Dairy"},
    ).json()
    valid_payload = {
        "sku": "MILK001",
        "product_name": "Fresh Milk",
        "category_id": category["category_id"],
        "unit_code": "packet",
        "reorder_level": "2.000",
        "selling_price_lkr": "250.00",
        "cost_price_lkr": "210.00",
        "valid_from": date.today().isoformat(),
    }
    first = http_request(app, "POST", "/api/v1/products", token=manager, json=valid_payload)
    duplicate = http_request(app, "POST", "/api/v1/products", token=manager, json=valid_payload)
    negative_price = http_request(
        app,
        "POST",
        "/api/v1/products",
        token=manager,
        json={**valid_payload, "sku": "MILK002", "selling_price_lkr": "-1.00"},
    )
    missing_category = http_request(
        app,
        "POST",
        "/api/v1/products",
        token=manager,
        json={**valid_payload, "sku": "MILK003", "category_id": 9999},
    )

    assert first.status_code == 201
    assert duplicate.status_code == 409
    assert negative_price.status_code == 422
    assert missing_category.status_code == 404


def test_product_update_requires_fields_and_price_history_is_append_only(
    catalog_context: tuple[object, sessionmaker[Session], object],
    token_factory: Callable[..., str],
) -> None:
    app, _, _ = catalog_context
    manager = token_factory(["catalog:read", "catalog:manage"])
    category = http_request(
        app,
        "POST",
        "/api/v1/categories",
        token=manager,
        json={"name": "Bakery"},
    ).json()
    product = http_request(
        app,
        "POST",
        "/api/v1/products",
        token=manager,
        json={
            "sku": "BREAD001",
            "product_name": "Wholegrain Bread",
            "category_id": category["category_id"],
            "unit_code": "each",
            "reorder_level": "3.000",
            "selling_price_lkr": "180.00",
            "cost_price_lkr": "145.00",
            "valid_from": date.today().isoformat(),
        },
    ).json()
    empty_update = http_request(
        app,
        "PATCH",
        f"/api/v1/products/{product['product_id']}",
        token=manager,
        json={},
    )
    repeated_price = http_request(
        app,
        "POST",
        f"/api/v1/products/{product['product_id']}/prices",
        token=manager,
        json={
            "selling_price_lkr": "190.00",
            "cost_price_lkr": "150.00",
            "valid_from": date.today().isoformat(),
        },
    )
    history = http_request(
        app,
        "GET",
        f"/api/v1/products/{product['product_id']}/prices",
        token=manager,
    )

    assert empty_update.status_code == 422
    assert repeated_price.status_code == 409
    assert len(history.json()) == 1
