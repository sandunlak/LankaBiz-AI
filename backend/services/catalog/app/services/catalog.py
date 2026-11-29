from typing import Any

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from services.catalog.app.models import Category, Product, ProductPrice
from services.catalog.app.repositories import catalog as repository
from services.catalog.app.schemas.catalog import (
    CategoryCreate,
    ProductCreate,
    ProductPriceCreate,
    ProductUpdate,
)
from shared.permission_context import Principal


def _commit_or_conflict(session: Session) -> None:
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        raise HTTPException(
            status_code=409,
            detail="The change conflicts with existing catalogue data.",
        ) from error


def _product_values(product: Product) -> dict[str, Any]:
    return {
        "sku": product.sku,
        "product_name": product.product_name,
        "category_id": product.category_id,
        "unit_code": product.unit_code,
        "reorder_level": str(product.reorder_level),
        "is_active": product.is_active,
    }


def create_category(
    session: Session,
    payload: CategoryCreate,
    principal: Principal,
    request_id: str | None,
) -> Category:
    category = Category(name=payload.name)
    session.add(category)
    try:
        session.flush()
    except IntegrityError as error:
        session.rollback()
        raise HTTPException(status_code=409, detail="Category name already exists.") from error

    repository.add_audit_record(
        session,
        actor_subject=principal.subject,
        action="category.created",
        entity_type="category",
        entity_id=str(category.category_id),
        before_values=None,
        after_values={"name": category.name},
        request_id=request_id,
    )
    _commit_or_conflict(session)
    return category


def update_category(
    session: Session,
    category_id: int,
    payload: CategoryCreate,
    principal: Principal,
    request_id: str | None,
) -> Category:
    category = repository.get_category(session, category_id)
    if category is None:
        raise HTTPException(status_code=404, detail="Category not found.")
    previous_name = category.name
    category.name = payload.name
    try:
        session.flush()
    except IntegrityError as error:
        session.rollback()
        raise HTTPException(status_code=409, detail="Category name already exists.") from error

    repository.add_audit_record(
        session,
        actor_subject=principal.subject,
        action="category.updated",
        entity_type="category",
        entity_id=str(category_id),
        before_values={"name": previous_name},
        after_values={"name": category.name},
        request_id=request_id,
    )
    _commit_or_conflict(session)
    return category


def create_product(
    session: Session,
    payload: ProductCreate,
    principal: Principal,
    request_id: str | None,
) -> Product:
    if repository.get_category(session, payload.category_id) is None:
        raise HTTPException(status_code=404, detail="Category not found.")

    product = Product(
        sku=payload.sku,
        product_name=payload.product_name,
        category_id=payload.category_id,
        unit_code=payload.unit_code,
        reorder_level=payload.reorder_level,
        is_active=payload.is_active,
    )
    session.add(product)
    try:
        session.flush()
    except IntegrityError as error:
        session.rollback()
        raise HTTPException(status_code=409, detail="Product SKU already exists.") from error

    price = ProductPrice(
        product_id=product.product_id,
        valid_from=payload.valid_from,
        selling_price_lkr=payload.selling_price_lkr,
        cost_price_lkr=payload.cost_price_lkr,
    )
    session.add(price)
    repository.add_audit_record(
        session,
        actor_subject=principal.subject,
        action="product.created",
        entity_type="product",
        entity_id=str(product.product_id),
        before_values=None,
        after_values={
            **_product_values(product),
            "selling_price_lkr": str(payload.selling_price_lkr),
            "cost_price_lkr": str(payload.cost_price_lkr),
            "price_valid_from": payload.valid_from.isoformat(),
        },
        request_id=request_id,
    )
    _commit_or_conflict(session)
    return product


def update_product(
    session: Session,
    product_id: int,
    payload: ProductUpdate,
    principal: Principal,
    request_id: str | None,
) -> Product:
    product = session.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found.")

    previous = _product_values(product)
    changes = payload.model_dump(exclude_unset=True)
    if "category_id" in changes and repository.get_category(session, changes["category_id"]) is None:
        raise HTTPException(status_code=404, detail="Category not found.")
    for field, value in changes.items():
        setattr(product, field, value)
    repository.add_audit_record(
        session,
        actor_subject=principal.subject,
        action="product.updated",
        entity_type="product",
        entity_id=str(product_id),
        before_values=previous,
        after_values=_product_values(product),
        request_id=request_id,
    )
    _commit_or_conflict(session)
    return product


def add_product_price(
    session: Session,
    product_id: int,
    payload: ProductPriceCreate,
    principal: Principal,
    request_id: str | None,
) -> ProductPrice:
    if session.get(Product, product_id) is None:
        raise HTTPException(status_code=404, detail="Product not found.")
    price = ProductPrice(
        product_id=product_id,
        valid_from=payload.valid_from,
        selling_price_lkr=payload.selling_price_lkr,
        cost_price_lkr=payload.cost_price_lkr,
    )
    session.add(price)
    repository.add_audit_record(
        session,
        actor_subject=principal.subject,
        action="product.price_added",
        entity_type="product",
        entity_id=str(product_id),
        before_values=None,
        after_values={
            "selling_price_lkr": str(payload.selling_price_lkr),
            "cost_price_lkr": str(payload.cost_price_lkr),
            "valid_from": payload.valid_from.isoformat(),
        },
        request_id=request_id,
    )
    _commit_or_conflict(session)
    return price
