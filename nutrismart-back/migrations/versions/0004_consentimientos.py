"""Evidencia de aviso de privacidad y consentimiento expreso (RF13).

Revision ID: 0004_consentimientos
Revises: 0003_menus
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0004_consentimientos"
down_revision: Union[str, None] = "0003_menus"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "pacientes",
        sa.Column(
            "consentimiento_pendiente",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
    )
    op.execute(
        "UPDATE pacientes "
        "SET estado_vinculo = 'pendiente', consentimiento_pendiente = TRUE "
        "WHERE estado_vinculo = 'activo'"
    )

    op.create_table(
        "consentimientos",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("paciente_id", sa.Uuid(), nullable=False),
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.Column("aviso_version", sa.String(length=80), nullable=False),
        sa.Column("aviso_texto", sa.Text(), nullable=False),
        sa.Column("aviso_sha256", sa.String(length=64), nullable=False),
        sa.Column("acepto_aviso_privacidad", sa.Boolean(), nullable=False),
        sa.Column("consintio_datos_sensibles", sa.Boolean(), nullable=False),
        sa.Column("ip_aceptacion", sa.String(length=45), nullable=True),
        sa.Column(
            "aceptado_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("revocado_en", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["paciente_id"],
            ["pacientes.id"],
            name=op.f("fk_consentimientos_paciente_id_pacientes"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["usuario_id"],
            ["usuarios.id"],
            name=op.f("fk_consentimientos_usuario_id_usuarios"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_consentimientos")),
        sa.CheckConstraint(
            "acepto_aviso_privacidad AND consintio_datos_sensibles",
            name=op.f("ck_consentimientos_aceptacion_explicita"),
        ),
    )
    op.create_index(
        "ix_consentimientos_paciente_aceptado",
        "consentimientos",
        ["paciente_id", "aceptado_en"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_consentimientos_paciente_aceptado", table_name="consentimientos"
    )
    op.drop_table("consentimientos")
    op.execute(
        "UPDATE pacientes SET estado_vinculo = 'activo' "
        "WHERE consentimiento_pendiente = TRUE"
    )
    op.drop_column("pacientes", "consentimiento_pendiente")
