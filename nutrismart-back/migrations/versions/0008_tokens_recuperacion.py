"""Tokens de recuperación de contraseña de un solo uso.

Revision ID: 0008_tokens_recuperacion
Revises: 0007_alineacion_indices_clinicos
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0008_tokens_recuperacion"
down_revision: Union[str, None] = "0007_alineacion_indices_clinicos"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "tokens_recuperacion",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expira_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("usado_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("invalidado_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "creado_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["usuario_id"], ["usuarios.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tokens_recuperacion")),
    )
    op.create_index(
        op.f("ix_tokens_recuperacion_usuario_id"),
        "tokens_recuperacion",
        ["usuario_id"],
    )
    op.create_index(
        op.f("ix_tokens_recuperacion_token_hash"),
        "tokens_recuperacion",
        ["token_hash"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_tokens_recuperacion_token_hash"),
        table_name="tokens_recuperacion",
    )
    op.drop_index(
        op.f("ix_tokens_recuperacion_usuario_id"),
        table_name="tokens_recuperacion",
    )
    op.drop_table("tokens_recuperacion")
