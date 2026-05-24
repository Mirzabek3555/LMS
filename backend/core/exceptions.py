"""Global exception handler and custom API exceptions."""
import logging

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    """Unified error response format for all API errors."""
    response = exception_handler(exc, context)

    if response is not None:
        error_data = {
            "status": "error",
            "code": response.status_code,
            "message": _extract_message(response.data),
            "detail": response.data,
        }
        response.data = error_data
        return response

    # Handle Django/DB exceptions not caught by DRF
    if isinstance(exc, DjangoValidationError):
        return Response(
            {"status": "error", "code": 400, "message": str(exc), "detail": exc.messages},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if isinstance(exc, IntegrityError):
        logger.error("IntegrityError: %s", exc)
        return Response(
            {"status": "error", "code": 409, "message": "Data conflict.", "detail": str(exc)},
            status=status.HTTP_409_CONFLICT,
        )

    # Unhandled — 500
    logger.exception("Unhandled exception in view %s: %s", context.get("view"), exc)
    return Response(
        {"status": "error", "code": 500, "message": "Internal server error."},
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )


def _extract_message(data):
    if isinstance(data, dict):
        for key in ("detail", "non_field_errors", "message"):
            if key in data:
                val = data[key]
                return str(val[0]) if isinstance(val, list) else str(val)
        # Return first field error
        first_key = next(iter(data))
        val = data[first_key]
        return f"{first_key}: {val[0] if isinstance(val, list) else val}"
    if isinstance(data, list):
        return str(data[0])
    return str(data)


class ServiceUnavailableError(APIException):
    status_code = 503
    default_detail = "Service temporarily unavailable."
    default_code = "service_unavailable"


class PaymentRequiredError(APIException):
    status_code = 402
    default_detail = "Payment required."
    default_code = "payment_required"


class ForbiddenResourceError(APIException):
    status_code = 403
    default_detail = "You do not have permission to access this resource."
    default_code = "forbidden"
