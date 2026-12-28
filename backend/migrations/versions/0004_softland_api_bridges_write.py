"""softland api-bridges-write: codigo de error, reintentable y registro creado

Revisión: 0004
Anterior: 0003
Fecha: 2026-12-28
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0004'
down_revision: str | None = '0003'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table('sincronizaciones_erp', schema=None) as batch_op:
        batch_op.add_column(sa.Column('codigo_error', sa.String(length=40), nullable=True))
        batch_op.add_column(sa.Column('reintentable', sa.Boolean(), server_default=sa.true(), nullable=False))
        batch_op.add_column(sa.Column('nro_int', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('base', sa.String(length=10), nullable=True))
        batch_op.add_column(sa.Column('request_id', sa.String(length=80), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('sincronizaciones_erp', schema=None) as batch_op:
        batch_op.drop_column('request_id')
        batch_op.drop_column('base')
        batch_op.drop_column('nro_int')
        batch_op.drop_column('reintentable')
        batch_op.drop_column('codigo_error')
