"""Middleware enforcing Idempotency-Key guarantees for mutating API requests."""

from collections.abc import Callable

from django.http import HttpRequest, HttpResponse

from core.errors.catalog import IdempotencyConflictError
from core.idempotency.services import IdempotencyManager, compute_request_hash
from core.tenancy.context import get_active_tenant_id

IDEMPOTENCY_HEADER = "HTTP_IDEMPOTENCY_KEY"
MUTATING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


class IdempotencyMiddleware:
    """
    Inspects Idempotency-Key header on mutating HTTP requests:
    - If present, checks for cached response or acquires 30s distributed lock.
    - If cached response exists and request hash matches, returns cached response
      with 'Idempotent-Replay: true' header.
    - If cached response exists but request hash differs, raises 409 IDEMPOTENCY_CONFLICT.
    - If request is currently in-flight, raises 409 IDEMPOTENCY_CONFLICT.
    - Upon successful execution, caches response for 24 hours.
    """

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if request.method not in MUTATING_METHODS:
            return self.get_response(request)

        idempotency_key = request.META.get(IDEMPOTENCY_HEADER)
        if not idempotency_key:
            return self.get_response(request)

        idempotency_key = idempotency_key.strip()
        if not idempotency_key or len(idempotency_key) > 128:
            raise IdempotencyConflictError(
                detail="Idempotency-Key header must be between 1 and 128 characters."
            )

        tenant_id = get_active_tenant_id() or getattr(request, "tenant_id", None) or "global"
        manager = IdempotencyManager(str(tenant_id), idempotency_key)
        request_hash = compute_request_hash(request)

        cached_resp, lock_acquired = manager.check_or_lock(request_hash)
        if cached_resp:
            resp = HttpResponse(
                content=cached_resp["content"],
                status=cached_resp["status_code"],
                content_type=cached_resp.get("content_type", "application/json"),
            )
            resp["Idempotent-Replay"] = "true"
            return resp

        try:
            response = self.get_response(request)
            manager.store_response(request_hash, response)
            return response
        except Exception:
            manager.release_lock()
            raise
