import logging

from interlace.database import config

logger = logging.getLogger(__name__)


class Project(config.TenantBase):
    """A container for work for a specific tenant."""

    __tablename__ = "projects"
