import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from functools import cache
from uuid import UUID

from sqlalchemy import MetaData, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

from interlace.database import config

logger = logging.getLogger(__name__)


class PlatformBase(DeclarativeBase, config.Standards):
    """SQLAlchemy metadata registry for platform schemas."""

    metadata = MetaData(naming_convention=config.NAMING_CONVENTION)

    @classmethod
    async def create(cls, **kwargs) -> PlatformBase:
        """Create this class' corresponding Entity within this tenant."""

        async with cls.platform_session() as session:
            entity = cls(**kwargs)
            session.add(entity)
            await session.flush()
            # Reload so server-side defaults and joined relationships are populated.
            await session.refresh(entity)
            return entity

    @classmethod
    async def find(cls, **kwargs) -> list[PlatformBase]:
        """Get all of this class' corresponding Entities within this tenant."""
        query = select(cls)
        for key, value in kwargs.items():
            if isinstance(value, str):
                # Match string values case-insensitively.
                query = query.where(getattr(cls, key).ilike(value))
            else:
                query = query.where(getattr(cls, key) == value)

        async with cls.platform_session() as session:
            result = await session.scalars(query)
            return list(result.all())

    @classmethod
    async def get(cls, id: UUID) -> PlatformBase:
        """Instatiate an instance of this class from the given ID."""

        async with cls.platform_session() as session:
            result = await session.scalar(select(cls).where(cls.id == id))

            if result is None:
                raise ValueError(f"{cls.__name__} not found: {id}")

        return result

    @classmethod
    @asynccontextmanager
    async def platform_session(cls) -> AsyncIterator[AsyncSession]:
        """Get a database session."""
        async with _get_session_factory().begin() as session:
            yield session


@cache
def _get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Instantiate a SQL async session."""
    return async_sessionmaker(
        config.get_engine(),
        class_=AsyncSession,
        expire_on_commit=False,
    )


async def initialize_platform() -> None:
    """Create the Platform schema in the database."""
    engine = config.get_engine()

    async with engine.begin() as connection:
        await connection.execute(text("CREATE SCHEMA IF NOT EXISTS platform"))
        await connection.run_sync(PlatformBase.metadata.create_all)
