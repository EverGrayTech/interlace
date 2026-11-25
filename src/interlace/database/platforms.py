import logging

from sqlalchemy import text
from sqlalchemy.orm import DeclarativeBase

from interlace.database import config

logger = logging.getLogger(__name__)


class PlatformBase(DeclarativeBase, config.Standards):
    """SQLAlchemy metadata registry for platform schemas."""


async def initialize_platform() -> None:
    """Create the Platform schema in the database."""
    engine = config.get_engine()

    async with engine.begin() as connection:
        await connection.execute(text("CREATE SCHEMA IF NOT EXISTS platform"))
        await connection.run_sync(PlatformBase.metadata.create_all)
