"""Create Catalog product management tables.

Revision ID: catalog_0001
Revises:
Create Date: 2026-11-29
"""

from typing import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "catalog_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "categories",
        sa.Column("category_id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("length(trim(name)) > 0", name="ck_categories_name_nonempty"),
        sa.PrimaryKeyConstraint("category_id"),
        sa.UniqueConstraint("name"),
    )
    op.create_table(
        "products",
        sa.Column("product_id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("sku", sa.String(length=64), nullable=False),
        sa.Column("product_name", sa.String(length=200), nullable=False),
        sa.Column("category_id", sa.BigInteger(), nullable=False),
        sa.Column("unit_code", sa.String(length=16), nullable=False),
        sa.Column("reorder_level", sa.Numeric(14, 3), nullable=False),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.true(),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("length(trim(sku)) > 0", name="ck_products_sku_nonempty"),
        sa.CheckConstraint(
            "length(trim(product_name)) > 0",
            name="ck_products_name_nonempty",
        ),
        sa.CheckConstraint("unit_code IN ('kg', 'packet', 'each')", name="ck_products_unit"),
        sa.CheckConstraint("reorder_level >= 0", name="ck_products_reorder_level"),
        sa.ForeignKeyConstraint(
            ["category_id"],
            ["categories.category_id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("product_id"),
        sa.UniqueConstraint("sku"),
    )
    op.create_index("ix_products_category_id", "products", ["category_id"])
    op.create_index("ix_products_product_name", "products", ["product_name"])
    op.create_table(
        "product_prices",
        sa.Column("product_id", sa.BigInteger(), nullable=False),
        sa.Column("valid_from", sa.Date(), nullable=False),
        sa.Column("selling_price_lkr", sa.Numeric(14, 2), nullable=False),
        sa.Column("cost_price_lkr", sa.Numeric(14, 2), nullable=False),
        sa.CheckConstraint(
            "selling_price_lkr >= 0",
            name="ck_product_prices_selling_nonnegative",
        ),
        sa.CheckConstraint(
            "cost_price_lkr >= 0",
            name="ck_product_prices_cost_nonnegative",
        ),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["products.product_id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("product_id", "valid_from"),
    )
    op.create_index("ix_product_prices_valid_from", "product_prices", ["valid_from"])
    op.create_table(
        "audit_log",
        sa.Column("audit_id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("actor_subject", sa.String(length=255), nullable=False),
        sa.Column("action", sa.String(length=80), nullable=False),
        sa.Column("entity_type", sa.String(length=80), nullable=False),
        sa.Column("entity_id", sa.String(length=120), nullable=False),
        sa.Column("before_values", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("after_values", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("request_id", sa.String(length=64), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("audit_id"),
    )
    op.create_index(
        "ix_catalog_audit_entity",
        "audit_log",
        ["entity_type", "entity_id", "created_at"],
    )
    op.create_index(
        "ix_catalog_audit_actor",
        "audit_log",
        ["actor_subject", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_catalog_audit_actor", table_name="audit_log")
    op.drop_index("ix_catalog_audit_entity", table_name="audit_log")
    op.drop_table("audit_log")
    op.drop_index("ix_product_prices_valid_from", table_name="product_prices")
    op.drop_table("product_prices")
    op.drop_index("ix_products_product_name", table_name="products")
    op.drop_index("ix_products_category_id", table_name="products")
    op.drop_table("products")
    op.drop_table("categories")
