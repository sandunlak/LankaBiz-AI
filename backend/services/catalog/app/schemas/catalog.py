from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

NonEmptyName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=200),
]
Sku = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=64),
]
Money = Annotated[Decimal, Field(ge=0, max_digits=14, decimal_places=2)]
Quantity = Annotated[Decimal, Field(ge=0, max_digits=14, decimal_places=3)]


class CategoryCreate(BaseModel):
    name: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=120),
    ]


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, coerce_numbers_to_str=True)

    category_id: str
    name: str
    created_at: datetime
    updated_at: datetime


class ProductCreate(BaseModel):
    sku: Sku
    product_name: NonEmptyName
    category_id: int = Field(gt=0)
    unit_code: Literal["kg", "packet", "each"]
    reorder_level: Quantity
    is_active: bool = True
    selling_price_lkr: Money
    cost_price_lkr: Money
    valid_from: date = Field(default_factory=date.today)


class ProductUpdate(BaseModel):
    product_name: NonEmptyName | None = None
    category_id: int | None = Field(default=None, gt=0)
    unit_code: Literal["kg", "packet", "each"] | None = None
    reorder_level: Quantity | None = None
    is_active: bool | None = None

    @model_validator(mode="before")
    @classmethod
    def reject_empty_or_null_updates(cls, value: object) -> object:
        if isinstance(value, dict):
            if not value:
                raise ValueError("At least one product field must be provided.")
            if any(field_value is None for field_value in value.values()):
                raise ValueError("Product update fields cannot be null.")
        return value


class ProductPriceCreate(BaseModel):
    selling_price_lkr: Money
    cost_price_lkr: Money
    valid_from: date


class ProductPriceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, coerce_numbers_to_str=True)

    product_id: str
    valid_from: date
    selling_price_lkr: Decimal
    cost_price_lkr: Decimal


class ProductOut(BaseModel):
    model_config = ConfigDict(coerce_numbers_to_str=True)

    product_id: str
    sku: str
    product_name: str
    category: CategoryOut
    unit_code: str
    reorder_level: Decimal
    is_active: bool
    selling_price_lkr: Decimal | None
    cost_price_lkr: Decimal | None
    price_valid_from: date | None
    created_at: datetime
    updated_at: datetime


class ProductPage(BaseModel):
    items: list[ProductOut]
    total: int
    limit: int
    offset: int
