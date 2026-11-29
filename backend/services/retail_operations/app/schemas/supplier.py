from datetime import date, datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

SupplierCode = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=64),
]
SupplierName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=200),
]


class SupplierCreate(BaseModel):
    supplier_code: SupplierCode
    supplier_name: SupplierName
    usual_lead_time_days: int = Field(ge=0, le=3650)
    is_active: bool = True


class SupplierUpdate(BaseModel):
    supplier_name: SupplierName | None = None
    usual_lead_time_days: int | None = Field(default=None, ge=0, le=3650)
    is_active: bool | None = None

    @model_validator(mode="before")
    @classmethod
    def reject_empty_or_null_updates(cls, value: object) -> object:
        if isinstance(value, dict):
            if not value:
                raise ValueError("At least one supplier field must be provided.")
            if any(field_value is None for field_value in value.values()):
                raise ValueError("Supplier update fields cannot be null.")
        return value


class SupplierOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, coerce_numbers_to_str=True)

    supplier_id: str
    supplier_code: str
    supplier_name: str
    usual_lead_time_days: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


class SupplierPage(BaseModel):
    items: list[SupplierOut]
    total: int
    limit: int
    offset: int


class PurchaseItemOut(BaseModel):
    product_sku: str
    quantity: Decimal
    unit_cost_lkr: Decimal


class PurchaseOut(BaseModel):
    model_config = ConfigDict(coerce_numbers_to_str=True)

    purchase_id: str
    supplier_invoice_number: str
    received_on: date
    items: list[PurchaseItemOut]


class PurchaseHistoryPage(BaseModel):
    items: list[PurchaseOut]
    next_cursor: str | None


class SupplierProductOut(BaseModel):
    product_sku: str
    purchase_count: int
    last_received_on: date
    total_quantity: Decimal
