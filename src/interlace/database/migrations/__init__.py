"""Alembic migrations for the platform schema and the tenant schemas.

The two have independent histories. Each tenant schema records its own revision.
"""

import asyncio
import logging
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Connection
from sqlalchemy.ext.asyncio import AsyncConnection

logger = logging.getLogger(__name__)

# Alembic keeps its active context in module globals, so concurrent migrations on one
# event loop would corrupt each other.
_LOCK = asyncio.Lock()


async def _upgrade(
    connection: AsyncConnection,
    environment: str,
    **attributes: str,
) -> None:
    """Upgrade to the latest revision of the given Alembic environment."""
    config = Config()
    config.set_main_option("path_separator", "os")
    config.set_main_option(
        "script_location",
        # Escape the interpolation character of Alembic's configuration parser.
        str(Path(__file__).parent / environment).replace("%", "%%"),
    )

    def run(sync_connection: Connection) -> None:
        config.attributes.update(connection=sync_connection, **attributes)
        command.upgrade(config, "head")

    async with _LOCK:
        await connection.run_sync(run)


async def upgrade_platform(connection: AsyncConnection) -> None:
    """Upgrade the platform schema, within the connection's transaction."""
    await _upgrade(connection, environment="platform")


async def upgrade_tenant(connection: AsyncConnection, schema: str) -> None:
    """Upgrade an existing tenant schema, within the connection's transaction.

    The connection's ``search_path`` is the tenant schema until the transaction ends.
    """
    await _upgrade(connection, environment="tenant", schema=schema)
