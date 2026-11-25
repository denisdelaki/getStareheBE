"""Standardized error codes, RFC 9457-aligned structures, and specialized API exceptions."""

from enum import StrEnum

from rest_framework import status
from rest_framework.exceptions import APIException


class ErrorCode(StrEnum):
    """Canonical error codes used in the getStarehe API platform."""

    # 400 Bad Request
    VALIDATION_ERROR = "VALIDATION_ERROR"
    INVALID_FORMAT = "INVALID_FORMAT"
    INVALID_PAYLOAD = "INVALID_PAYLOAD"

    # 401 Unauthorized
    NOT_AUTHENTICATED = "NOT_AUTHENTICATED"
    INVALID_CREDENTIALS = "INVALID_CREDENTIALS"
    SESSION_EXPIRED = "SESSION_EXPIRED"

    # 403 Forbidden
    PERMISSION_DENIED = "PERMISSION_DENIED"
    CAPABILITY_DISABLED = "CAPABILITY_DISABLED"
    TENANT_MISMATCH = "TENANT_MISMATCH"
    TENANT_SUSPENDED = "TENANT_SUSPENDED"
    CSRF_FAILED = "CSRF_FAILED"
    STEP_UP_REQUIRED = "STEP_UP_REQUIRED"

    # 404 Not Found
    NOT_FOUND = "NOT_FOUND"

    # 409 Conflict
    CONFLICT = "CONFLICT"
    IDEMPOTENCY_CONFLICT = "IDEMPOTENCY_CONFLICT"
    ROOM_UNAVAILABLE = "ROOM_UNAVAILABLE"

    # 412 Precondition Failed
    PRECONDITION_FAILED = "PRECONDITION_FAILED"

    # 422 Unprocessable Entity
    UNPROCESSABLE_ENTITY = "UNPROCESSABLE_ENTITY"
    INSUFFICIENT_INVENTORY = "INSUFFICIENT_INVENTORY"
    INVALID_STATE_TRANSITION = "INVALID_STATE_TRANSITION"

    # 428 Precondition Required
    PRECONDITION_REQUIRED = "PRECONDITION_REQUIRED"

    # 429 Too Many Requests
    RATE_LIMITED = "RATE_LIMITED"

    # 500 Internal Error
    INTERNAL_ERROR = "INTERNAL_ERROR"
    INTEGRATION_ERROR = "INTEGRATION_ERROR"


class BaseAPIException(APIException):
    """Base exception providing explicit error code and detail message."""

    status_code: int = status.HTTP_400_BAD_REQUEST
    default_code: str = ErrorCode.VALIDATION_ERROR
    default_detail: str = "A validation error occurred."

    def __init__(
        self,
        detail: str | None = None,
        code: str | None = None,
        fields: list[dict[str, str]] | None = None,
    ) -> None:
        super().__init__(detail=detail or self.default_detail, code=code or self.default_code)
        self.fields = fields or []


class ValidationError(BaseAPIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_code = ErrorCode.VALIDATION_ERROR
    default_detail = "The request payload failed validation."


class CapabilityDisabledError(BaseAPIException):
    status_code = status.HTTP_403_FORBIDDEN
    default_code = ErrorCode.CAPABILITY_DISABLED
    default_detail = "The requested capability is disabled for this property."


class TenantMismatchError(BaseAPIException):
    status_code = status.HTTP_403_FORBIDDEN
    default_code = ErrorCode.TENANT_MISMATCH
    default_detail = "Session does not match the active host tenant."


class NotFoundError(BaseAPIException):
    status_code = status.HTTP_404_NOT_FOUND
    default_code = ErrorCode.NOT_FOUND
    default_detail = "The requested resource was not found."


class ConflictError(BaseAPIException):
    status_code = status.HTTP_409_CONFLICT
    default_code = ErrorCode.CONFLICT
    default_detail = "The request could not be completed due to a resource conflict."


class IdempotencyConflictError(ConflictError):
    default_detail = "Concurrent request with identical idempotency key is currently processing."


class VersionConflictError(ConflictError):
    default_detail = "Resource version conflict detected. Re-fetch resource with fresh ETag."


class RoomUnavailableError(ConflictError):
    default_code = ErrorCode.ROOM_UNAVAILABLE
    default_detail = "Requested room type is sold out for the selected dates."


class PreconditionFailedError(BaseAPIException):
    status_code = status.HTTP_412_PRECONDITION_FAILED
    default_code = ErrorCode.PRECONDITION_FAILED
    default_detail = "Precondition failed: ETag in If-Match does not match current resource state."


class PreconditionRequiredError(BaseAPIException):
    status_code = status.HTTP_428_PRECONDITION_REQUIRED
    default_code = ErrorCode.PRECONDITION_REQUIRED
    default_detail = "An If-Match precondition header is required for this mutating request."


class UnprocessableEntityError(BaseAPIException):
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    default_code = ErrorCode.UNPROCESSABLE_ENTITY
    default_detail = "The request was well-formed but cannot be processed due to semantic errors."

    def __init__(
        self,
        detail: str | None = None,
        field: str | None = None,
        message: str | None = None,
    ) -> None:
        actual_detail = message or detail or self.default_detail
        super().__init__(detail=actual_detail)
        self.field = field


class InvalidStateTransitionError(BaseAPIException):
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    default_code = ErrorCode.INVALID_STATE_TRANSITION
    default_detail = "The requested status transition is not permitted."


class StepUpRequiredError(BaseAPIException):
    status_code = status.HTTP_403_FORBIDDEN
    default_code = ErrorCode.STEP_UP_REQUIRED
    default_detail = "Step-up authentication is required for this sensitive operation."


class RateLimitedError(BaseAPIException):
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    default_code = ErrorCode.RATE_LIMITED
    default_detail = "Rate limit exceeded. Please wait before retrying."

    def __init__(self, retry_after: int = 60, detail: str | None = None) -> None:
        super().__init__(detail=detail or self.default_detail)
        self.wait = retry_after
