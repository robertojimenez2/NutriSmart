"""Rate limiting persistente para inicio de sesión.

Revision ID: 0005_limites_autenticacion
Revises: 0004_consentimientos
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0005_limites_autenticacion"
down_revision: Union[str, None] = "0004_consentimientos"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "limites_autenticacion",
        sa.Column("bucket_hash", sa.String(length=64), nullable=False),
        sa.Column("alcance", sa.String(length=32), nullable=False),
        sa.Column("intentos", sa.Integer(), nullable=False),
        sa.Column("ventana_iniciada_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("bloqueado_hasta", sa.DateTime(timezone=True), nullable=True),
        sa.Column("actualizado_en", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint(
            "bucket_hash", name=op.f("pk_limites_autenticacion")
        ),
    )
    op.create_index(
        "ix_limites_autenticacion_actualizado",
        "limites_autenticacion",
        ["actualizado_en"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_limites_autenticacion_actualizado",
        table_name="limites_autenticacion",
    )
    op.drop_table("limites_autenticacion")
