import logging
import os
from typing import Callable

import requests
from clerk_backend_api import Clerk

from interlace.api.models import derive_response_model
from interlace.api.platform import add_platform_routes
from interlace.api.tenant import add_tenant_routes

logger = logging.getLogger(__name__)

__all__ = (
    "add_platform_routes",
    "add_tenant_routes",
    "derive_response_model",
)


def _request(method: Callable, url: str, user_id: str, **kwargs) -> requests.Response:
    """Make a request to the API service with the proper headers."""
    with Clerk(bearer_auth=os.environ["CLERK_SECRET_KEY"]) as clerk:
        session = clerk.sessions.create(request={"user_id": user_id})
        token = clerk.sessions.create_token(session_id=session.id)

        return method(url, headers={"Authorization": f"Bearer {token.jwt}"}, **kwargs)


def delete(url: str, user_id: str, **kwargs) -> requests.Response:
    """Make a delete request to the API service with the proper headers."""
    return _request(requests.delete, url=url, user_id=user_id, **kwargs)


def get(url: str, user_id: str, **kwargs) -> requests.Response:
    """Make a get request to the API service with the proper headers."""
    return _request(requests.get, url=url, user_id=user_id, **kwargs)


def patch(url: str, user_id: str, **kwargs) -> requests.Response:
    """Make a patch request to the API service with the proper headers."""
    return _request(requests.patch, url=url, user_id=user_id, **kwargs)


def post(url: str, user_id: str, **kwargs) -> requests.Response:
    """Make a post request to the API service with the proper headers."""
    return _request(requests.post, url=url, user_id=user_id, **kwargs)


def put(url: str, user_id: str, **kwargs) -> requests.Response:
    """Make a put request to the API service with the proper headers."""
    return _request(requests.put, url=url, user_id=user_id, **kwargs)
