import logging
from contextlib import suppress
from functools import cache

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


@cache
def derive_response_model(
    model: database.PlatformBase | database.TenantBase,
) -> BaseModel:
    """Create an API Response model dynamically from the database model."""
    fields = {
        "type": (str, ...),
    }

    for column in inspect(model).columns:
        key = column.key
        _type = column.type.python_type

        with suppress(StopIteration):
            table = next(iter(column.foreign_keys)).target_table_key.rsplit(".", 1)[-1]
            _type = derive_response_model(model=_DATABASE_MODELS[table])

        fields[key] = (_type | None, None) if column.nullable else (_type, ...)

    return create_model(
        f"{model.__name__}Response",
        __config__=ConfigDict(from_attributes=True),
        **fields,
    )
