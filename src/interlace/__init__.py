import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from interlace import api
from interlace.database.platforms import initialize_platform

logger = logging.getLogger(__name__)
logger.addHandler(logging.NullHandler())


@asynccontextmanager
async def _lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Ensure the platform schema is up to date before serving requests."""
    await initialize_platform()
    yield


app = FastAPI(lifespan=_lifespan)

api.add_platform_routes(app=app)
api.add_tenant_routes(app=app)


@app.get("/")
async def root() -> dict[str, str]:
    return {"message": "Hello World"}
