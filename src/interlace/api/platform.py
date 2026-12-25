import logging
from typing import Annotated, Callable
from uuid import UUID

from fastapi import Depends, FastAPI, status

from interlace import database
from interlace.api.auth import require_user
from interlace.api.handlers import create_or_conflict, get_or_not_found
from interlace.api.models import (
    PLATFORM_MODELS,
    RequestModel,
    ResponseModel,
    derive_request_model,
    derive_response_model,
)

logger = logging.getLogger(__name__)


def _define_create_handler(
    database_model: database.PlatformBase,
    request_model: RequestModel,
    response_model: ResponseModel,
) -> Callable:
    """Create the handler to support creating new instances of the database model."""

    async def create(
        user: Annotated[database.User, Depends(require_user)],
        payload: request_model,
    ):
        kwargs = payload.model_dump()
        if database_model is database.Tenant:
            # Tenants are owned by the user who creates them.
            kwargs["owner"] = user

        entity = await create_or_conflict(
            lambda: database_model.create(**kwargs),
        )
        return response_model.model_validate(entity)

    return create


def _define_find_handler(
    database_model: database.PlatformBase,
    response_model: ResponseModel,
) -> Callable:
    """Create the handler to support finding instances of the database model."""

    async def find(
        user: Annotated[database.User, Depends(require_user)],
    ):
        return [response_model.model_validate(i) for i in await database_model.find()]

    return find


def _define_get_handler(
    database_model: database.PlatformBase,
    response_model: ResponseModel,
) -> Callable:
    """Create the handler to support getting a single instance of the database model."""

    async def get(
        user: Annotated[database.User, Depends(require_user)],
        id: UUID,
    ):
        entity = await get_or_not_found(
            lambda: database_model.get(id=id),
        )
        return response_model.model_validate(entity)

    return get


def add_platform_routes(app: FastAPI):
    """Dynamically generate and add platform-level endpoint handlers to the API."""
    for resource, database_model in PLATFORM_MODELS.items():
        request_model = derive_request_model(database_model=database_model)
        response_model = derive_response_model(database_model=database_model)

        app.add_api_route(
            f"/{resource}",
            _define_create_handler(
                database_model=database_model,
                request_model=request_model,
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
