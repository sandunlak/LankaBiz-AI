from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from sqlalchemy.orm import Session

from services.catalog.app.db.session import get_db_session
from services.catalog.app.models import Product
from services.catalog.app.repositories import catalog as repository
from services.catalog.app.schemas.catalog import (
    CategoryCreate,
    CategoryOut,
    ProductCreate,
    ProductOut,
    ProductPage,
    ProductPriceCreate,
    ProductPriceOut,
    ProductUpdate,
)
from services.catalog.app.services import catalog as service
from shared.permission_context import Principal, require_permission

router = APIRouter(tags=["catalog"])
ReadCatalog = Annotated[Principal, Depends(require_permission("catalog:read"))]
ManageCatalog = Annotated[Principal, Depends(require_permission("catalog:manage"))]
DatabaseSession = Annotated[Session, Depends(get_db_session)]


def _product_out(row: tuple) -> ProductOut:
    product, category, price = row
    return ProductOut(
        product_id=product.product_id,
        sku=product.sku,
        product_name=product.product_name,
        category=CategoryOut.model_validate(category),
        unit_code=product.unit_code,
        reorder_level=product.reorder_level,
        is_active=product.is_active,
        selling_price_lkr=price.selling_price_lkr if price else None,
        cost_price_lkr=price.cost_price_lkr if price else None,
        price_valid_from=price.valid_from if price else None,
        created_at=product.created_at,
        updated_at=product.updated_at,
    )


@router.get("/categories", response_model=list[CategoryOut])
def get_categories(
    _principal: ReadCatalog,
    session: DatabaseSession,
) -> list[CategoryOut]:
    return [CategoryOut.model_validate(row) for row in repository.list_categories(session)]


@router.post(
    "/categories",
    response_model=CategoryOut,
    status_code=status.HTTP_201_CREATED,
)
def post_category(
    payload: CategoryCreate,
    principal: ManageCatalog,
    session: DatabaseSession,
    request_id: Annotated[str | None, Header(alias="X-Request-ID")] = None,
) -> CategoryOut:
    category = service.create_category(session, payload, principal, request_id)
    return CategoryOut.model_validate(category)


@router.patch("/categories/{category_id}", response_model=CategoryOut)
def patch_category(
    category_id: int,
    payload: CategoryCreate,
    principal: ManageCatalog,
    session: DatabaseSession,
    request_id: Annotated[str | None, Header(alias="X-Request-ID")] = None,
) -> CategoryOut:
    category = service.update_category(
        session,
        category_id,
        payload,
        principal,
        request_id,
    )
    return CategoryOut.model_validate(category)


@router.get("/products", response_model=ProductPage)
def get_products(
    _principal: ReadCatalog,
    session: DatabaseSession,
    search: Annotated[str | None, Query(max_length=100)] = None,
    category_id: Annotated[int | None, Query(gt=0)] = None,
    is_active: bool | None = None,
    include_inactive: bool = False,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ProductPage:
    rows, total = repository.list_products(
        session,
        search=search.strip() if search and search.strip() else None,
        category_id=category_id,
        is_active=is_active,
        include_inactive=include_inactive,
        limit=limit,
        offset=offset,
    )
    return ProductPage(
        items=[_product_out(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/products",
    response_model=ProductOut,
    status_code=status.HTTP_201_CREATED,
)
def post_product(
    payload: ProductCreate,
    principal: ManageCatalog,
    session: DatabaseSession,
    request_id: Annotated[str | None, Header(alias="X-Request-ID")] = None,
) -> ProductOut:
    product = service.create_product(session, payload, principal, request_id)
    row = repository.get_product(session, product.product_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Product not found.")
    return _product_out(row)


@router.get("/products/{product_id}", response_model=ProductOut)
def get_product(
    product_id: int,
    _principal: ReadCatalog,
    session: DatabaseSession,
) -> ProductOut:
    row = repository.get_product(session, product_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Product not found.")
    return _product_out(row)


@router.patch("/products/{product_id}", response_model=ProductOut)
def patch_product(
    product_id: int,
    payload: ProductUpdate,
    principal: ManageCatalog,
    session: DatabaseSession,
    request_id: Annotated[str | None, Header(alias="X-Request-ID")] = None,
) -> ProductOut:
    product = service.update_product(
        session,
        product_id,
        payload,
        principal,
        request_id,
    )
    row = repository.get_product(session, product.product_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Product not found.")
    return _product_out(row)


@router.get("/products/{product_id}/prices", response_model=list[ProductPriceOut])
def get_product_prices(
    product_id: int,
    _principal: ReadCatalog,
    session: DatabaseSession,
) -> list[ProductPriceOut]:
    if session.get(Product, product_id) is None:
        raise HTTPException(status_code=404, detail="Product not found.")
    return [
        ProductPriceOut.model_validate(row)
        for row in repository.list_product_prices(session, product_id)
    ]


@router.post(
    "/products/{product_id}/prices",
    response_model=ProductPriceOut,
    status_code=status.HTTP_201_CREATED,
)
def post_product_price(
    product_id: int,
    payload: ProductPriceCreate,
    principal: ManageCatalog,
    session: DatabaseSession,
    request_id: Annotated[str | None, Header(alias="X-Request-ID")] = None,
) -> ProductPriceOut:
    price = service.add_product_price(
        session,
        product_id,
        payload,
        principal,
        request_id,
    )
    return ProductPriceOut.model_validate(price)
