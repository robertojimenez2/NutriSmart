"""Menús cíclicos con patrón de días.

Revision ID: 0011_menus_ciclicos
Revises: 0010_restricciones_paciente

PostgreSQL no permite quitar un valor de un ENUM dentro de una transacción;
por eso el downgrade conserva ``ciclico`` en ``tipo_menu``. La restricción
sí se revierte de forma simétrica.
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0011_menus_ciclicos"
down_revision: Union[str, None] = "0010_restricciones_paciente"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TYPE tipo_menu ADD VALUE IF NOT EXISTS 'ciclico'")
    op.create_check_constraint(
        "ciclo_dias_en_rango",
        "menus",
        "ciclo_dias IS NULL OR (ciclo_dias >= 1 AND ciclo_dias <= 28)",
    )


def downgrade() -> None:
    op.drop_constraint("ciclo_dias_en_rango", "menus", type_="check")
