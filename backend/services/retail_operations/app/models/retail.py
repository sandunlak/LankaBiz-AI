from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    Numeric,
    String,
    UniqueConstraint,
    func,
    true,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from services.retail_operations.app.db.base import Base

JSON_DOCUMENT = JSON().with_variant(JSONB, "postgresql")
IDENTITY = BigInteger().with_variant(Integer, "sqlite")


class Supplier(Base):
    __tablename__ = "suppliers"
    __table_args__ = (
        CheckConstraint(
            "length(trim(supplier_code)) > 0",
            name="ck_suppliers_code_nonempty",
        ),
        CheckConstraint(
            "length(trim(supplier_name)) > 0",
            name="ck_suppliers_name_nonempty",
        ),
        CheckConstraint(
            "usual_lead_time_days >= 0",
            name="ck_suppliers_lead_time_nonnegative",
        ),
        Index("ix_suppliers_supplier_name", "supplier_name"),
    )

    supplier_id: Mapped[int] = mapped_column(
        IDENTITY,
        primary_key=True,
        autoincrement=True,
    )
    supplier_code: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    supplier_name: Mapped[str] = mapped_column(String(200), nullable=False)
    usual_lead_time_days: Mapped[int] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=true(),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    purchases: Mapped[list["Purchase"]] = relationship(back_populates="supplier")


class Purchase(Base):
    __tablename__ = "purchases"
    __table_args__ = (
        UniqueConstraint(
            "supplier_id",
            "supplier_invoice_number",
            name="uq_purchases_supplier_invoice",
        ),
        Index(
            "ix_purchases_supplier_received",
            "supplier_id",
            "received_on",
            "purchase_id",
        ),
    )

    purchase_id: Mapped[int] = mapped_column(
        IDENTITY,
        primary_key=True,
        autoincrement=True,
    )
    supplier_id: Mapped[int] = mapped_column(
        IDENTITY,
        ForeignKey("suppliers.supplier_id", ondelete="RESTRICT"),
        nullable=False,
    )
    supplier_invoice_number: Mapped[str] = mapped_column(String(120), nullable=False)
    received_on: Mapped[date] = mapped_column(Date, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    supplier: Mapped[Supplier] = relationship(back_populates="purchases")
    items: Mapped[list["PurchaseItem"]] = relationship(
        back_populates="purchase",
        cascade="all, delete-orphan",
    )


class PurchaseItem(Base):
    __tablename__ = "purchase_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_purchase_items_quantity_positive"),
        CheckConstraint("unit_cost_lkr >= 0", name="ck_purchase_items_cost_nonnegative"),
        Index("ix_purchase_items_product_sku", "product_sku"),
    )

    purchase_item_id: Mapped[int] = mapped_column(
        IDENTITY,
        primary_key=True,
        autoincrement=True,
    )
    purchase_id: Mapped[int] = mapped_column(
        IDENTITY,
        ForeignKey("purchases.purchase_id", ondelete="CASCADE"),
        nullable=False,
    )
    product_sku: Mapped[str] = mapped_column(String(64), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    unit_cost_lkr: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)

    purchase: Mapped[Purchase] = relationship(back_populates="items")


class AuditLog(Base):
    __tablename__ = "audit_log"
    __table_args__ = (
        Index("ix_operations_audit_entity", "entity_type", "entity_id", "created_at"),
        Index("ix_operations_audit_actor", "actor_subject", "created_at"),
    )

    audit_id: Mapped[int] = mapped_column(
        IDENTITY,
        primary_key=True,
        autoincrement=True,
    )
    actor_subject: Mapped[str] = mapped_column(String(255), nullable=False)
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(120), nullable=False)
    before_values: Mapped[dict | None] = mapped_column(JSON_DOCUMENT)
    after_values: Mapped[dict | None] = mapped_column(JSON_DOCUMENT)
    request_id: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
