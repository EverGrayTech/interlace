import logging
import os

from clerk_backend_api import AuthenticateRequestOptions, authenticate_request
from fastapi import HTTPException, Request

logger = logging.getLogger(__name__)


def require_user(request: Request) -> str:
    """Raise an exception if the user isn't signed in."""
    parties = os.environ.get("CLERK_AUTHORIZED_PARTIES")

    state = authenticate_request(
        request,
        AuthenticateRequestOptions(
            secret_key=os.environ["CLERK_SECRET_KEY"],
            jwt_key=os.environ.get("CLERK_JWT_KEY"),
            authorized_parties=parties.split(",") if parties else None,
            accepts_token=["session_token"],
        ),
    )

    if not state.is_signed_in:
        raise HTTPException(
            status_code=401,
            detail=state.reason.name if state.reason else "unauthorized",
        )

    return state.payload["sub"]
