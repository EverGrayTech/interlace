import logging
from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Index, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from interlace.database.projects import Project
from interlace.database.statuses import Status
from interlace.database.templates import Template
from interlace.database.tenants import TenantBase

logger = logging.getLogger(__name__)


class Item(TenantBase):
    """A deliverable or goal to be achieved."""

    __tablename__ = "items"
    __table_args__ = (
        Index(
            f"ix_{__tablename__}_unique",
            text("project_id"),
            text("lower(name)"),
            unique=True,
        ),
    )

    due: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    project: Mapped[Project] = relationship(lazy="joined")
    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id"),
        nullable=False,
    )

    status: Mapped[Status] = relationship(lazy="joined")
    status_id: Mapped[UUID] = mapped_column(
        ForeignKey("statuses.id"),
        nullable=False,
    )

    template: Mapped[Template | None] = relationship(lazy="joined")
    template_id: Mapped[UUID] = mapped_column(
        ForeignKey("templates.id"),
        nullable=True,
    )
