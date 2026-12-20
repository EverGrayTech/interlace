"""Connection handling shared by the platform and tenant Alembic environments."""

import asyncio
import logging
from collections.abc import Callable
from logging.config import fileConfig

from alembic import context
from alembic.util import CommandError
from sqlalchemy import Connection, text

from interlace.database.config import get_engine

logger = logging.getLogger(__name__)


def lock(connection: Connection, schema: str) -> None:
    """Wait for other processes migrating this schema, until the transaction ends."""
    connection.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
        {"key": f"interlace.migrations.{schema}"},
    )


def run(migrate: Callable[[Connection], None]) -> None:
    """Call ``migrate`` with a connection that has an open transaction.

    Callers that already have a connection pass it as
    ``config.attributes["connection"]`` and keep ownership of its transaction.
    Otherwise (the Alembic CLI), connect with the application's async engine.
    """
    if context.is_offline_mode():
        raise CommandError("Offline mode (--sql) is not supported.")

    connection = context.config.attributes.get("connection")
    if connection is not None:
        migrate(connection)
        return

    if context.config.config_file_name is not None:
        fileConfig(context.config.config_file_name, disable_existing_loggers=False)

    asyncio.run(_connect_and_run(migrate))


async def _connect_and_run(migrate: Callable[[Connection], None]) -> None:
    engine = get_engine()
    try:
        # Own the transaction here: Alembic doesn't commit a transaction that was
        # already started by the statements the environments run beforehand.
        async with engine.begin() as connection:
            await connection.run_sync(migrate)
    finally:
        await engine.dispose()
