import logging

from interlace.api.models import derive_response_model
from interlace.api.platform import add_platform_routes
from interlace.api.tenant import add_tenant_routes

logger = logging.getLogger(__name__)

__all__ = (
    "add_platform_routes",
    "add_tenant_routes",
    "derive_response_model",
)
