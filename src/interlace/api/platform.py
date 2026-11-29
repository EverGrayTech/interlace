import logging
from typing import Callable
from uuid import UUID

from fastapi import FastAPI

from interlace import database
from interlace.api.models import PLATFORM_MODELS, derive_response_model

logger = logging.getLogger(__name__)


def _define_create_handler(model: database.PlatformBase) -> Callable:
    """Create the handler to support creating new instances of the database model."""

    async def create():
        pass

    return create


def _define_find_handler(model: database.PlatformBase) -> Callable:
    """Create the handler to support finding instances of the database model."""

    async def find(tenant: UUID):
        pass

    return find


def _define_get_handler(model: database.PlatformBase) -> Callable:
    """Create the handler to support getting a single instance of the database model."""

    async def get(id: UUID):
        print("GET", type(id), id)
        return model(id)

    return get


def add_platform_routes(app: FastAPI):
    """Dynamically generate and add platform-level endpoint handlers to the API."""
    for resource, model in PLATFORM_MODELS.items():
        """
        app.add_api_route(
            f"/{resource}",
            _define_create_handler(model=model),
            methods=["POST"],
            response_model=derive_response_model(database_model=model),
            status_code=status.HTTP_201_CREATED,
            name=f"create_{resource}",
        )

        app.add_api_route(
            f"/{resource}",
            _define_find_handler(model=model),
            methods=["GET"],
            response_model=list[derive_response_model(database_model=model)],
            name=f"find_{resource}",
        )
        """

        app.add_api_route(
            f"/{resource}/{{id}}",
            _define_get_handler(model=model),
            methods=["GET"],
            response_model=derive_response_model(database_model=model),
            name=f"get_{resource}",
        )
