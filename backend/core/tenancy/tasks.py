"""Celery task helpers ensuring explicit tenant binding for all background jobs."""

import functools
from collections.abc import Callable
from typing import Any, TypeVar

from core.tenancy.context import clear_context, set_active_tenant_id
from core.tenancy.rls import set_db_tenant_context

F = TypeVar("F", bound=Callable[..., Any])


def tenant_task[F: Callable[..., Any]](func: F) -> F:
    """
    Decorator for Celery tasks requiring explicit multi-tenant binding.
    Every tenant task MUST receive 'tenant_id' as a keyword argument.
    Binds tenant to ContextVar and PostgreSQL RLS session setting before task execution,
    and cleans up context upon completion.
    """

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        tenant_id = kwargs.get("tenant_id")
        if not tenant_id:
            raise ValueError(f"Celery task {func.__name__} failed: 'tenant_id' is mandatory.")

        set_active_tenant_id(str(tenant_id))
        set_db_tenant_context(str(tenant_id))

        try:
            return func(*args, **kwargs)
        finally:
            clear_context()
            set_db_tenant_context(None)

    return wrapper  # type: ignore[return-value]
