"""Idempotency service using Redis distributed locks and 24-hour response replay cache."""

import hashlib
import json
import logging
from typing import Any

from django.core.cache import cache
from django.http import HttpRequest, HttpResponse

from core.errors.catalog import IdempotencyConflictError

logger = logging.getLogger("starehe.idempotency")

IDEMPOTENCY_LOCK_PREFIX = "starehe:idempotency:lock:"
IDEMPOTENCY_RESP_PREFIX = "starehe:idempotency:resp:"
LOCK_TIMEOUT_SECONDS = 30
RESPONSE_CACHE_TTL_SECONDS = 86400  # 24 hours


def compute_request_hash(request: HttpRequest) -> str:
    """Computes a SHA-256 fingerprint of the HTTP request method, path, and body."""
    hasher = hashlib.sha256()
    method = request.method or ""
    hasher.update(method.encode("utf-8"))
    path = request.path or ""
    hasher.update(path.encode("utf-8"))
    try:
        body = request.body
        hasher.update(body)
    except Exception:
        logger.debug("Could not read request body for idempotency hash calculation")
    return hasher.hexdigest()


class IdempotencyManager:
    """Coordinates distributed locking and response caching for idempotent operations."""

    def __init__(self, tenant_id: str, idempotency_key: str):
        self.tenant_id = tenant_id or "global"
        self.key = idempotency_key
        self.lock_cache_key = f"{IDEMPOTENCY_LOCK_PREFIX}{self.tenant_id}:{self.key}"
        self.resp_cache_key = f"{IDEMPOTENCY_RESP_PREFIX}{self.tenant_id}:{self.key}"

    def check_or_lock(self, request_hash: str) -> tuple[dict[str, Any] | None, bool]:
        """
        Checks for an existing completed response or acquires an in-flight lock.
        Returns:
            (cached_response_dict, lock_acquired)
        Raises:
            IdempotencyConflictError: If payload differs or concurrent request is in-flight.
        """
        # 1. Check if a completed response exists
        cached = cache.get(self.resp_cache_key)
        if cached:
            cached_data = json.loads(cached) if isinstance(cached, str) else cached
            if cached_data.get("request_hash") != request_hash:
                raise IdempotencyConflictError(
                    detail="Idempotency-Key has already been used with a different request payload."
                )
            return cached_data, False

        # 2. Acquire Redis distributed lock (prevent duplicate concurrent in-flight executions)
        # cache.add only sets if key does not exist
        acquired = cache.add(self.lock_cache_key, request_hash, timeout=LOCK_TIMEOUT_SECONDS)
        if not acquired:
            # Another identical request is currently being processed
            raise IdempotencyConflictError(
                detail="A request with this Idempotency-Key is currently in-flight."
            )

        return None, True

    def store_response(self, request_hash: str, response: HttpResponse) -> None:
        """Stores completed response in Redis with 24-hour TTL and releases in-flight lock."""
        # Never persist one-time codes or other explicitly non-cacheable responses.
        if response.status_code < 500 and "no-store" not in response.get("Cache-Control", ""):
            if hasattr(response, "render") and callable(getattr(response, "render", None)):
                if not getattr(response, "is_rendered", True):
                    resp_obj: Any = response
                    if not getattr(resp_obj, "accepted_renderer", None):
                        from rest_framework.renderers import JSONRenderer

                        resp_obj.accepted_renderer = JSONRenderer()
                        resp_obj.accepted_media_type = "application/json"
                        resp_obj.renderer_context = {}
                    response.render()

            content = response.content.decode("utf-8") if hasattr(response, "content") else ""
            cached_payload = {
                "status_code": response.status_code,
                "content": content,
                "content_type": response.get("Content-Type", "application/json"),
                "request_hash": request_hash,
            }
            cache.set(
                self.resp_cache_key,
                json.dumps(cached_payload),
                timeout=RESPONSE_CACHE_TTL_SECONDS,
            )

        # Release in-flight lock
        cache.delete(self.lock_cache_key)

    def release_lock(self) -> None:
        """Releases the in-flight lock in case of uncaught exceptions."""
        cache.delete(self.lock_cache_key)
