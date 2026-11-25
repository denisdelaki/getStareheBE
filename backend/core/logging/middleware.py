"""Request trace and correlation middleware."""

import uuid
from collections.abc import Callable

from django.http import HttpRequest, HttpResponse

from core.tenancy.context import clear_context, set_active_trace_id


class RequestTraceMiddleware:
    """Extracts or generates request trace_id and binds it to context."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        # Honor upstream incoming X-Request-ID or generate new UUID
        trace_id = request.headers.get("X-Request-ID") or f"req_{uuid.uuid4().hex[:16]}"
        request.trace_id = trace_id  # type: ignore[attr-defined]
        set_active_trace_id(trace_id)

        try:
            response = self.get_response(request)
            response["X-Request-ID"] = trace_id
            return response
        finally:
            clear_context()
