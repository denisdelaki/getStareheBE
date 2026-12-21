"""Tests verifying Celery tenant task decorator and context isolation."""

import uuid
from collections.abc import Generator

import pytest
from django.db import connection

from core.tenancy.context import clear_context, get_active_tenant_id
from core.tenancy.tasks import tenant_task


@pytest.fixture(autouse=True)
def clean_ctx() -> Generator[None, None, None]:
    clear_context()
    yield
    clear_context()


def _get_pg_tenant_setting() -> str | None:
    if connection.vendor != "postgresql":
        return None
    with connection.cursor() as cursor:
        cursor.execute("SELECT current_setting('app.tenant_id', true)")
        return str(cursor.fetchone()[0])


@pytest.mark.django_db
def test_tenant_task_binds_and_cleans_up_context() -> None:
    task_tenant_id = str(uuid.uuid4())
    captured_tenant_id = None
    captured_db_tenant_id = None

    @tenant_task
    def sample_background_job(arg1: str, tenant_id: str) -> str:
        nonlocal captured_tenant_id, captured_db_tenant_id
        captured_tenant_id = get_active_tenant_id()
        captured_db_tenant_id = _get_pg_tenant_setting()
        return f"result-{arg1}"

    result = sample_background_job("hello", tenant_id=task_tenant_id)

    assert result == "result-hello"
    assert captured_tenant_id == task_tenant_id
    if connection.vendor == "postgresql":
        assert captured_db_tenant_id == task_tenant_id
        assert _get_pg_tenant_setting() == ""
    # Context must be cleaned up after task execution
    assert get_active_tenant_id() is None


@pytest.mark.django_db
def test_tenant_task_cleans_up_context_on_exception() -> None:
    task_tenant_id = str(uuid.uuid4())

    @tenant_task
    def failing_job(tenant_id: str) -> None:
        assert get_active_tenant_id() == task_tenant_id
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError, match="boom"):
        failing_job(tenant_id=task_tenant_id)

    assert get_active_tenant_id() is None
    if connection.vendor == "postgresql":
        assert _get_pg_tenant_setting() == ""


def test_tenant_task_raises_loudly_when_tenant_id_missing() -> None:
    @tenant_task
    def sample_job(tenant_id: str | None = None) -> None:
        pass

    with pytest.raises(ValueError, match="'tenant_id' is mandatory"):
        sample_job()
