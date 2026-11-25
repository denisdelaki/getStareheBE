"""ContextVar storage for request-scoped tenant, trace, and user state."""

import contextvars
from typing import Any

_active_tenant_id: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "active_tenant_id", default=None
)
_active_trace_id: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "active_trace_id", default=None
)
_active_user_context: contextvars.ContextVar[dict[str, Any] | None] = contextvars.ContextVar(
    "active_user_context", default=None
)


def set_active_tenant_id(tenant_id: str | None) -> None:
    _active_tenant_id.set(tenant_id)


def get_active_tenant_id() -> str | None:
    return _active_tenant_id.get()


def set_active_trace_id(trace_id: str | None) -> None:
    _active_trace_id.set(trace_id)


def get_active_trace_id() -> str | None:
    return _active_trace_id.get()


def set_active_user_context(context: dict[str, Any] | None) -> None:
    _active_user_context.set(context)


def get_active_user_context() -> dict[str, Any] | None:
    return _active_user_context.get()


def clear_context() -> None:
    _active_tenant_id.set(None)
    _active_trace_id.set(None)
    _active_user_context.set(None)
