import logging
from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from interlace.database.tenants import TenantBase

logger = logging.getLogger(__name__)


class Item(TenantBase):
    """A deliverable or goal to be achieved."""

    __tablename__ = "items"

    due: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id"),
        nullable=False,
    )

    status_id: Mapped[UUID] = mapped_column(
        ForeignKey("statuses.id"),
        nullable=False,
    )

    template_id: Mapped[UUID] = mapped_column(
        ForeignKey("templates.id"),
        nullable=True,
    )
