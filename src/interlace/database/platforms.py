import logging

from sqlalchemy import text

from interlace.database import config

logger = logging.getLogger(__name__)


async def initialize_platform() -> None:
    """Create the Platform schema in the database."""
    engine = config.get_engine()

    async with engine.begin() as connection:
        await connection.execute(text("CREATE SCHEMA IF NOT EXISTS platform"))
        await connection.run_sync(config.PlatformBase.metadata.create_all)
