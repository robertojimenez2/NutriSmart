"""Importaciones persistentes de menús desde CSV/XLSX.

Revision ID: 0012_importaciones_menus
Revises: 0011_menus_ciclicos
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0012_importaciones_menus"
down_revision: Union[str, None] = "0011_menus_ciclicos"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    estado = postgresql.ENUM(
        "pendiente",
        "procesando",
        "completada",
        "con_errores",
        "fallida",
        name="estado_importacion",
        create_type=False,
    )
    estado.create(op.get_bind(), checkfirst=True)
    op.create_table(
        "importaciones",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("nutriologo_id", sa.Uuid(), nullable=False),
        sa.Column("estado", estado, nullable=False),
        sa.Column("formato", sa.String(length=8), nullable=False),
        sa.Column("nombre_archivo", sa.String(length=255), nullable=False),
        sa.Column("tamano_bytes", sa.Integer(), nullable=False),
        sa.Column("contenido", sa.LargeBinary(), nullable=False),
        sa.Column("filas", sa.Integer(), nullable=False),
        sa.Column(
            "resumen",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
        sa.Column(
            "errores",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column(
            "menu_ids",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column("iniciado_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("terminado_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_general", sa.String(length=1000), nullable=True),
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
            "formato IN ('csv', 'xlsx')",
            name=op.f("ck_importaciones_formato_valido"),
        ),
        sa.CheckConstraint(
            "tamano_bytes > 0",
            name=op.f("ck_importaciones_tamano_positivo"),
        ),
        sa.ForeignKeyConstraint(
            ["nutriologo_id"],
            ["nutriologos.id"],
            name=op.f("fk_importaciones_nutriologo_id_nutriologos"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_importaciones")),
    )
    op.create_index(
        op.f("ix_importaciones_nutriologo_id"),
        "importaciones",
        ["nutriologo_id"],
    )
    op.create_index(
        op.f("ix_importaciones_estado"),
        "importaciones",
        ["estado"],
    )
    op.create_index(
        "ix_importaciones_nutriologo_creado",
        "importaciones",
        ["nutriologo_id", "creado_en"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_importaciones_nutriologo_creado",
        table_name="importaciones",
    )
    op.drop_index(
        op.f("ix_importaciones_estado"),
        table_name="importaciones",
    )
    op.drop_index(
        op.f("ix_importaciones_nutriologo_id"),
        table_name="importaciones",
    )
    op.drop_table("importaciones")
    postgresql.ENUM(name="estado_importacion").drop(op.get_bind(), checkfirst=True)
