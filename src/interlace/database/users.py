import logging

from sqlalchemy import String, select
from sqlalchemy.orm import Mapped, mapped_column

from interlace.database.platforms import PlatformBase

logger = logging.getLogger(__name__)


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

    @classmethod
    async def get_by_clerk_id(cls, clerk_id: str) -> User | None:
        """Get the User with the given Clerk ID, matched exactly."""
        async with cls.platform_session() as session:
            return await session.scalar(select(cls).where(cls.clerk_id == clerk_id))
