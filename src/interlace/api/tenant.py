import logging
from typing import Callable
from uuid import UUID

from fastapi import FastAPI, status

from interlace import database
from interlace.api.models import TENANT_MODELS, derive_response_model

logger = logging.getLogger(__name__)


def _define_create_handler(model: database.TenantBase) -> Callable:
    """Create the handler to support creating new instances of the database model."""

    async def create(tenant: UUID, **kwargs):
        return await model.create(**kwargs, tenant=tenant)

    return create


def _define_find_handler(model: database.TenantBase) -> Callable:
    """Create the handler to support finding instances of the database model."""

    async def find(tenant: UUID):
        return await model.find(tenant=tenant)

    return find


def _define_get_handler(model: database.TenantBase) -> Callable:
    """Create the handler to support getting a single instance of the database model."""

    async def get(id: UUID, tenant: UUID):
        return await model(id, tenant=tenant)

    return get


def add_tenant_routes(app: FastAPI):
    """Dynamically generate and add tenant-specific endpoint handlers to the API."""
    for resource, model in TENANT_MODELS.items():
        app.add_api_route(
            f"/tenants/{{tenant}}/{resource}",
            _define_create_handler(model=model),
            methods=["POST"],
            response_model=derive_response_model(model=model),
            status_code=status.HTTP_201_CREATED,
            name=f"create_tenant_{resource}",
        )

        app.add_api_route(
            f"/tenants/{{tenant}}/{resource}",
            _define_find_handler(model=model),
            methods=["GET"],
            response_model=list[derive_response_model(model=model)],
            name=f"find_tenant_{resource}",
        )

        app.add_api_route(
            f"/tenants/{{tenant}}/{resource}/{{id}}",
            _define_get_handler(model=model),
            methods=["GET"],
            response_model=derive_response_model(model=model),
            name=f"get_tenant_{resource}",
        )
