import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from functools import cache

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

logger = logging.getLogger(__name__)


class PlatformBase(DeclarativeBase):
    """SQLAlchemy metadata registry for platform schemas."""

    pass


class TenantBase(DeclarativeBase):
    """SQLAlchemy metadata registry for tenant schemas."""

    pass


@cache
def get_engine() -> AsyncEngine:
    """Instantiate the SQL async engine."""
    return create_async_engine(
        url=os.environ["DATABASE_URL"],
        echo=False,
        pool_pre_ping=True,
    )


@cache
def _get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Instantiate a SQL async session."""
    return async_sessionmaker(
        get_engine(),
        class_=AsyncSession,
        expire_on_commit=False,
    )


@asynccontextmanager
async def get_session() -> AsyncIterator[AsyncSession]:
    """Get a database session."""
    async with _get_session_factory().begin() as session:
        yield session
