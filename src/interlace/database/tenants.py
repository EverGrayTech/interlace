import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID, uuid7

from sqlalchemy import Index, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

from interlace.database import config
from interlace.database.platforms import PlatformBase

logger = logging.getLogger(__name__)


class Tenant(PlatformBase):
    """A creator-specific workspace to manage their Project data."""

    __tablename__ = "tenants"
    __table_args__ = (
        Index(
            f"ix_{__tablename__}_unique",
            text("lower(name)"),
            unique=True,
        ),
        {"schema": "platform"},
    )

    @staticmethod
    async def create(name: str) -> Tenant:
        """Create a Tenant with the given name in the database."""
        _id = uuid7()
        schema = f"tenant_{_id.hex}"

        engine = config.get_engine()

        async with engine.begin() as connection:
            await connection.execute(text(f'CREATE SCHEMA "{schema}"'))

            # Create tenant tables in the new schema
            tenant_connection = await connection.execution_options(
                schema_translate_map={None: schema},
            )

            await tenant_connection.run_sync(TenantBase.metadata.create_all)

            payload = await connection.execute(
                PlatformBase.metadata.tables["platform.tenants"]
                .insert()
                .values(
                    id=_id,
                    name=name,
                )
                .returning(Tenant)
            )

        return Tenant(**payload.mappings().one())

    @asynccontextmanager
    async def session(self) -> AsyncIterator[AsyncSession]:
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
        async with config.session() as session:
            result = await session.scalars(select(Tenant))
            return list(result.all())

    @staticmethod
    async def get(id: UUID) -> Tenant:
        """Instatiate the Tenant from the given ID."""
        async with config.session() as session:
            tenant = await session.scalar(
                select(Tenant).where(Tenant.id == id),
            )

            if tenant is None:
                raise ValueError(f"Tenant not found: {id}")

        return tenant


class TenantBase(DeclarativeBase, config.Standards):
    """SQLAlchemy metadata registry for tenant schemas."""

    @staticmethod
    def _get_tenant(tenant: Tenant | UUID) -> Tenant:
        """Get the tenant instance from the given tenant or UUID."""
        if isinstance(tenant, Tenant):
            return tenant
        if not isinstance(tenant, UUID):
            tenant = UUID(tenant)
        return Tenant(id=tenant)

    @classmethod
    async def create(cls, tenant: Tenant | UUID, **kwargs) -> TenantBase:
        """Create this class' corresponding Entity within this tenant."""
        tenant = cls._get_tenant(tenant)

        async with tenant.session() as session:
            entity = cls(**kwargs)
            session.add(entity)
            await session.flush()
            return entity

    @classmethod
    async def find(cls, tenant: Tenant | UUID, **kwargs) -> list[TenantBase]:
        """Get all of this class' corresponding Entities within this tenant."""
        query = select(cls)
        for key, value in kwargs.items():
            if isinstance(value, str):
                # Match string values case-insensitively.
                query = query.where(getattr(cls, key).ilike(value))
            else:
                query = query.where(getattr(cls, key) == value)

        tenant = cls._get_tenant(tenant)

        async with tenant.session() as session:
            result = await session.scalars(query)
            return list(result.all())

    @classmethod
    async def get(cls, tenant: Tenant | UUID, id: UUID) -> TenantBase:
        """Instatiate an instance of this class from the given ID."""
        tenant = cls._get_tenant(tenant)

        async with tenant.session() as session:
            result = await session.scalar(select(cls).where(cls.id == id))

            if result is None:
                raise ValueError(f"{cls.__name__} not found: {id}")

        return result
