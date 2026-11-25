import logging

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from interlace.database.platforms import PlatformBase

logger = logging.getLogger(__name__)


class User(PlatformBase):
    """A specific person."""

    __tablename__ = "users"
    __table_args__ = {"schema": "platform"}

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
    )
