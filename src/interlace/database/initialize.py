import logging
from uuid import uuid4

from sqlalchemy import text

from interlace.database import config, models

logger = logging.getLogger(__name__)


async def create_tenant(name: str) -> models.Tenant:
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

        await tenant_connection.run_sync(models.TenantBase.metadata.create_all)

        # Register the tenant in the platform schema
        tenant = models.Tenant(id=_id, name=name)

        await connection.execute(
            models.PlatformBase.metadata.tables["platform.tenants"]
            .insert()
            .values(
                id=tenant.id,
                name=tenant.name,
            )
        )

    return tenant


async def initialize_platform() -> None:
    """Create the Platform schema in the database."""
    engine = config.get_engine()

    async with engine.begin() as connection:
        await connection.execute(text("CREATE SCHEMA IF NOT EXISTS platform"))
        await connection.run_sync(models.PlatformBase.metadata.create_all)
