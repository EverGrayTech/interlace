import logging
from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Integer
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


class DefaultTemplateTasks(PlatformBase, _Standards):
    """A platform-level template task to seed tenants with."""

    __tablename__ = "default_template_tasks"
    __table_args__ = {"schema": "platform"}

    template_id: Mapped[UUID] = mapped_column(
        ForeignKey("platform.default_templates.id"),
        nullable=False,
    )


class TemplateTask(TenantBase, _Standards):
    """A tenant-level template task to create for new items."""

    __tablename__ = "template_tasks"

    template_id: Mapped[UUID] = mapped_column(
        ForeignKey("templates.id"),
        nullable=False,
    )


class Task(TenantBase, _Standards):
    """A specific task."""

    __tablename__ = "tasks"

    due: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    item_id: Mapped[UUID] = mapped_column(
        ForeignKey("items.id"),
        nullable=False,
    )

    status_id: Mapped[UUID] = mapped_column(
        ForeignKey("statuses.id"),
        nullable=False,
    )
