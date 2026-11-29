from datetime import date
from pathlib import Path
from typing import Callable

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from services.retail_operations.app.core.config import Settings
from services.retail_operations.app.db.base import Base
from services.retail_operations.app.db.session import get_db_session
from services.retail_operations.app.main import create_app
from services.retail_operations.app.models import AuditLog, Purchase, PurchaseItem
from tests.conftest import http_request, install_sqlite_session_override


@pytest.fixture
def operations_context(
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


def test_supplier_create_search_update_and_duplicates(
    operations_context: tuple[object, sessionmaker[Session], object],
    token_factory: Callable[..., str],
) -> None:
    app, session_factory, _ = operations_context
    manager = token_factory(
        ["suppliers:read", "suppliers:manage"],
        audience="lankabiz-retail-operations",
    )
    created = http_request(
        app,
        "POST",
        "/api/v1/suppliers",
        token=manager,
        json={
            "supplier_code": "SUP-TEST-1",
            "supplier_name": "Test Wholesale",
            "usual_lead_time_days": 4,
        },
    )
    supplier = created.json()
    assert isinstance(supplier["supplier_id"], str)
    duplicate = http_request(
        app,
        "POST",
        "/api/v1/suppliers",
        token=manager,
        json={
            "supplier_code": "SUP-TEST-1",
            "supplier_name": "Another Name",
            "usual_lead_time_days": 2,
        },
    )
    search = http_request(
        app,
        "GET",
        "/api/v1/suppliers?search=wholesale",
        token=manager,
    )
    updated = http_request(
        app,
        "PATCH",
        f"/api/v1/suppliers/{supplier['supplier_id']}",
        token=manager,
        json={"usual_lead_time_days": 7, "is_active": False},
    )
    active = http_request(app, "GET", "/api/v1/suppliers", token=manager)
    inactive = http_request(
        app,
        "GET",
        "/api/v1/suppliers?is_active=false",
        token=manager,
    )

    assert created.status_code == 201
    assert duplicate.status_code == 409
    assert search.json()["total"] == 1
    assert updated.json()["usual_lead_time_days"] == 7
    assert active.json()["total"] == 0
    assert inactive.json()["total"] == 1
    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(AuditLog)) == 2


def test_supplier_purchase_history_and_products_are_derived_from_receipts(
    operations_context: tuple[object, sessionmaker[Session], object],
    token_factory: Callable[..., str],
) -> None:
    app, session_factory, _ = operations_context
    manager = token_factory(
        ["suppliers:read", "suppliers:manage", "purchases:read"],
        audience="lankabiz-retail-operations",
    )
    supplier_response = http_request(
        app,
        "POST",
        "/api/v1/suppliers",
        token=manager,
        json={
            "supplier_code": "SUP-HISTORY",
            "supplier_name": "History Test Supplier",
            "usual_lead_time_days": 5,
        },
    )
    supplier_id = int(supplier_response.json()["supplier_id"])

    with session_factory() as session:
        purchase = Purchase(
            supplier_id=supplier_id,
            supplier_invoice_number="INV-TEST-1",
            received_on=date(2026, 5, 1),
        )
        session.add(purchase)
        session.flush()
        session.add_all(
            [
                PurchaseItem(
                    purchase_id=purchase.purchase_id,
                    product_sku="RICE001",
                    quantity="12.000",
                    unit_cost_lkr="250.00",
                ),
                PurchaseItem(
                    purchase_id=purchase.purchase_id,
                    product_sku="TEA001",
                    quantity="4.000",
                    unit_cost_lkr="400.00",
                ),
            ]
        )
        older_purchase = Purchase(
            supplier_id=supplier_id,
            supplier_invoice_number="INV-TEST-OLD",
            received_on=date(2026, 4, 30),
        )
        session.add(older_purchase)
        session.flush()
        session.add(
            PurchaseItem(
                purchase_id=older_purchase.purchase_id,
                product_sku="OIL001",
                quantity="3.000",
                unit_cost_lkr="500.00",
            )
        )
        session.commit()

    history = http_request(
        app,
        "GET",
        f"/api/v1/suppliers/{supplier_id}/purchases?limit=1",
        token=manager,
    )
    older_history = http_request(
        app,
        "GET",
        f"/api/v1/suppliers/{supplier_id}/purchases?limit=1&cursor={history.json()['next_cursor']}",
        token=manager,
    )
    invalid_cursor = http_request(
        app,
        "GET",
        f"/api/v1/suppliers/{supplier_id}/purchases?cursor=not-valid",
        token=manager,
    )
    products = http_request(
        app,
        "GET",
        f"/api/v1/suppliers/{supplier_id}/products",
        token=manager,
    )

    assert history.status_code == 200
    assert history.json()["next_cursor"]
    assert isinstance(history.json()["items"][0]["purchase_id"], str)
    assert {row["product_sku"] for row in history.json()["items"][0]["items"]} == {
        "RICE001",
        "TEA001",
    }
    assert older_history.json()["items"][0]["supplier_invoice_number"] == "INV-TEST-OLD"
    assert older_history.json()["next_cursor"] is None
    assert invalid_cursor.status_code == 422
    assert {row["product_sku"] for row in products.json()} == {
        "RICE001",
        "TEA001",
        "OIL001",
    }
    assert all(row["purchase_count"] == 1 for row in products.json())


def test_supplier_routes_enforce_separate_read_permissions(
    operations_context: tuple[object, sessionmaker[Session], object],
    token_factory: Callable[..., str],
) -> None:
    app, _, _ = operations_context
    read_supplier = token_factory(
        ["suppliers:read"],
        audience="lankabiz-retail-operations",
    )
    create = http_request(
        app,
        "POST",
        "/api/v1/suppliers",
        token=read_supplier,
        json={
            "supplier_code": "SUP-READONLY",
            "supplier_name": "Read Only Supplier",
            "usual_lead_time_days": 2,
        },
    )
    listed = http_request(
        app,
        "GET",
        "/api/v1/suppliers",
        token=read_supplier,
    )

    assert create.status_code == 403
    assert listed.status_code == 200
    assert listed.json()["total"] == 0
