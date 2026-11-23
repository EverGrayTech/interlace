import logging
from uuid import UUID

from sqlalchemy import select

from interlace.database import config, models

logger = logging.getLogger(__name__)


async def create_project(id: UUID, name: str) -> models.Project:
    """Create a project with the given name within the tenant."""
    async with config.get_tenant_session(id=id) as session:
        project = models.Project(name=name)
        session.add(project)
        await session.flush()
        return project


async def get_projects(id: UUID) -> list[models.Project]:
    """Get all projects within the tenant."""
    async with config.get_tenant_session(id=id) as session:
        result = await session.scalars(
            select(models.Project).order_by(models.Project.name),
        )
        return list(result.all())
