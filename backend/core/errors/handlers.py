"""Custom DRF exception handler standardizing RFC 9457-aligned error envelopes."""

import logging
from typing import Any

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

from core.errors.catalog import ErrorCode
from core.tenancy.context import get_active_trace_id

logger = logging.getLogger("starehe.errors")

HTTP_STATUS_CODE_MAP = {
    status.HTTP_400_BAD_REQUEST: ErrorCode.VALIDATION_ERROR,
    status.HTTP_401_UNAUTHORIZED: ErrorCode.NOT_AUTHENTICATED,
    status.HTTP_403_FORBIDDEN: ErrorCode.PERMISSION_DENIED,
    status.HTTP_404_NOT_FOUND: ErrorCode.NOT_FOUND,
    status.HTTP_409_CONFLICT: ErrorCode.CONFLICT,
    status.HTTP_412_PRECONDITION_FAILED: ErrorCode.PRECONDITION_FAILED,
    status.HTTP_429_TOO_MANY_REQUESTS: ErrorCode.RATE_LIMITED,
    status.HTTP_500_INTERNAL_SERVER_ERROR: ErrorCode.INTERNAL_ERROR,
}


def custom_exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    """
    Wraps DRF and Django exceptions in the getStarehe RFC 9457 error envelope:
    {
        "error": {
            "code": "ERROR_CODE",
            "message": "Human readable summary",
            "fields": [{"path": "field", "code": "INVALID", "message": "..."}],
            "traceId": "trace_xxx"
        }
    }
    """
    response = exception_handler(exc, context)
    trace_id = get_active_trace_id() or "unknown_trace"

    if response is not None:
        # If the exception is a security revocation (e.g. TENANT_MISMATCH), prevent
        # transaction rollback from discarding the session revocation.
        detail_val = getattr(exc, "detail", "")
        if detail_val == "TENANT_MISMATCH" or str(exc) == "TENANT_MISMATCH":
            from django.db import transaction

            try:
                transaction.set_rollback(False)
            except Exception:
                logger.debug("Failed to reset transaction rollback", exc_info=True)

        # Derive error code
        explicit_code = getattr(exc, "default_code", None)
        if hasattr(exc, "get_codes"):
            codes = exc.get_codes()
            if isinstance(codes, str):
                explicit_code = codes
            elif isinstance(codes, dict) and "code" in codes:
                explicit_code = str(codes["code"])

        if explicit_code and str(explicit_code).isupper():
            error_code = str(explicit_code)
        elif str(detail_val).isupper():
            error_code = str(detail_val)
        else:
            error_code = HTTP_STATUS_CODE_MAP.get(response.status_code, ErrorCode.VALIDATION_ERROR)

        # Extract message and field-level validation errors
        fields: list[dict[str, str]] = getattr(exc, "fields", [])
        message = "An error occurred."

        if isinstance(response.data, dict):
            if "detail" in response.data:
                message = str(response.data["detail"])
            elif "message" in response.data:
                message = str(response.data["message"])

            for k, v in response.data.items():
                if k not in ["detail", "message", "error"]:
                    err_msg = str(v[0]) if isinstance(v, list) and v else str(v)
                    fields.append(
                        {
                            "path": k,
                            "code": "INVALID",
                            "message": err_msg,
                        }
                    )
        elif isinstance(response.data, list):
            message = str(response.data[0]) if response.data else "Validation error."
        elif isinstance(response.data, str):
            message = response.data

        response.data = {
            "error": {
                "code": error_code,
                "message": message,
                "fields": fields,
                "traceId": trace_id,
            }
        }
        return response

    return None
