"""Identidad, vínculo, solicitudes y bitácora iniciales.

Revision ID: 0001_identidad
Revises:
Create Date: 2026-10-28
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_identidad"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "usuarios",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("correo", sa.String(length=320), nullable=False),
        sa.Column("hash_password", sa.String(length=255), nullable=False),
        sa.Column(
            "rol",
            sa.Enum("nutriologo", "paciente", "admin", name="rol_usuario"),
            nullable=False,
        ),
        sa.Column(
            "estado",
            sa.Enum(
                "activo", "suspendido", "pendiente", "rechazado", name="estado_usuario"
            ),
            nullable=False,
        ),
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
        sa.PrimaryKeyConstraint("id", name=op.f("pk_usuarios")),
    )
    op.create_index(op.f("ix_usuarios_correo"), "usuarios", ["correo"], unique=True)

    op.create_table(
        "bitacora",
        sa.Column(
            "id",
            sa.BigInteger().with_variant(sa.Integer(), "sqlite"),
            autoincrement=True,
            nullable=False,
        ),
        sa.Column("usuario_id", sa.Uuid(), nullable=True),
        sa.Column("accion", sa.String(length=50), nullable=False),
        sa.Column("recurso", sa.String(length=50), nullable=False),
        sa.Column("recurso_id", sa.String(length=64), nullable=True),
        sa.Column("paciente_id", sa.Uuid(), nullable=True),
        sa.Column("ip", sa.String(length=45), nullable=True),
        sa.Column(
            "fecha",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["usuario_id"],
            ["usuarios.id"],
            name=op.f("fk_bitacora_usuario_id_usuarios"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_bitacora")),
    )
    op.create_index(op.f("ix_bitacora_fecha"), "bitacora", ["fecha"], unique=False)
    op.create_index(
        op.f("ix_bitacora_paciente_id"), "bitacora", ["paciente_id"], unique=False
    )
    op.create_index(
        op.f("ix_bitacora_usuario_id"), "bitacora", ["usuario_id"], unique=False
    )

    op.create_table(
        "nutriologos",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.Column("nombre", sa.String(length=120), nullable=False),
        sa.Column("apellidos", sa.String(length=120), nullable=False),
        sa.Column("cedula_profesional", sa.String(length=50), nullable=True),
        sa.Column("telefono", sa.String(length=30), nullable=True),
        sa.Column("aprobado_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("motivo_rechazo", sa.Text(), nullable=True),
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
        sa.ForeignKeyConstraint(
            ["usuario_id"],
            ["usuarios.id"],
            name=op.f("fk_nutriologos_usuario_id_usuarios"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_nutriologos")),
        sa.UniqueConstraint(
            "cedula_profesional", name=op.f("uq_nutriologos_cedula_profesional")
        ),
    )
    op.create_index(
        op.f("ix_nutriologos_usuario_id"), "nutriologos", ["usuario_id"], unique=True
    )

    op.create_table(
        "refresh_tokens",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expira_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revocado", sa.Boolean(), nullable=False),
        sa.Column(
            "creado_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["usuario_id"],
            ["usuarios.id"],
            name=op.f("fk_refresh_tokens_usuario_id_usuarios"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_refresh_tokens")),
    )
    op.create_index(
        op.f("ix_refresh_tokens_token_hash"),
        "refresh_tokens",
        ["token_hash"],
        unique=True,
    )
    op.create_index(
        op.f("ix_refresh_tokens_usuario_id"),
        "refresh_tokens",
        ["usuario_id"],
        unique=False,
    )

    op.create_table(
        "invitaciones",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("nutriologo_id", sa.Uuid(), nullable=False),
        sa.Column("correo", sa.String(length=320), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column(
            "estado",
            sa.Enum(
                "pendiente",
                "aceptada",
                "cancelada",
                "expirada",
                name="estado_invitacion",
            ),
            nullable=False,
        ),
        sa.Column("expira_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "creado_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("aceptada_en", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["nutriologo_id"],
            ["nutriologos.id"],
            name=op.f("fk_invitaciones_nutriologo_id_nutriologos"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_invitaciones")),
    )
    op.create_index(
        op.f("ix_invitaciones_correo"), "invitaciones", ["correo"], unique=False
    )
    op.create_index(
        op.f("ix_invitaciones_nutriologo_id"),
        "invitaciones",
        ["nutriologo_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_invitaciones_token_hash"),
        "invitaciones",
        ["token_hash"],
        unique=True,
    )

    op.create_table(
        "pacientes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.Column("nutriologo_id", sa.Uuid(), nullable=True),
        sa.Column("nombre", sa.String(length=120), nullable=False),
        sa.Column("apellidos", sa.String(length=120), nullable=False),
        sa.Column("fecha_nacimiento", sa.Date(), nullable=True),
        sa.Column("sexo", sa.String(length=20), nullable=True),
        sa.Column("telefono", sa.String(length=30), nullable=True),
        sa.Column(
            "estado_vinculo",
            sa.Enum(
                "sin_vincular",
                "pendiente",
                "activo",
                "revocado",
                name="estado_vinculo",
            ),
            nullable=False,
        ),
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
            "estado_vinculo NOT IN ('activo', 'pendiente') OR nutriologo_id IS NOT NULL",
            name=op.f("ck_pacientes_vinculo_requiere_nutriologo"),
        ),
        sa.ForeignKeyConstraint(
            ["nutriologo_id"],
            ["nutriologos.id"],
            name=op.f("fk_pacientes_nutriologo_id_nutriologos"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["usuario_id"],
            ["usuarios.id"],
            name=op.f("fk_pacientes_usuario_id_usuarios"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_pacientes")),
    )
    op.create_index(
        op.f("ix_pacientes_nutriologo_id"),
        "pacientes",
        ["nutriologo_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_pacientes_usuario_id"), "pacientes", ["usuario_id"], unique=True
    )

    op.create_table(
        "solicitudes_cambio",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("nutriologo_id", sa.Uuid(), nullable=False),
        sa.Column(
            "datos_solicitados",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column(
            "estado",
            sa.Enum(
                "pendiente", "aprobada", "rechazada", name="estado_solicitud"
            ),
            nullable=False,
        ),
        sa.Column("motivo_rechazo", sa.Text(), nullable=True),
        sa.Column(
            "creado_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("resuelto_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resuelto_por", sa.Uuid(), nullable=True),
        sa.ForeignKeyConstraint(
            ["nutriologo_id"],
            ["nutriologos.id"],
            name=op.f("fk_solicitudes_cambio_nutriologo_id_nutriologos"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["resuelto_por"],
            ["usuarios.id"],
            name=op.f("fk_solicitudes_cambio_resuelto_por_usuarios"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_solicitudes_cambio")),
    )
    op.create_index(
        op.f("ix_solicitudes_cambio_nutriologo_id"),
        "solicitudes_cambio",
        ["nutriologo_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_solicitudes_cambio_nutriologo_id"), table_name="solicitudes_cambio"
    )
    op.drop_table("solicitudes_cambio")
    op.drop_index(op.f("ix_pacientes_usuario_id"), table_name="pacientes")
    op.drop_index(op.f("ix_pacientes_nutriologo_id"), table_name="pacientes")
    op.drop_table("pacientes")
    op.drop_index(op.f("ix_invitaciones_token_hash"), table_name="invitaciones")
    op.drop_index(op.f("ix_invitaciones_nutriologo_id"), table_name="invitaciones")
    op.drop_index(op.f("ix_invitaciones_correo"), table_name="invitaciones")
    op.drop_table("invitaciones")
    op.drop_index(op.f("ix_refresh_tokens_usuario_id"), table_name="refresh_tokens")
    op.drop_index(op.f("ix_refresh_tokens_token_hash"), table_name="refresh_tokens")
    op.drop_table("refresh_tokens")
    op.drop_index(op.f("ix_nutriologos_usuario_id"), table_name="nutriologos")
    op.drop_table("nutriologos")
    op.drop_index(op.f("ix_bitacora_usuario_id"), table_name="bitacora")
    op.drop_index(op.f("ix_bitacora_paciente_id"), table_name="bitacora")
    op.drop_index(op.f("ix_bitacora_fecha"), table_name="bitacora")
    op.drop_table("bitacora")
    op.drop_index(op.f("ix_usuarios_correo"), table_name="usuarios")
    op.drop_table("usuarios")

    for tipo in (
        "estado_solicitud",
        "estado_vinculo",
        "estado_invitacion",
        "estado_usuario",
        "rol_usuario",
    ):
        op.execute(f"DROP TYPE IF EXISTS {tipo}")
