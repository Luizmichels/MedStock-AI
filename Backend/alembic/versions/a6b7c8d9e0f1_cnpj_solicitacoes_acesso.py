"""cnpj nas solicitações de acesso

Revision ID: a6b7c8d9e0f1
Revises: f5a6b7c8d9e0
Create Date: 2026-12-01 10:00:00.000000

O formulário público já pedia o CNPJ, mas a tabela não tinha a coluna e o
valor era descartado. A coluna é anulável porque as solicitações antigas não
têm CNPJ.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


# revision identifiers, used by Alembic.
revision: str = "a6b7c8d9e0f1"
down_revision: Union[str, Sequence[str], None] = "f5a6b7c8d9e0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _colunas(tabela: str) -> set[str]:
    return {c["name"] for c in inspect(op.get_bind()).get_columns(tabela)}


def upgrade() -> None:
    # Idempotente: a aplicação também roda Base.metadata.create_all no startup.
    if "cnpj" not in _colunas("solicitacoes_acesso"):
        op.add_column(
            "solicitacoes_acesso",
            sa.Column("cnpj", sa.String(length=18), nullable=True),
        )


def downgrade() -> None:
    if "cnpj" in _colunas("solicitacoes_acesso"):
        with op.batch_alter_table("solicitacoes_acesso") as batch:
            batch.drop_column("cnpj")
