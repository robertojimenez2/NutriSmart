"""Comidas reutilizables por nutriólogo.

Revision ID: 0009_comidas_guardadas
Revises: 0008_tokens_recuperacion
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0009_comidas_guardadas"
down_revision: Union[str, None] = "0008_tokens_recuperacion"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "comidas_guardadas",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("nutriologo_id", sa.Uuid(), nullable=False),
        sa.Column("nombre", sa.String(length=120), nullable=False),
        sa.Column(
            "platillos",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column("eliminado_en", sa.DateTime(timezone=True), nullable=True),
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
            ["nutriologo_id"],
            ["nutriologos.id"],
            name=op.f("fk_comidas_guardadas_nutriologo_id_nutriologos"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_comidas_guardadas")),
    )
    op.create_index(
        op.f("ix_comidas_guardadas_nutriologo_id"),
        "comidas_guardadas",
        ["nutriologo_id"],
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_comidas_guardadas_nutriologo_id"),
        table_name="comidas_guardadas",
    )
    op.drop_table("comidas_guardadas")
