import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime
from functools import cache
from uuid import UUID, uuid7

from sqlalchemy import DateTime, String, func
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import Mapped, mapped_column

logger = logging.getLogger(__name__)


class _classproperty:  # noqa: N801
    """Read-only property that is accessed on the class itself."""

    def __init__(self, getter):
        self.getter = getter
        self.__doc__ = getter.__doc__

    def __get__(self, instance, owner=None):
        return self.getter(owner if owner is not None else type(instance))


class Standards:
    """Mixin to define standard baseline functionality for all schemas."""

    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        default=uuid7,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    def __repr__(self):
        package = self.__module__.split(".")[0]
        return f"<{package}.{self.__class__.__name__}: {self.name} at {hex(id(self))}>"

    @_classproperty
    def type(cls) -> str:  # noqa: N805
        """The identifier for which entity type is being represented."""
        return cls.__tablename__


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
async def session() -> AsyncIterator[AsyncSession]:
    """Get a database session."""
    async with _get_session_factory().begin() as session:
        yield session
