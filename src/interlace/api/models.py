import logging
from datetime import datetime
from functools import cache
from uuid import UUID

from pydantic import BaseModel, ConfigDict, create_model
from sqlalchemy.inspection import inspect

from interlace import database

logger = logging.getLogger(__name__)

PLATFORM_MODELS = {cls.type: cls for cls in database.PlatformBase.__subclasses__()}
TENANT_MODELS = {cls.type: cls for cls in database.TenantBase.__subclasses__()}

_DATABASE_MODELS = {
    **PLATFORM_MODELS,
    **TENANT_MODELS,
}

_SERVER_MANAGED_FIELDS = {"id", "created_at", "created_by_id"}


class RequestModel(BaseModel):
    """Universal base-class for all API creation payloads."""


class ResponseModel(BaseModel):
    """Universal base-class for all API responses."""

    id: UUID
    created_at: datetime
    name: str | None


@cache
def derive_request_model(
    database_model: database.PlatformBase | database.TenantBase,
) -> BaseModel:
    """Create an API Request (create payload) model from the database model."""
    fields = {}

    for column in inspect(database_model).columns:
        if column.key in _SERVER_MANAGED_FIELDS:
            continue

        _type = column.type.python_type
        fields[column.key] = (_type | None, None) if column.nullable else (_type, ...)

    return create_model(
        f"{database_model.__name__}Request",
        __base__=RequestModel,
        __config__=ConfigDict(extra="forbid"),
        **fields,
    )


@cache
def derive_response_model(
    database_model: database.PlatformBase | database.TenantBase,
) -> BaseModel:
    """Create an API Response model dynamically from the database model."""
    fields = {
        "type": (str, ...),
    }

    inspected = inspect(database_model)

    for column in inspected.columns:
        if column.foreign_keys:
            continue

        _type = column.type.python_type
        fields[column.key] = (_type | None, None) if column.nullable else (_type, ...)

    for relationship in inspected.relationships:
        _type = derive_response_model(database_model=relationship.mapper.class_)
        if relationship.uselist:
            fields[relationship.key] = (list[_type], [])
        else:
            # Many-to-one links may be NULL (e.g. a nullable foreign key).
            fields[relationship.key] = (_type | None, None)

    return create_model(
        f"{database_model.__name__}Response",
        __base__=ResponseModel,
        __config__=ConfigDict(from_attributes=True),
        **fields,
    )
