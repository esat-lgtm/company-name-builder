"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-01-01

"""
from alembic import op
import sqlalchemy as sa


revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "packages",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("slug", sa.String(160), nullable=False, unique=True, index=True),
        sa.Column("company_name", sa.String(120), nullable=False),
        sa.Column("legal_suffix", sa.String(20), nullable=False, server_default="s.r.o."),
        sa.Column("domain_name", sa.String(160), nullable=False),
        sa.Column("domain_status", sa.String(20), nullable=False, server_default="unknown"),
        sa.Column("category", sa.String(80), nullable=True),
        sa.Column("target_industries", sa.JSON, nullable=False, server_default="[]"),
        sa.Column("style_tags", sa.JSON, nullable=False, server_default="[]"),
        sa.Column("short_description", sa.Text, nullable=True),
        sa.Column("business_case", sa.Text, nullable=True),
        sa.Column("slogan", sa.String(240), nullable=True),
        sa.Column("brand_story", sa.Text, nullable=True),
        sa.Column("ideal_for", sa.Text, nullable=True),
        sa.Column("included_assets", sa.JSON, nullable=False, server_default="[]"),
        sa.Column("price", sa.Numeric(10, 2), nullable=False, server_default="0"),
        sa.Column("minimum_price", sa.Numeric(10, 2), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="draft"),
        sa.Column("legal_disclaimer", sa.Text, nullable=True),
        sa.Column("risk_level", sa.String(20), nullable=False, server_default="unknown"),
        sa.Column("risk_notes", sa.JSON, nullable=False, server_default="[]"),
        sa.Column("color_palette", sa.JSON, nullable=False, server_default="[]"),
        sa.Column("font_recommendation", sa.String(120), nullable=True),
        sa.Column("logo_prompt", sa.Text, nullable=True),
        sa.Column("seo_title", sa.String(180), nullable=True),
        sa.Column("meta_description", sa.String(320), nullable=True),
        sa.Column("score", sa.Integer, nullable=True),
        sa.Column("recommended_price", sa.Numeric(10, 2), nullable=True),
        sa.Column("recommended_action", sa.String(60), nullable=True),
        sa.Column("pdf_path", sa.String(240), nullable=True),
        sa.Column("pdf_locked", sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_packages_company_name", "packages", ["company_name"])
    op.create_index("ix_packages_domain_name", "packages", ["domain_name"])
    op.create_index("ix_packages_category", "packages", ["category"])
    op.create_index("ix_packages_status", "packages", ["status"])

    op.create_table(
        "leads",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("package_id", sa.Integer, sa.ForeignKey("packages.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("email", sa.String(160), nullable=False),
        sa.Column("phone", sa.String(40), nullable=True),
        sa.Column("company", sa.String(160), nullable=True),
        sa.Column("message", sa.Text, nullable=True),
        sa.Column("offer_amount", sa.Numeric(10, 2), nullable=True),
        sa.Column("gdpr_consent", sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column("status", sa.String(20), nullable=False, server_default="new"),
        sa.Column("archived", sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column("ip_address", sa.String(60), nullable=True),
        sa.Column("user_agent", sa.String(320), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_leads_package_id", "leads", ["package_id"])
    op.create_index("ix_leads_email", "leads", ["email"])
    op.create_index("ix_leads_status", "leads", ["status"])

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("action", sa.String(60), nullable=False),
        sa.Column("entity_type", sa.String(40), nullable=False),
        sa.Column("entity_id", sa.Integer, nullable=True),
        sa.Column("actor", sa.String(80), nullable=True),
        sa.Column("meta", sa.JSON, nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_audit_action", "audit_logs", ["action"])
    op.create_index("ix_audit_entity", "audit_logs", ["entity_type", "entity_id"])
    op.create_index("ix_audit_created_at", "audit_logs", ["created_at"])


def downgrade() -> None:
    op.drop_table("audit_logs")
    op.drop_table("leads")
    op.drop_table("packages")
