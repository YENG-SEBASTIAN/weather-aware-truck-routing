from typing import Any

from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler


class ExternalServiceError(APIException):
    status_code = status.HTTP_502_BAD_GATEWAY
    default_detail = "An external service failed to respond correctly."
    default_code = "external_service_error"


class ServiceNotConfigured(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "A required external service is not configured on the server."
    default_code = "service_not_configured"


class LocationNotFound(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "No location matched the search text."
    default_code = "location_not_found"


class RouteNotFound(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "No drivable route was found between these locations."
    default_code = "route_not_found"


class FeatureNotImplemented(APIException):
    status_code = status.HTTP_501_NOT_IMPLEMENTED
    default_detail = "This feature is not implemented yet."
    default_code = "not_implemented"


def api_exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    response = exception_handler(exc, context)
    if response is None:
        # Unhandled: let Django return a 500.
        return None

    if isinstance(exc, ValidationError):
        body = {
            "code": "validation_error",
            "message": "The request contains invalid fields.",
            "details": response.data,
        }
    else:
        detail = getattr(exc, "detail", None)
        code = getattr(exc, "default_code", "error")
        if hasattr(detail, "code") and detail.code:
            code = detail.code
        body = {"code": code, "message": str(detail) if detail else str(exc), "details": None}

    response.data = {"error": body}
    return response
