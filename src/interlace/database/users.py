import logging

from sqlalchemy import Index, String, text
from sqlalchemy.orm import Mapped, mapped_column

from interlace.database.platforms import PlatformBase

logger = logging.getLogger(__name__)


class User(PlatformBase):
    """A specific person."""

    __tablename__ = "users"
    __table_args__ = (
        Index(
            f"ix_{__tablename__}_unique",
            text("lower(email)"),
            unique=True,
        ),
        {"schema": "platform"},
    )

    email: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
