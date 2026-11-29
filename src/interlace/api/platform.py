import logging
from typing import Callable
from uuid import UUID

from fastapi import FastAPI, status

from interlace import database
from interlace.api.models import PLATFORM_MODELS, ResponseModel, derive_response_model

logger = logging.getLogger(__name__)


def _define_create_handler(
    database_model: database.PlatformBase,
    response_model: ResponseModel,
) -> Callable:
    """Create the handler to support creating new instances of the database model."""

    async def create(**kwargs):
        return response_model.model_validate(
            await database_model.create(**kwargs),
        )

    return create


def _define_find_handler(
    database_model: database.PlatformBase,
    response_model: ResponseModel,
) -> Callable:
    """Create the handler to support finding instances of the database model."""

    async def find(**kwargs):
        return [
            response_model.model_validate(i)
            for i in await database_model.find(**kwargs)
        ]

    return find


def _define_get_handler(
    database_model: database.PlatformBase,
    response_model: ResponseModel,
) -> Callable:
    """Create the handler to support getting a single instance of the database model."""

    async def get(id: UUID):
        return response_model.model_validate(
            await database_model.get(id=id),
        )

    return get


def add_platform_routes(app: FastAPI):
    """Dynamically generate and add platform-level endpoint handlers to the API."""
    for resource, database_model in PLATFORM_MODELS.items():
        response_model = derive_response_model(database_model=database_model)

        app.add_api_route(
            f"/{resource}",
            _define_create_handler(
                database_model=database_model,
                response_model=response_model,
            ),
            methods=["POST"],
            response_model=response_model,
            status_code=status.HTTP_201_CREATED,
            name=f"create_{resource}",
        )

        app.add_api_route(
            f"/{resource}",
            _define_find_handler(
                database_model=database_model,
                response_model=response_model,
            ),
            methods=["GET"],
            response_model=list[response_model],
            name=f"find_{resource}",
        )

        app.add_api_route(
            f"/{resource}/{{id}}",
            _define_get_handler(
                database_model=database_model,
                response_model=response_model,
            ),
            methods=["GET"],
            response_model=response_model,
            name=f"get_{resource}",
        )
