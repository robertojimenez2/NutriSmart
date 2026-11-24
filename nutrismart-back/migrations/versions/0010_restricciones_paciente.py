"""Restricciones nutrimentales configurables por paciente.

Revision ID: 0010_restricciones_paciente
Revises: 0009_comidas_guardadas
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0010_restricciones_paciente"
down_revision: Union[str, None] = "0009_comidas_guardadas"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "restricciones_paciente",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("paciente_id", sa.Uuid(), nullable=False),
        sa.Column("nutrimento", sa.String(length=40), nullable=False),
        sa.Column("minimo", sa.Float(), nullable=True),
        sa.Column("maximo", sa.Float(), nullable=True),
        sa.Column(
            "estricta",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column("nota", sa.Text(), nullable=True),
        sa.Column(
            "creado_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "actualizado_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "minimo IS NOT NULL OR maximo IS NOT NULL",
            name="al_menos_un_limite",
        ),
        sa.CheckConstraint(
            "minimo IS NULL OR minimo >= 0",
            name="minimo_no_negativo",
        ),
        sa.CheckConstraint(
            "maximo IS NULL OR maximo >= 0",
            name="maximo_no_negativo",
        ),
        sa.CheckConstraint(
            "minimo IS NULL OR maximo IS NULL OR minimo <= maximo",
            name="rango_valido",
        ),
        sa.ForeignKeyConstraint(
            ["paciente_id"],
            ["pacientes.id"],
            name=op.f("fk_restricciones_paciente_paciente_id_pacientes"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_restricciones_paciente")),
        sa.UniqueConstraint(
            "paciente_id",
            "nutrimento",
            name="restriccion_paciente_nutrimento_unico",
        ),
    )
    op.create_index(
        op.f("ix_restricciones_paciente_paciente_id"),
        "restricciones_paciente",
        ["paciente_id"],
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_restricciones_paciente_paciente_id"),
        table_name="restricciones_paciente",
    )
    op.drop_table("restricciones_paciente")
