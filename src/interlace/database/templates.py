import logging

from interlace.database.platforms import PlatformBase
from interlace.database.tenants import TenantBase

logger = logging.getLogger(__name__)


class _Standards:
    """Mixin to define standard field configurations."""


class DefaultTemplate(PlatformBase, _Standards):
    """A platform-level task template to seed tenants with."""

    __tablename__ = "default_templates"
    __table_args__ = {"schema": "platform"}


class Template(TenantBase, _Standards):
    """A tenant-level task template."""

    __tablename__ = "templates"
