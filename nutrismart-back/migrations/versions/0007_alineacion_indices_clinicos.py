"""Alinea índices del catálogo y descendentes clínicos con los modelos.

Revision ID: 0007_alineacion_indices_clinicos
Revises: 0006_bitacora_inmutable
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0007_alineacion_indices_clinicos"
down_revision: Union[str, None] = "0006_bitacora_inmutable"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint("uq_analitos_clave", "analitos", type_="unique")


def downgrade() -> None:
    op.create_unique_constraint("uq_analitos_clave", "analitos", ["clave"])
