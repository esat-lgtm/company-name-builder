"""add indexes, unique domain and JSONB types

Revision ID: 0002
Revises: 0001
Create Date: 2026-02-01

"""
from alembic import op
import sqlalchemy as sa


revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


JSON_COLUMNS = [
    ("packages", "target_industries"),
    ("packages", "style_tags"),
    ("packages", "included_assets"),
    ("packages", "risk_notes"),
    ("packages", "color_palette"),
    ("audit_logs", "meta"),
]


def upgrade() -> None:
    bind = op.get_bind()
    dialect = bind.dialect.name

    # 1) Normalise existing domain names so the unique constraint can succeed.
    op.execute("UPDATE packages SET domain_name = lower(trim(domain_name))")

    # 2) Unique constraint on domain_name.
    op.create_unique_constraint("uq_packages_domain_name", "packages", ["domain_name"])

    # 3) Indexes that production queries need.
    op.create_index("ix_packages_score", "packages", ["score"])
    op.create_index("ix_packages_price", "packages", ["price"])
    op.create_index("ix_packages_status_score", "packages", ["status", sa.text("score DESC")])
    op.create_index("ix_leads_created_at", "leads", ["created_at"])
    op.create_index("ix_leads_pkg_ip_created", "leads", ["package_id", "ip_address", "created_at"])
    op.create_index("ix_leads_email_created", "leads", ["email", "created_at"])

    # 4) Convert JSON → JSONB on Postgres so we can add GIN indexes later
    #    without another migration.
    if dialect == "postgresql":
        for table, column in JSON_COLUMNS:
            op.execute(
                f'ALTER TABLE {table} ALTER COLUMN {column} TYPE JSONB '
                f'USING {column}::jsonb'
            )


def downgrade() -> None:
    bind = op.get_bind()
    dialect = bind.dialect.name

    if dialect == "postgresql":
        for table, column in JSON_COLUMNS:
            op.execute(
                f'ALTER TABLE {table} ALTER COLUMN {column} TYPE JSON '
                f'USING {column}::json'
            )

    op.drop_index("ix_leads_email_created", table_name="leads")
    op.drop_index("ix_leads_pkg_ip_created", table_name="leads")
    op.drop_index("ix_leads_created_at", table_name="leads")
    op.drop_index("ix_packages_status_score", table_name="packages")
    op.drop_index("ix_packages_price", table_name="packages")
    op.drop_index("ix_packages_score", table_name="packages")
    op.drop_constraint("uq_packages_domain_name", "packages", type_="unique")
