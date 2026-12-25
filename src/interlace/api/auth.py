import logging
import os
from typing import Annotated
from uuid import UUID

from clerk_backend_api import AuthenticateRequestOptions, authenticate_request
from fastapi import Depends, HTTPException, Request, status

from interlace import database

logger = logging.getLogger(__name__)


async def get_user_role(user: database.User, tenant: UUID) -> database.Role:
    """Get the user's role within the tenant."""
    memberships = await database.Membership.find(tenant=tenant, user_id=user.id)
    if not memberships:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User is not a member of this tenant.",
        )

    # Memberships are unique per user, so there is at most one.
    return memberships[0].role


def require_clerk_id(request: Request) -> str:
    """Get the signed-in user's Clerk ID, or raise 401 if nobody is signed in."""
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
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=state.reason.name if state.reason else "unauthorized",
        )

    return state.payload["sub"]


async def require_user(
    clerk_id: Annotated[str, Depends(require_clerk_id)],
) -> database.User:
    """Get the signed-in User, or raise 403 if they aren't registered."""
    user = await database.User.get_by_clerk_id(clerk_id=clerk_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User is not registered.",
        )
    return user
