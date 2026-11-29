from datetime import date
from typing import Any

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from services.catalog.app.models import Category, Product, ProductPrice, ServiceAuditLog


def list_categories(session: Session) -> list[Category]:
    return list(session.scalars(select(Category).order_by(Category.name)))


def get_category(session: Session, category_id: int) -> Category | None:
    return session.get(Category, category_id)


def list_products(
    session: Session,
    *,
    search: str | None,
    category_id: int | None,
    is_active: bool | None,
    include_inactive: bool,
    limit: int,
    offset: int,
) -> tuple[list[tuple[Product, Category, ProductPrice | None]], int]:
    filters = []
    if search:
        pattern = f"%{search}%"
        filters.append(
            or_(
                Product.sku.ilike(pattern),
                Product.product_name.ilike(pattern),
            )
        )
    if category_id is not None:
        filters.append(Product.category_id == category_id)
    if is_active is not None:
        filters.append(Product.is_active.is_(is_active))
    elif not include_inactive:
        filters.append(Product.is_active.is_(True))

    price_date = (
        select(func.max(ProductPrice.valid_from))
        .where(
            ProductPrice.product_id == Product.product_id,
            ProductPrice.valid_from <= date.today(),
        )
        .correlate(Product)
        .scalar_subquery()
    )
    statement = (
        select(Product, Category, ProductPrice)
        .join(Category, Product.category_id == Category.category_id)
        .outerjoin(
            ProductPrice,
            and_(
                ProductPrice.product_id == Product.product_id,
                ProductPrice.valid_from == price_date,
            ),
        )
        .where(*filters)
        .order_by(Product.product_name, Product.product_id)
        .limit(limit)
        .offset(offset)
    )
    count_statement = (
        select(func.count())
        .select_from(Product)
        .where(*filters)
    )
    rows = list(session.execute(statement).all())
    return rows, int(session.scalar(count_statement) or 0)


def get_product(
    session: Session,
    product_id: int,
) -> tuple[Product, Category, ProductPrice | None] | None:
    price_date = (
        select(func.max(ProductPrice.valid_from))
        .where(
            ProductPrice.product_id == Product.product_id,
            ProductPrice.valid_from <= date.today(),
        )
        .correlate(Product)
        .scalar_subquery()
    )
    statement = (
        select(Product, Category, ProductPrice)
        .join(Category, Product.category_id == Category.category_id)
        .outerjoin(
            ProductPrice,
            and_(
                ProductPrice.product_id == Product.product_id,
                ProductPrice.valid_from == price_date,
            ),
        )
        .where(Product.product_id == product_id)
    )
    return session.execute(statement).one_or_none()


def list_product_prices(session: Session, product_id: int) -> list[ProductPrice]:
    return list(
        session.scalars(
            select(ProductPrice)
            .where(ProductPrice.product_id == product_id)
            .order_by(ProductPrice.valid_from.desc())
        )
    )


def add_audit_record(
    session: Session,
    *,
    actor_subject: str,
    action: str,
    entity_type: str,
    entity_id: str,
    before_values: dict[str, Any] | None,
    after_values: dict[str, Any] | None,
    request_id: str | None,
) -> None:
    session.add(
        ServiceAuditLog(
            actor_subject=actor_subject,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            before_values=before_values,
            after_values=after_values,
            request_id=request_id,
        )
    )
