import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, String, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import Mapped, mapped_column

from interlace.database import config, projects

logger = logging.getLogger(__name__)


class Tenant(config.PlatformBase):
    """A creator-specific workspace to manage their Project data."""

    __tablename__ = "tenants"
    __table_args__ = {"schema": "platform"}

    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        default=uuid4,
    )

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    @staticmethod
    async def create(name: str) -> Tenant:
        """Create a Tenant with the given name in the database."""
        _id = uuid4()
        schema = f"tenant_{_id.hex}"

        engine = config.get_engine()

        async with engine.begin() as connection:
            await connection.execute(text(f'CREATE SCHEMA "{schema}"'))

            # Create tenant tables in the new schema
            tenant_connection = await connection.execution_options(
                schema_translate_map={None: schema},
            )

            await tenant_connection.run_sync(config.TenantBase.metadata.create_all)

            # Register the tenant in the platform schema
            tenant = Tenant(id=_id, name=name)

            await connection.execute(
                config.PlatformBase.metadata.tables["platform.tenants"]
                .insert()
                .values(
                    id=tenant.id,
                    name=tenant.name,
                )
            )

        return tenant

    async def create_project(self, name: str) -> projects.Project:
        """Create a project with the given name within this tenant."""
        async with self.create_session() as session:
            project = projects.Project(name=name)
            session.add(project)
            await session.flush()
            return project

    @asynccontextmanager
    async def create_session(self) -> AsyncIterator[AsyncSession]:
        """Create a tenant-specific session."""
        async with config.get_engine().connect() as connection:
            tenant_connection = await connection.execution_options(
                schema_translate_map={None: f"tenant_{self.id.hex}"},
            )

            session_factory = async_sessionmaker(
                tenant_connection,
                expire_on_commit=False,
            )

            async with session_factory.begin() as session:
                yield session

    @staticmethod
    async def find() -> list[Tenant]:
        """Find all existing tenants."""
        async with config.get_session() as session:
            result = await session.scalars(
                select(Tenant).order_by(Tenant.name),
            )
            return list(result.all())

    async def find_projects(self) -> list[projects.Project]:
        """Get all projects within this tenant."""
        async with self.create_session() as session:
            result = await session.scalars(
                select(projects.Project).order_by(projects.Project.name),
            )
            return list(result.all())

    @staticmethod
    async def get(id: UUID) -> Tenant:
        """Instatiate the Tenant from the given ID."""
        async with config.get_session() as session:
            tenant = await session.scalar(
                select(Tenant).where(Tenant.id == id),
            )

            if tenant is None:
                raise ValueError(f"Tenant not found: {id}")

        return tenant
