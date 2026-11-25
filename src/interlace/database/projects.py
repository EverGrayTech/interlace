import logging

from interlace.database.tenants import TenantBase

logger = logging.getLogger(__name__)


class Project(TenantBase):
    """A container for work for a specific tenant."""

    __tablename__ = "projects"
