"""Menús y asignaciones con snapshots inmutables.

Revision ID: 0003_menus
Revises: 0002_clinico
Create Date: 2026-10-29
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0003_menus"
down_revision: Union[str, None] = "0002_clinico"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

tipo_menu = postgresql.ENUM(
    "diario", "semanal", name="tipo_menu", create_type=False
)
estado_menu = postgresql.ENUM(
    "borrador", "calculado", "archivado", name="estado_menu", create_type=False
)


def upgrade() -> None:
    bind = op.get_bind()
    tipo_menu.create(bind, checkfirst=True)
    estado_menu.create(bind, checkfirst=True)

    op.create_table(
        "menus",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("nutriologo_id", sa.Uuid(), nullable=False),
        sa.Column("nombre", sa.String(length=160), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=True),
        sa.Column("tipo", tipo_menu, nullable=False),
        sa.Column(
            "estado",
            estado_menu,
            server_default="borrador",
            nullable=False,
        ),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.Column("estructura", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("schema_version", sa.Integer(), server_default="1", nullable=False),
        sa.Column("totales", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("calculado_version", sa.Integer(), nullable=True),
        sa.Column(
            "ajustes_manuales",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column("ciclo_dias", sa.Integer(), nullable=True),
        sa.Column("fecha_inicio", sa.Date(), nullable=True),
        sa.Column("eliminado_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "creado_en", sa.DateTime(timezone=True), server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "actualizado_en", sa.DateTime(timezone=True), server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("version > 0", name="version_positiva"),
        sa.CheckConstraint("schema_version > 0", name="schema_version_positiva"),
        sa.ForeignKeyConstraint(
            ["nutriologo_id"],
            ["nutriologos.id"],
            name=op.f("fk_menus_nutriologo_id_nutriologos"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_menus")),
    )
    op.create_index(op.f("ix_menus_nutriologo_id"), "menus", ["nutriologo_id"])
    op.create_index(op.f("ix_menus_estado"), "menus", ["estado"])

    op.create_table(
        "asignaciones_menu",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("menu_id", sa.Uuid(), nullable=False),
        sa.Column("paciente_id", sa.Uuid(), nullable=False),
        sa.Column("asignado_por", sa.Uuid(), nullable=False),
        sa.Column("fecha_inicio", sa.Date(), nullable=False),
        sa.Column("fecha_fin", sa.Date(), nullable=True),
        sa.Column("snapshot", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "asignado_en", sa.DateTime(timezone=True), server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "fecha_fin IS NULL OR fecha_fin >= fecha_inicio",
            name="fecha_fin_no_antes_inicio",
        ),
        sa.ForeignKeyConstraint(
            ["menu_id"],
            ["menus.id"],
            name=op.f("fk_asignaciones_menu_menu_id_menus"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["paciente_id"],
            ["pacientes.id"],
            name=op.f("fk_asignaciones_menu_paciente_id_pacientes"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["asignado_por"],
            ["usuarios.id"],
            name=op.f("fk_asignaciones_menu_asignado_por_usuarios"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_asignaciones_menu")),
    )
    op.create_index(
        op.f("ix_asignaciones_menu_menu_id"),
        "asignaciones_menu",
        ["menu_id"],
    )
    op.create_index(
        op.f("ix_asignaciones_menu_paciente_id"),
        "asignaciones_menu",
        ["paciente_id"],
    )
    op.create_index(
        "ix_asignaciones_paciente_fecha",
        "asignaciones_menu",
        ["paciente_id", sa.text("fecha_inicio DESC")],
    )


def downgrade() -> None:
    op.drop_index("ix_asignaciones_paciente_fecha", table_name="asignaciones_menu")
    op.drop_index(
        op.f("ix_asignaciones_menu_paciente_id"), table_name="asignaciones_menu"
    )
    op.drop_index(
        op.f("ix_asignaciones_menu_menu_id"), table_name="asignaciones_menu"
    )
    op.drop_table("asignaciones_menu")
    op.drop_index(op.f("ix_menus_estado"), table_name="menus")
    op.drop_index(op.f("ix_menus_nutriologo_id"), table_name="menus")
    op.drop_table("menus")
    estado_menu.drop(op.get_bind(), checkfirst=True)
    tipo_menu.drop(op.get_bind(), checkfirst=True)
