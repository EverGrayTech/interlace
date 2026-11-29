import logging

from sqlalchemy import Index, text

from interlace.database.tenants import TenantBase

logger = logging.getLogger(__name__)


class Project(TenantBase):
    """A container for work for a specific tenant."""

    __tablename__ = "projects"
    __table_args__ = (
        Index(
            f"ix_{__tablename__}_unique",
            text("lower(name)"),
            unique=True,
        ),
    )
