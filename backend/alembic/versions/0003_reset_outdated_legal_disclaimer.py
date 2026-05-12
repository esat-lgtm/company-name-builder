"""reset outdated legal_disclaimer values

Older seed runs stored a `legal_disclaimer` string on every package. The
current copy is stricter (talks about *predbežné posúdenie*, mentions the
Obchodný register, and clarifies we are *not* a legal/registration
service) and lives in code as the single source of truth. Wherever a
package still carries the old, weaker text we NULL it out so the
application's fallback takes over (LEGAL_NOTE in pdf_generator.py /
LEGAL_NOTE_LONG in public-site/lib/copy.ts).

Idempotent: re-running matches nothing on a clean DB.

Revision ID: 0003
Revises: 0002
Create Date: 2026-03-01
"""
from alembic import op
from sqlalchemy import text


revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


# Substrings that identify an outdated disclaimer. If ANY of these appears
# inside packages.legal_disclaimer, the row is considered outdated.
OUTDATED_MARKERS = [
    "nie právnu garanciu zápisu spoločnosti",
    "Dostupnosť obchodného mena je potrebné finálne overiť",
]


def upgrade() -> None:
    bind = op.get_bind()
    like = "ILIKE" if bind.dialect.name == "postgresql" else "LIKE"
    for marker in OUTDATED_MARKERS:
        stmt = text(
            f"UPDATE packages SET legal_disclaimer = NULL "
            f"WHERE legal_disclaimer {like} :m"
        ).bindparams(m=f"%{marker}%")
        bind.execute(stmt)


def downgrade() -> None:
    # Intentionally a no-op: we cannot reconstruct the previous per-row text.
    pass
