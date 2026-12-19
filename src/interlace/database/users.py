import logging
from uuid import UUID

from sqlalchemy import ForeignKey, Index, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from interlace.database.platforms import PlatformBase
from interlace.database.tenants import TenantBase

logger = logging.getLogger(__name__)


class Role(PlatformBase):
    """A specific permission set that a User can have."""

    __tablename__ = "roles"
    __table_args__ = (
        Index(
            f"ix_{__tablename__}_unique",
            text("lower(name)"),
            unique=True,
        ),
        {"schema": "platform"},
    )


class User(PlatformBase):
    """A specific person."""

    __tablename__ = "users"
    __table_args__ = ({"schema": "platform"},)

    clerk_id: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        unique=True,
    )

    email: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )


class Membership(TenantBase):
    """A specific user within a tenant."""

    __tablename__ = "memberships"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            name=f"uq_{__tablename__}_user_id",
        ),
    )

    name = None

    role: Mapped[Role] = relationship(lazy="joined")
    role_id: Mapped[UUID] = mapped_column(
        ForeignKey(PlatformBase.metadata.tables["platform.roles"].c.id),
        nullable=False,
    )

    user: Mapped[User] = relationship(lazy="joined")
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey(PlatformBase.metadata.tables["platform.users"].c.id),
        nullable=False,
    )
