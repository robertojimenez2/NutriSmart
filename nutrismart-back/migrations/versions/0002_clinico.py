"""Antropometría y laboratorios clínicos (RF14, RF15).

Revision ID: 0002_clinico
Revises: 0001_identidad
Create Date: 2026-10-29
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002_clinico"
down_revision: Union[str, None] = "0001_identidad"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "analitos",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("clave", sa.String(length=50), nullable=False),
        sa.Column("nombre", sa.String(length=120), nullable=False),
        sa.Column("unidad", sa.String(length=20), nullable=False),
        sa.Column("plausible_min", sa.Numeric(12, 4), nullable=True),
        sa.Column("plausible_max", sa.Numeric(12, 4), nullable=True),
        sa.Column("ref_min", sa.Numeric(12, 4), nullable=True),
        sa.Column("ref_max", sa.Numeric(12, 4), nullable=True),
        sa.Column("rangos_referencia", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("activo", sa.Boolean(), nullable=False),
        sa.Column(
            "creado_en", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.Column(
            "actualizado_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_analitos")),
        sa.UniqueConstraint("clave", name=op.f("uq_analitos_clave")),
    )
    op.create_index(op.f("ix_analitos_clave"), "analitos", ["clave"], unique=True)

    op.create_table(
        "laboratorios",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("paciente_id", sa.Uuid(), nullable=False),
        sa.Column("fecha", sa.Date(), nullable=False),
        sa.Column("notas", sa.Text(), nullable=True),
        sa.Column("registrado_por", sa.Uuid(), nullable=True),
        sa.Column("eliminado_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "creado_en", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.Column(
            "actualizado_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["paciente_id"],
            ["pacientes.id"],
            name=op.f("fk_laboratorios_paciente_id_pacientes"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["registrado_por"],
            ["usuarios.id"],
            name=op.f("fk_laboratorios_registrado_por_usuarios"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_laboratorios")),
    )
    op.create_index(
        op.f("ix_laboratorios_paciente_id"), "laboratorios", ["paciente_id"], unique=False
    )
    op.create_index(
        "ix_laboratorios_paciente_fecha",
        "laboratorios",
        ["paciente_id", sa.text("fecha DESC")],
        unique=False,
    )

    op.create_table(
        "resultados_laboratorio",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("laboratorio_id", sa.Uuid(), nullable=False),
        sa.Column("analito_id", sa.Uuid(), nullable=False),
        sa.Column("valor", sa.Numeric(12, 3), nullable=False),
        sa.Column("unidad_snapshot", sa.String(length=20), nullable=False),
        sa.ForeignKeyConstraint(
            ["laboratorio_id"],
            ["laboratorios.id"],
            name=op.f("fk_resultados_laboratorio_laboratorio_id_laboratorios"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["analito_id"],
            ["analitos.id"],
            name=op.f("fk_resultados_laboratorio_analito_id_analitos"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_resultados_laboratorio")),
        sa.UniqueConstraint(
            "laboratorio_id", "analito_id", name="resultado_laboratorio_analito"
        ),
    )
    op.create_index(
        "ix_resultados_analito_laboratorio",
        "resultados_laboratorio",
        ["analito_id", "laboratorio_id"],
        unique=False,
    )

    op.create_table(
        "antropometria",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("paciente_id", sa.Uuid(), nullable=False),
        sa.Column("fecha", sa.Date(), nullable=False),
        sa.Column("peso_kg", sa.Numeric(6, 2), nullable=False),
        sa.Column("talla_cm", sa.Numeric(6, 2), nullable=False),
        sa.Column("cintura_cm", sa.Numeric(6, 2), nullable=True),
        sa.Column("grasa_pct", sa.Numeric(5, 2), nullable=True),
        sa.Column("extra", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("registrado_por", sa.Uuid(), nullable=True),
        sa.Column("eliminado_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "creado_en", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.Column(
            "actualizado_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("peso_kg > 0", name="peso_positivo"),
        sa.CheckConstraint("talla_cm > 0", name="talla_positiva"),
        sa.CheckConstraint("cintura_cm IS NULL OR cintura_cm > 0", name="cintura_positiva"),
        sa.CheckConstraint(
            "grasa_pct IS NULL OR (grasa_pct >= 0 AND grasa_pct <= 100)", name="grasa_en_rango"
        ),
        sa.ForeignKeyConstraint(
            ["paciente_id"],
            ["pacientes.id"],
            name=op.f("fk_antropometria_paciente_id_pacientes"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["registrado_por"],
            ["usuarios.id"],
            name=op.f("fk_antropometria_registrado_por_usuarios"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_antropometria")),
    )
    op.create_index(
        op.f("ix_antropometria_paciente_id"), "antropometria", ["paciente_id"], unique=False
    )
    op.create_index(
        "ix_antropometria_paciente_fecha",
        "antropometria",
        ["paciente_id", sa.text("fecha DESC")],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_antropometria_paciente_fecha", table_name="antropometria"
    )
    op.drop_index(
        op.f("ix_antropometria_paciente_id"), table_name="antropometria"
    )
    op.drop_table("antropometria")
    op.drop_index(
        "ix_resultados_analito_laboratorio", table_name="resultados_laboratorio"
    )
    op.drop_table("resultados_laboratorio")
    op.drop_index(
        "ix_laboratorios_paciente_fecha", table_name="laboratorios"
    )
    op.drop_index(
        op.f("ix_laboratorios_paciente_id"), table_name="laboratorios"
    )
    op.drop_table("laboratorios")
    op.drop_index(op.f("ix_analitos_clave"), table_name="analitos")
    op.drop_table("analitos")
