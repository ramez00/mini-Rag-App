"""Create celery task_execution table

Revision ID: 065d42e02347
Revises: 7e068f10010e
Create Date: 2026-12-28 09:41:34.529960

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '065d42e02347'
down_revision: Union[str, None] = '7e068f10010e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
