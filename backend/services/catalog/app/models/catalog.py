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
    func,
    true,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from services.catalog.app.db.base import Base

JSON_DOCUMENT = JSON().with_variant(JSONB, "postgresql")
IDENTITY = BigInteger().with_variant(Integer, "sqlite")


class Category(Base):
    __tablename__ = "categories"
    __table_args__ = (
        CheckConstraint("length(trim(name)) > 0", name="ck_categories_name_nonempty"),
    )

    category_id: Mapped[int] = mapped_column(IDENTITY, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    products: Mapped[list["Product"]] = relationship(back_populates="category")


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("length(trim(sku)) > 0", name="ck_products_sku_nonempty"),
        CheckConstraint(
            "length(trim(product_name)) > 0",
            name="ck_products_name_nonempty",
        ),
        CheckConstraint("unit_code IN ('kg', 'packet', 'each')", name="ck_products_unit"),
        CheckConstraint("reorder_level >= 0", name="ck_products_reorder_level"),
        Index("ix_products_category_id", "category_id"),
        Index("ix_products_product_name", "product_name"),
    )

    product_id: Mapped[int] = mapped_column(IDENTITY, primary_key=True, autoincrement=True)
    sku: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    product_name: Mapped[str] = mapped_column(String(200), nullable=False)
    category_id: Mapped[int] = mapped_column(
        IDENTITY, ForeignKey("categories.category_id", ondelete="RESTRICT"), nullable=False
    )
    unit_code: Mapped[str] = mapped_column(String(16), nullable=False)
    reorder_level: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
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

    category: Mapped[Category] = relationship(back_populates="products")
    prices: Mapped[list["ProductPrice"]] = relationship(back_populates="product")


class ProductPrice(Base):
    __tablename__ = "product_prices"
    __table_args__ = (
        CheckConstraint("selling_price_lkr >= 0", name="ck_product_prices_selling_nonnegative"),
        CheckConstraint("cost_price_lkr >= 0", name="ck_product_prices_cost_nonnegative"),
        Index("ix_product_prices_valid_from", "valid_from"),
    )

    product_id: Mapped[int] = mapped_column(
        IDENTITY,
        ForeignKey("products.product_id", ondelete="RESTRICT"),
        primary_key=True,
    )
    valid_from: Mapped[date] = mapped_column(Date, primary_key=True)
    selling_price_lkr: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    cost_price_lkr: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)

    product: Mapped[Product] = relationship(back_populates="prices")


class ServiceAuditLog(Base):
    __tablename__ = "audit_log"
    __table_args__ = (
        Index("ix_catalog_audit_entity", "entity_type", "entity_id", "created_at"),
        Index("ix_catalog_audit_actor", "actor_subject", "created_at"),
    )

    audit_id: Mapped[int] = mapped_column(IDENTITY, primary_key=True, autoincrement=True)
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
