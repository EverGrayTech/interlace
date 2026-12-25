import logging
from typing import Annotated, Callable
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, status

from interlace import database
from interlace.api.auth import require_user
from interlace.api.handlers import create_or_conflict, get_or_not_found
from interlace.api.models import (
    TENANT_MODELS,
    RequestModel,
    ResponseModel,
    derive_request_model,
    derive_response_model,
)

logger = logging.getLogger(__name__)


def _define_create_handler(
    database_model: database.TenantBase,
    request_model: RequestModel,
    response_model: ResponseModel,
) -> Callable:
    """Create the handler to support creating new instances of the database model."""

    async def create(
        user_id: Annotated[str, Depends(require_user)],
        tenant: UUID,
        payload: request_model,
    ):
        user = await database.User.get_by_clerk_id(user_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User is not registered.",
            )

        kwargs = payload.model_dump()
        kwargs["created_by_id"] = user.id

        entity = await create_or_conflict(
            lambda: database_model.create(tenant=tenant, **kwargs),
        )
        return response_model.model_validate(entity)

    return create


def _define_find_handler(
    database_model: database.TenantBase,
    response_model: ResponseModel,
) -> Callable:
    """Create the handler to support finding instances of the database model."""

    async def find(
        user_id: Annotated[str, Depends(require_user)],
        tenant: UUID,
    ):
        return [
            response_model.model_validate(i)
            for i in await database_model.find(tenant=tenant)
        ]

    return find


def _define_get_handler(
    database_model: database.TenantBase,
    response_model: ResponseModel,
) -> Callable:
    """Create the handler to support getting a single instance of the database model."""

    async def get(
        user_id: Annotated[str, Depends(require_user)],
        tenant: UUID,
        id: UUID,
    ):
        entity = await get_or_not_found(
            lambda: database_model.get(tenant=tenant, id=id),
        )
        return response_model.model_validate(entity)

    return get


def add_tenant_routes(app: FastAPI):
    """Dynamically generate and add tenant-specific endpoint handlers to the API."""
    for resource, database_model in TENANT_MODELS.items():
        request_model = derive_request_model(database_model=database_model)
        response_model = derive_response_model(database_model=database_model)

        app.add_api_route(
            f"/tenants/{{tenant}}/{resource}",
            _define_create_handler(
                database_model=database_model,
                request_model=request_model,
                response_model=response_model,
            ),
            methods=["POST"],
            response_model=response_model,
            status_code=status.HTTP_201_CREATED,
            name=f"create_tenant_{resource}",
        )

        app.add_api_route(
            f"/tenants/{{tenant}}/{resource}",
            _define_find_handler(
                database_model=database_model,
                response_model=response_model,
            ),
            methods=["GET"],
            response_model=list[response_model],
            name=f"find_tenant_{resource}",
        )

        app.add_api_route(
            f"/tenants/{{tenant}}/{resource}/{{id}}",
            _define_get_handler(
                database_model=database_model,
                response_model=response_model,
            ),
            methods=["GET"],
            response_model=response_model,
            name=f"get_tenant_{resource}",
        )
