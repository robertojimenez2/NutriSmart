"""Impide alterar la bitácora mediante operaciones DML/DDL ordinarias.

Revision ID: 0006_bitacora_inmutable
Revises: 0005_limites_autenticacion
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0006_bitacora_inmutable"
down_revision: Union[str, None] = "0005_limites_autenticacion"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        "REVOKE UPDATE, DELETE, TRUNCATE ON TABLE bitacora FROM PUBLIC"
    )
    op.execute(
        """
        CREATE FUNCTION impedir_modificacion_bitacora()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN
            RAISE EXCEPTION 'La bitácora es inalterable'
                USING ERRCODE = '55000';
        END;
        $$
        """
    )
    op.execute(
        """
        CREATE TRIGGER bitacora_no_update_delete
        BEFORE UPDATE OR DELETE ON bitacora
        FOR EACH ROW EXECUTE FUNCTION impedir_modificacion_bitacora()
        """
    )
    op.execute(
        """
        CREATE TRIGGER bitacora_no_truncate
        BEFORE TRUNCATE ON bitacora
        FOR EACH STATEMENT EXECUTE FUNCTION impedir_modificacion_bitacora()
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER bitacora_no_truncate ON bitacora")
    op.execute("DROP TRIGGER bitacora_no_update_delete ON bitacora")
    op.execute("DROP FUNCTION impedir_modificacion_bitacora()")
