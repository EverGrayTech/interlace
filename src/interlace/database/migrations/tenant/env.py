"""Alembic environment for a single tenant schema.

Select the schema with ``-x schema=tenant_<uuid hex>`` on the command line, or
``config.attributes["schema"]`` when calling Alembic from Python.
"""

import logging
import re

from alembic import context
from alembic.util import CommandError
from sqlalchemy import Connection, text

from interlace.database import TenantBase
from interlace.database.migrations import environment

logger = logging.getLogger(__name__)


def _get_schema() -> str:
    """Get the tenant schema to run against."""
    schema = context.config.attributes.get("schema") or context.get_x_argument(
        as_dictionary=True
    ).get("schema")

    if not schema:
        raise CommandError("Select a tenant schema with: -x schema=tenant_<uuid hex>")
    if not re.fullmatch(r"tenant_[0-9a-z_]+", schema):
        raise CommandError(f"Not a tenant schema: {schema!r}")
    return schema


def _migrate(connection: Connection) -> None:
    schema = _get_schema()
    environment.lock(connection, schema)

    # Postgres accepts a search_path to a missing schema, so check explicitly.
    if not connection.scalar(
        text("SELECT EXISTS (SELECT FROM pg_namespace WHERE nspname = :schema)"),
        {"schema": schema},
    ):
        raise CommandError(f"Tenant schema does not exist: {schema}")

    # Use search_path, since autogenerate ignores schema_translate_map. It also
    # places the version table in the tenant schema. Don't set version_table_schema:
    # autogenerate would then treat the version table as a table to drop.
    connection.execute(text(f'SET LOCAL search_path TO "{schema}"'))

    context.configure(
        connection=connection,
        target_metadata=TenantBase.metadata,
    )
    with context.begin_transaction():
        context.run_migrations()


environment.run(_migrate)
