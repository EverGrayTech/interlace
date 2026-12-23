import logging
import os
from datetime import datetime
from functools import cache
from uuid import UUID, uuid7

from sqlalchemy import DateTime, String, func, make_url
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlalchemy.orm import Mapped, mapped_column

logger = logging.getLogger(__name__)

# Explicit constraint names let migrations refer to constraints reliably. These match
# the names Postgres generates itself, except that check constraints must be named.
NAMING_CONVENTION = {
    "ck": "%(table_name)s_%(constraint_name)s_check",
    "fk": "%(table_name)s_%(column_0_N_name)s_fkey",
    "ix": "ix_%(column_0_label)s",
    "pk": "%(table_name)s_pkey",
    "uq": "%(table_name)s_%(column_0_N_name)s_key",
}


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
def get_engine(pooled: bool = True) -> AsyncEngine:
    """Instantiate the SQL async engine."""
    url = os.environ["DATABASE_URL" if pooled else "DIRECT_DATABASE_URL"]
    logger.info(
        "Creating SQL Async Engine for:  %s",
        make_url(url).render_as_string(hide_password=True),
    )

    return create_async_engine(
        url=url,
        echo=False,
        pool_pre_ping=True,
        connect_args={"ssl": "require"},
    )
