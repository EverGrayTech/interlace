import logging
from collections.abc import Awaitable, Callable
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError

logger = logging.getLogger(__name__)


async def create_or_conflict(operation: Callable[[], Awaitable[Any]]) -> Any:
    """Run a create operation, translating constraint violations to HTTP 409."""
    try:
        return await operation()
    except IntegrityError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Entity conflicts with existing data.",
        ) from error


async def get_or_not_found(operation: Callable[[], Awaitable[Any]]) -> Any:
    """Run a get operation, translating a missing entity to HTTP 404."""
    try:
        return await operation()
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
