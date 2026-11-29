import base64
import binascii
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from sqlalchemy.orm import Session

from services.retail_operations.app.db.session import get_db_session
from services.retail_operations.app.models import Purchase, Supplier
from services.retail_operations.app.repositories import suppliers as repository
from services.retail_operations.app.schemas.supplier import (
    PurchaseHistoryPage,
    PurchaseItemOut,
    PurchaseOut,
    SupplierCreate,
    SupplierOut,
    SupplierPage,
    SupplierProductOut,
    SupplierUpdate,
)
from services.retail_operations.app.services import suppliers as service
from shared.permission_context import Principal, require_permission

router = APIRouter(tags=["suppliers"])
ReadSuppliers = Annotated[Principal, Depends(require_permission("suppliers:read"))]
ManageSuppliers = Annotated[Principal, Depends(require_permission("suppliers:manage"))]
ReadPurchases = Annotated[Principal, Depends(require_permission("purchases:read"))]
DatabaseSession = Annotated[Session, Depends(get_db_session)]


def _require_supplier(session: Session, supplier_id: int) -> Supplier:
    supplier = session.get(Supplier, supplier_id)
    if supplier is None:
        raise HTTPException(status_code=404, detail="Supplier not found.")
    return supplier


def _encode_purchase_cursor(purchase: Purchase) -> str:
    value = f"{purchase.received_on.isoformat()}:{purchase.purchase_id}".encode("ascii")
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def _decode_purchase_cursor(cursor: str) -> tuple[date, int]:
    try:
        padding = "=" * (-len(cursor) % 4)
        decoded = base64.b64decode(
            cursor + padding,
            altchars=b"-_",
            validate=True,
        ).decode("ascii")
        date_value, purchase_id_value = decoded.split(":", maxsplit=1)
        received_on = date.fromisoformat(date_value)
        purchase_id = int(purchase_id_value)
        if received_on.isoformat() != date_value or purchase_id < 1:
            raise ValueError
    except (ValueError, UnicodeDecodeError, binascii.Error) as error:
        raise HTTPException(
            status_code=422,
            detail="Invalid purchase-history cursor.",
        ) from error
    return received_on, purchase_id


@router.get("/suppliers", response_model=SupplierPage)
def get_suppliers(
    _principal: ReadSuppliers,
    session: DatabaseSession,
    search: Annotated[str | None, Query(max_length=100)] = None,
    is_active: bool | None = None,
    include_inactive: bool = False,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> SupplierPage:
    rows, total = repository.list_suppliers(
        session,
        search=search.strip() if search and search.strip() else None,
        is_active=is_active,
        include_inactive=include_inactive,
        limit=limit,
        offset=offset,
    )
    return SupplierPage(items=[SupplierOut.model_validate(row) for row in rows], total=total, limit=limit, offset=offset)


@router.post(
    "/suppliers",
    response_model=SupplierOut,
    status_code=status.HTTP_201_CREATED,
)
def post_supplier(
    payload: SupplierCreate,
    principal: ManageSuppliers,
    session: DatabaseSession,
    request_id: Annotated[str | None, Header(alias="X-Request-ID")] = None,
) -> SupplierOut:
    supplier = service.create_supplier(session, payload, principal, request_id)
    return SupplierOut.model_validate(supplier)


@router.get("/suppliers/{supplier_id}", response_model=SupplierOut)
def get_supplier(
    supplier_id: int,
    _principal: ReadSuppliers,
    session: DatabaseSession,
) -> SupplierOut:
    return SupplierOut.model_validate(_require_supplier(session, supplier_id))


@router.patch("/suppliers/{supplier_id}", response_model=SupplierOut)
def patch_supplier(
    supplier_id: int,
    payload: SupplierUpdate,
    principal: ManageSuppliers,
    session: DatabaseSession,
    request_id: Annotated[str | None, Header(alias="X-Request-ID")] = None,
) -> SupplierOut:
    supplier = service.update_supplier(
        session,
        supplier_id,
        payload,
        principal,
        request_id,
    )
    return SupplierOut.model_validate(supplier)


@router.get(
    "/suppliers/{supplier_id}/purchases",
    response_model=PurchaseHistoryPage,
)
def get_supplier_purchases(
    supplier_id: int,
    _principal: ReadPurchases,
    session: DatabaseSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    cursor: Annotated[str | None, Query(min_length=1, max_length=128)] = None,
) -> PurchaseHistoryPage:
    _require_supplier(session, supplier_id)
    purchases, grouped_items, has_more = repository.list_supplier_purchases(
        session,
        supplier_id,
        limit=limit,
        cursor=_decode_purchase_cursor(cursor) if cursor else None,
    )
    return PurchaseHistoryPage(
        items=[
            PurchaseOut(
                purchase_id=purchase.purchase_id,
                supplier_invoice_number=purchase.supplier_invoice_number,
                received_on=purchase.received_on,
                items=[
                    PurchaseItemOut(
                        product_sku=item.product_sku,
                        quantity=item.quantity,
                        unit_cost_lkr=item.unit_cost_lkr,
                    )
                    for item in grouped_items[purchase.purchase_id]
                ],
            )
            for purchase in purchases
        ],
        next_cursor=_encode_purchase_cursor(purchases[-1]) if has_more else None,
    )


@router.get(
    "/suppliers/{supplier_id}/products",
    response_model=list[SupplierProductOut],
)
def get_supplier_products(
    supplier_id: int,
    _principal: ReadPurchases,
    session: DatabaseSession,
) -> list[SupplierProductOut]:
    _require_supplier(session, supplier_id)
    return [
        SupplierProductOut(
            product_sku=row.product_sku,
            purchase_count=row.purchase_count,
            last_received_on=row.last_received_on,
            total_quantity=row.total_quantity,
        )
        for row in repository.list_supplier_products(session, supplier_id)
    ]
