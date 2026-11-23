import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from functools import cache
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from interlace.database import models

logger = logging.getLogger(__name__)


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


@asynccontextmanager
async def get_tenant_session(id: UUID) -> AsyncIterator[AsyncSession]:
    """Get a tenant-specific session."""
    async with get_session() as session:
        tenant = await session.scalar(
            select(models.Tenant.id).where(models.Tenant.id == id),
        )

        if tenant is None:
            raise ValueError(f"Tenant not found: {id}")

    async with get_engine().connect() as connection:
        tenant_connection = await connection.execution_options(
            schema_translate_map={None: f"tenant_{id.hex}"},
        )

        session_factory = async_sessionmaker(
            tenant_connection,
            expire_on_commit=False,
        )

        async with session_factory.begin() as session:
            yield session
