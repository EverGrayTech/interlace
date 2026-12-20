"""Alembic environment for the fixed ``platform`` schema."""

import logging
from collections.abc import Mapping

from alembic import context
from sqlalchemy import Connection, text

from interlace.database import PlatformBase
from interlace.database.migrations import environment

logger = logging.getLogger(__name__)

SCHEMA = "platform"


def _include_name(name: str | None, type_: str, _parent_names: Mapping) -> bool:
    """Limit autogenerate to the platform schema."""
    return name == SCHEMA if type_ == "schema" else True


def _migrate(connection: Connection) -> None:
    environment.lock(connection, SCHEMA)

    # The version table lives in this schema, so it must exist before Alembic runs.
    connection.execute(text(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}"))

    context.configure(
        connection=connection,
        target_metadata=PlatformBase.metadata,
        include_schemas=True,
        include_name=_include_name,
        version_table_schema=SCHEMA,
    )
    with context.begin_transaction():
        context.run_migrations()


environment.run(_migrate)
