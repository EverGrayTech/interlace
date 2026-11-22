import logging
import os

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

logger = logging.getLogger(__name__)


def get_engine() -> AsyncEngine:
    """Instantiate the SQL async engine."""
    return create_async_engine(
        url=os.environ["DATABASE_URL"],
        echo=False,
        pool_pre_ping=True,
    )


def get_session() -> AsyncSession:
    """Instantiate a SQL async session."""
    return async_sessionmaker(
        get_engine(),
        class_=AsyncSession,
        expire_on_commit=False,
    )
