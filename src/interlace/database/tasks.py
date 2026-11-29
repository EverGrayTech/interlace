import logging
from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Index, Integer, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from interlace.database.items import Item
from interlace.database.platforms import PlatformBase
from interlace.database.statuses import Status
from interlace.database.templates import DefaultTemplate, Template
from interlace.database.tenants import TenantBase

logger = logging.getLogger(__name__)


class _Standards:
    """Mixin to define standard field configurations."""

    sort_order: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )


class DefaultTemplateTasks(PlatformBase, _Standards):
    """A platform-level template task to seed tenants with."""

    __tablename__ = "default_template_tasks"
    __table_args__ = (
        Index(
            f"ix_{__tablename__}_unique",
            text("template_id"),
            text("lower(name)"),
            unique=True,
        ),
        {"schema": "platform"},
    )

    template: Mapped[DefaultTemplate] = relationship(lazy="joined")
    template_id: Mapped[UUID] = mapped_column(
        ForeignKey("platform.default_templates.id"),
        nullable=False,
    )


class TemplateTask(TenantBase, _Standards):
    """A tenant-level template task to create for new items."""

    __tablename__ = "template_tasks"
    __table_args__ = (
        Index(
            f"ix_{__tablename__}_unique",
            text("template_id"),
            text("lower(name)"),
            unique=True,
        ),
    )

    template: Mapped[Template] = relationship(lazy="joined")
    template_id: Mapped[UUID] = mapped_column(
        ForeignKey("templates.id"),
        nullable=False,
    )


class Task(TenantBase, _Standards):
    """A specific task."""

    __tablename__ = "tasks"
    __table_args__ = (
        Index(
            f"ix_{__tablename__}_unique",
            text("item_id"),
            text("lower(name)"),
            unique=True,
        ),
    )

    due: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    item: Mapped[Item] = relationship(lazy="joined")
    item_id: Mapped[UUID] = mapped_column(
        ForeignKey("items.id"),
        nullable=False,
    )

    status: Mapped[Status] = relationship(lazy="joined")
    status_id: Mapped[UUID] = mapped_column(
        ForeignKey("statuses.id"),
        nullable=False,
    )
