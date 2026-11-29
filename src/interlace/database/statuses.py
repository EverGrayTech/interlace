import logging

from sqlalchemy import Index, Integer, text
from sqlalchemy.orm import Mapped, mapped_column

from interlace.database.platforms import PlatformBase
from interlace.database.tenants import TenantBase

logger = logging.getLogger(__name__)


class _Standards:
    """Mixin to define standard field configurations."""

    sort_order: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )


class DefaultStatus(PlatformBase, _Standards):
    """A platform-level status to seed tenants with."""

    __tablename__ = "default_statuses"
    __table_args__ = (
        Index(
            f"ix_{__tablename__}_unique",
            text("lower(name)"),
            unique=True,
        ),
        {"schema": "platform"},
    )


class Status(TenantBase, _Standards):
    """A tenant-level status."""

    __tablename__ = "statuses"
    __table_args__ = (
        Index(
            f"ix_{__tablename__}_unique",
            text("lower(name)"),
            unique=True,
        ),
    )
