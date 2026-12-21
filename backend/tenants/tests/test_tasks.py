"""Tests verifying Celery tenant task decorator and context isolation."""

import uuid
from collections.abc import Generator

import pytest

from core.tenancy.context import clear_context, get_active_tenant_id
from core.tenancy.tasks import tenant_task


@pytest.fixture(autouse=True)
def clean_ctx() -> Generator[None, None, None]:
    clear_context()
    yield
    clear_context()


@pytest.mark.django_db
def test_tenant_task_binds_and_cleans_up_context() -> None:
    task_tenant_id = str(uuid.uuid4())
    captured_tenant_id = None

    @tenant_task
    def sample_background_job(arg1: str, tenant_id: str) -> str:
        nonlocal captured_tenant_id
        captured_tenant_id = get_active_tenant_id()
        return f"result-{arg1}"

    result = sample_background_job("hello", tenant_id=task_tenant_id)

    assert result == "result-hello"
    assert captured_tenant_id == task_tenant_id
    # Context must be cleaned up after task execution
    assert get_active_tenant_id() is None


def test_tenant_task_raises_loudly_when_tenant_id_missing() -> None:
    @tenant_task
    def sample_job(tenant_id: str | None = None) -> None:
        pass

    with pytest.raises(ValueError, match="'tenant_id' is mandatory"):
        sample_job()
