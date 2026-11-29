"""Create Retail Operations supplier and purchase history tables.

Revision ID: ops_0001
Revises:
Create Date: 2026-11-29
"""

from typing import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "ops_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "suppliers",
        sa.Column("supplier_id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("supplier_code", sa.String(length=64), nullable=False),
        sa.Column("supplier_name", sa.String(length=200), nullable=False),
        sa.Column("usual_lead_time_days", sa.Integer(), nullable=False),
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
        sa.CheckConstraint(
            "length(trim(supplier_code)) > 0",
            name="ck_suppliers_code_nonempty",
        ),
        sa.CheckConstraint(
            "length(trim(supplier_name)) > 0",
            name="ck_suppliers_name_nonempty",
        ),
        sa.CheckConstraint(
            "usual_lead_time_days >= 0",
            name="ck_suppliers_lead_time_nonnegative",
        ),
        sa.PrimaryKeyConstraint("supplier_id"),
        sa.UniqueConstraint("supplier_code"),
    )
    op.create_index("ix_suppliers_supplier_name", "suppliers", ["supplier_name"])
    op.create_table(
        "purchases",
        sa.Column("purchase_id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("supplier_id", sa.BigInteger(), nullable=False),
        sa.Column("supplier_invoice_number", sa.String(length=120), nullable=False),
        sa.Column("received_on", sa.Date(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["supplier_id"],
            ["suppliers.supplier_id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("purchase_id"),
        sa.UniqueConstraint(
            "supplier_id",
            "supplier_invoice_number",
            name="uq_purchases_supplier_invoice",
        ),
    )
    op.create_index(
        "ix_purchases_supplier_received",
        "purchases",
        ["supplier_id", "received_on", "purchase_id"],
    )
    op.create_table(
        "purchase_items",
        sa.Column(
            "purchase_item_id",
            sa.BigInteger(),
            autoincrement=True,
            nullable=False,
        ),
        sa.Column("purchase_id", sa.BigInteger(), nullable=False),
        sa.Column("product_sku", sa.String(length=64), nullable=False),
        sa.Column("quantity", sa.Numeric(14, 3), nullable=False),
        sa.Column("unit_cost_lkr", sa.Numeric(14, 2), nullable=False),
        sa.CheckConstraint(
            "quantity > 0",
            name="ck_purchase_items_quantity_positive",
        ),
        sa.CheckConstraint(
            "unit_cost_lkr >= 0",
            name="ck_purchase_items_cost_nonnegative",
        ),
        sa.ForeignKeyConstraint(
            ["purchase_id"],
            ["purchases.purchase_id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("purchase_item_id"),
    )
    op.create_index(
        "ix_purchase_items_product_sku",
        "purchase_items",
        ["product_sku"],
    )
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
        "ix_operations_audit_entity",
        "audit_log",
        ["entity_type", "entity_id", "created_at"],
    )
    op.create_index(
        "ix_operations_audit_actor",
        "audit_log",
        ["actor_subject", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_operations_audit_actor", table_name="audit_log")
    op.drop_index("ix_operations_audit_entity", table_name="audit_log")
    op.drop_table("audit_log")
    op.drop_index("ix_purchase_items_product_sku", table_name="purchase_items")
    op.drop_table("purchase_items")
    op.drop_index("ix_purchases_supplier_received", table_name="purchases")
    op.drop_table("purchases")
    op.drop_index("ix_suppliers_supplier_name", table_name="suppliers")
    op.drop_table("suppliers")
