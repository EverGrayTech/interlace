import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID, uuid7

from sqlalchemy import ForeignKey, Index, MetaData, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    declared_attr,
    mapped_column,
    relationship,
)

from interlace.database import config, migrations
from interlace.database.platforms import PlatformBase
from interlace.database.users import User

logger = logging.getLogger(__name__)

# The role given to the user who creates a tenant. Seeded by a platform migration.
OWNER_ROLE = "Owner"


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

    @property
    def schema(self) -> str:
        """The name of the database schema that holds this tenant's data."""
        return f"tenant_{self.id.hex}"

    @staticmethod
    async def create(name: str, owner: User) -> Tenant:
        """Create a Tenant with the given name, and make the owner its first member."""
        from interlace.database.roles import Role

        owner_roles = await Role.find(name=OWNER_ROLE)
        if not owner_roles:
            raise RuntimeError(f"The {OWNER_ROLE!r} role does not exist.")

        _id = uuid7()
        schema = Tenant(id=_id).schema

        engine = config.get_engine()

        async with engine.begin() as connection:
            await connection.execute(text(f'CREATE SCHEMA "{schema}"'))
            await migrations.migrate_tenant(connection, schema=schema)

            payload = await connection.execute(
                PlatformBase.metadata.tables["platform.tenants"]
                .insert()
                .values(
                    id=_id,
                    name=name,
                )
                .returning(Tenant)
            )
            tenant = Tenant(**payload.mappings().one())

            # Shares the transaction, so a failure leaves no tenant without an owner.
            tenant_connection = await connection.execution_options(
                schema_translate_map={None: schema},
            )
            await tenant_connection.execute(
                TenantBase.metadata.tables["memberships"]
                .insert()
                .values(
                    id=uuid7(),
                    role_id=owner_roles[0].id,
                    user_id=owner.id,
                    created_by_id=owner.id,
                )
            )

        return tenant

    @asynccontextmanager
    async def session(self) -> AsyncIterator[AsyncSession]:
        """Create a tenant-specific session."""
        async with config.get_engine().connect() as connection:
            tenant_connection = await connection.execution_options(
                schema_translate_map={None: self.schema},
            )

            session_factory = async_sessionmaker(
                tenant_connection,
                expire_on_commit=False,
            )

            async with session_factory.begin() as session:
                yield session


class TenantBase(DeclarativeBase, config.Standards):
    """SQLAlchemy metadata registry for tenant schemas."""

    metadata = MetaData(naming_convention=config.NAMING_CONVENTION)

    @declared_attr
    def created_by(cls) -> Mapped[User | None]:
        """The User who created this entity."""
        return relationship(User, foreign_keys=[cls.created_by_id], lazy="joined")

    @declared_attr
    def created_by_id(cls) -> Mapped[UUID | None]:
        """The ID of the User who created this entity."""
        return mapped_column(
            ForeignKey(PlatformBase.metadata.tables["platform.users"].c.id),
            nullable=True,
        )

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
            # Reload so server-side defaults and joined relationships are populated.
            await session.refresh(entity)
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
