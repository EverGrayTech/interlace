import logging

from sqlalchemy import Index, text

from interlace.database.platforms import PlatformBase
from interlace.database.tenants import TenantBase

logger = logging.getLogger(__name__)


class _Standards:
    """Mixin to define standard field configurations."""


class DefaultTemplate(PlatformBase, _Standards):
    """A platform-level task template to seed tenants with."""

    __tablename__ = "default_templates"
    __table_args__ = (
        Index(
            f"ix_{__tablename__}_unique",
            text("lower(name)"),
            unique=True,
        ),
        {"schema": "platform"},
    )


class Template(TenantBase, _Standards):
    """A tenant-level task template."""

    __tablename__ = "templates"
    __table_args__ = (
        Index(
            f"ix_{__tablename__}_unique",
            text("lower(name)"),
            unique=True,
        ),
    )
