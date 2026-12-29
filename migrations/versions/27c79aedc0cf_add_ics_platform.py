"""add ics platform

Revision ID: 27c79aedc0cf
Revises: c3d4e5f6a7b8
Create Date: 2026-10-07 18:57:01.626475

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel.sql.sqltypes
import fastapi_users_db_sqlalchemy
import resonite_communities
from alembic_postgresql_enum import TableReference

# revision identifiers, used by Alembic.
revision: str = '27c79aedc0cf'
down_revision: Union[str, None] = 'c3d4e5f6a7b8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.sync_enum_values(
        enum_schema='public',
        enum_name='communityplatform',
        new_values=['DISCORD', 'TWITCH', 'JSON', 'JSON_COMMUNITY_EVENT', 'ICS'],
        affected_columns=[TableReference(table_schema='public', table_name='community', column_name='platform'), TableReference(table_schema='public', table_name='community', column_name='platform_on_remote')],
        enum_values_to_rename=[],
    )


def downgrade() -> None:
    ics_communities = "SELECT id FROM community WHERE platform = 'ICS' OR platform_on_remote = 'ICS'"
    op.execute(f"DELETE FROM event WHERE community_id IN ({ics_communities})")
    op.execute(f"DELETE FROM stream WHERE community_id IN ({ics_communities})")
    op.execute(f"DELETE FROM community WHERE platform = 'ICS' OR platform_on_remote = 'ICS'")
    op.sync_enum_values(
        enum_schema='public',
        enum_name='communityplatform',
        new_values=['DISCORD', 'TWITCH', 'JSON', 'JSON_COMMUNITY_EVENT'],
        affected_columns=[TableReference(table_schema='public', table_name='community', column_name='platform'), TableReference(table_schema='public', table_name='community', column_name='platform_on_remote')],
        enum_values_to_rename=[],
    )
