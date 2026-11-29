from typing import Any

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from services.retail_operations.app.models import Supplier
from services.retail_operations.app.repositories import suppliers as repository
from services.retail_operations.app.schemas.supplier import SupplierCreate, SupplierUpdate
from shared.permission_context import Principal


def _supplier_values(supplier: Supplier) -> dict[str, Any]:
    return {
        "supplier_code": supplier.supplier_code,
        "supplier_name": supplier.supplier_name,
        "usual_lead_time_days": supplier.usual_lead_time_days,
        "is_active": supplier.is_active,
    }


def _commit_or_conflict(session: Session) -> None:
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        raise HTTPException(
            status_code=409,
            detail="The change conflicts with existing supplier data.",
        ) from error


def create_supplier(
    session: Session,
    payload: SupplierCreate,
    principal: Principal,
    request_id: str | None,
) -> Supplier:
    supplier = Supplier(**payload.model_dump())
    session.add(supplier)
    try:
        session.flush()
    except IntegrityError as error:
        session.rollback()
        raise HTTPException(
            status_code=409,
            detail="Supplier code already exists.",
        ) from error

    repository.add_audit_record(
        session,
        actor_subject=principal.subject,
        action="supplier.created",
        entity_type="supplier",
        entity_id=str(supplier.supplier_id),
        before_values=None,
        after_values=_supplier_values(supplier),
        request_id=request_id,
    )
    _commit_or_conflict(session)
    return supplier


def update_supplier(
    session: Session,
    supplier_id: int,
    payload: SupplierUpdate,
    principal: Principal,
    request_id: str | None,
) -> Supplier:
    supplier = session.get(Supplier, supplier_id)
    if supplier is None:
        raise HTTPException(status_code=404, detail="Supplier not found.")

    before = _supplier_values(supplier)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(supplier, field, value)
    repository.add_audit_record(
        session,
        actor_subject=principal.subject,
        action="supplier.updated",
        entity_type="supplier",
        entity_id=str(supplier_id),
        before_values=before,
        after_values=_supplier_values(supplier),
        request_id=request_id,
    )
    _commit_or_conflict(session)
    return supplier
