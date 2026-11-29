from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from services.retail_operations.app.models import AuditLog, Purchase, PurchaseItem, Supplier


def list_suppliers(
    session: Session,
    *,
    search: str | None,
    is_active: bool | None,
    include_inactive: bool,
    limit: int,
    offset: int,
) -> tuple[list[Supplier], int]:
    filters = []
    if search:
        pattern = f"%{search}%"
        filters.append(
            Supplier.supplier_code.ilike(pattern)
            | Supplier.supplier_name.ilike(pattern)
        )
    if is_active is not None:
        filters.append(Supplier.is_active.is_(is_active))
    elif not include_inactive:
        filters.append(Supplier.is_active.is_(True))

    rows = list(
        session.scalars(
            select(Supplier)
            .where(*filters)
            .order_by(Supplier.supplier_name, Supplier.supplier_id)
            .limit(limit)
            .offset(offset)
        )
    )
    total = int(
        session.scalar(
            select(func.count()).select_from(Supplier).where(*filters)
        )
        or 0
    )
    return rows, total


def list_supplier_purchases(
    session: Session,
    supplier_id: int,
    *,
    limit: int,
    cursor: tuple[date, int] | None,
) -> tuple[list[Purchase], dict[int, list[PurchaseItem]], bool]:
    filters = [Purchase.supplier_id == supplier_id]
    if cursor:
        cursor_date, cursor_id = cursor
        filters.append(
            (Purchase.received_on < cursor_date)
            | (
                (Purchase.received_on == cursor_date)
                & (Purchase.purchase_id < cursor_id)
            )
        )

    fetched = list(
        session.scalars(
            select(Purchase)
            .where(*filters)
            .order_by(Purchase.received_on.desc(), Purchase.purchase_id.desc())
            .limit(limit + 1)
        )
    )
    has_more = len(fetched) > limit
    purchases = fetched[:limit]
    purchase_ids = [purchase.purchase_id for purchase in purchases]
    items_by_purchase: dict[int, list[PurchaseItem]] = {
        purchase_id: [] for purchase_id in purchase_ids
    }
    if purchase_ids:
        for item in session.scalars(
            select(PurchaseItem)
            .where(PurchaseItem.purchase_id.in_(purchase_ids))
            .order_by(PurchaseItem.purchase_item_id)
        ):
            items_by_purchase[item.purchase_id].append(item)

    return purchases, items_by_purchase, has_more


def list_supplier_products(session: Session, supplier_id: int) -> list:
    statement = (
        select(
            PurchaseItem.product_sku,
            func.count(func.distinct(Purchase.purchase_id)).label("purchase_count"),
            func.max(Purchase.received_on).label("last_received_on"),
            func.sum(PurchaseItem.quantity).label("total_quantity"),
        )
        .join(Purchase, Purchase.purchase_id == PurchaseItem.purchase_id)
        .where(Purchase.supplier_id == supplier_id)
        .group_by(PurchaseItem.product_sku)
        .order_by(PurchaseItem.product_sku)
    )
    return list(session.execute(statement).all())


def add_audit_record(
    session: Session,
    *,
    actor_subject: str,
    action: str,
    entity_type: str,
    entity_id: str,
    before_values: dict | None,
    after_values: dict | None,
    request_id: str | None,
) -> None:
    session.add(
        AuditLog(
            actor_subject=actor_subject,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            before_values=before_values,
            after_values=after_values,
            request_id=request_id,
        )
    )
