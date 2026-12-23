"""Upgrade the platform schema, then the schema of every registered tenant.

Each schema is upgraded in its own transaction, so a tenant that fails is left as it
was and doesn't hold back the others. It's safe to run this again at any time.
"""

import asyncio
import logging

from interlace.database import Tenant
from interlace.database.config import get_engine
from interlace.database.migrations import migrate_tenant
from interlace.database.platforms import initialize_platform

logger = logging.getLogger(__name__)


def _describe(error: Exception) -> str:
    return f"{type(error).__name__}: {error}"


def _main() -> int:
    """Upgrade every schema, and return the command's exit status."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("alembic").setLevel(logging.WARNING)
    return 0 if asyncio.run(migrate_all()) else 1


async def migrate_all() -> bool:
    """Upgrade every schema, and return whether all of them succeeded."""
    engine = get_engine(pooled=False)
    try:
        try:
            await initialize_platform()
            tenants = sorted(await Tenant.find(), key=lambda tenant: tenant.id)
        except Exception as error:
            # Tenant schemas may depend on the platform schema, so don't go on.
            logger.error("platform: FAILED: %s", _describe(error))
            logger.error("No tenants were upgraded.")
            return False
        logger.info("platform: up to date")

        failed = []
        for tenant in tenants:
            try:
                async with engine.begin() as connection:
                    await migrate_tenant(connection, schema=tenant.schema)
            except Exception as error:
                logger.error("%s: FAILED: %s", tenant.schema, _describe(error))
                failed.append(tenant.schema)
            else:
                logger.info("%s: up to date", tenant.schema)
    finally:
        await engine.dispose()

    if failed:
        logger.error(
            "%d of %d tenants failed: %s",
            len(failed),
            len(tenants),
            ", ".join(failed),
        )
        return False

    logger.info("All %d tenants are up to date.", len(tenants))
    return True
