"""Tests for PostgreSQL Row-Level Security (RLS) SQL generation and connection isolation."""

import uuid

import pytest
from django.db import connection

from core.tenancy.rls import get_disable_rls_sql, get_enable_rls_sql, set_db_tenant_context


def test_rls_sql_generation() -> None:
    sql = get_enable_rls_sql("catalog_room_types")
    assert "ENABLE ROW LEVEL SECURITY" in sql
    assert "FORCE ROW LEVEL SECURITY" in sql
    assert "catalog_room_types_tenant_isolation_policy" in sql
    assert "current_setting('app.tenant_id', true)" in sql

    disable_sql = get_disable_rls_sql("catalog_room_types")
    assert "DISABLE ROW LEVEL SECURITY" in disable_sql


@pytest.mark.django_db
def test_connection_reuse_resets_tenant_setting() -> None:
    """Verifies sequential transactions on the same connection do not leak tenant state."""
    tenant_1 = str(uuid.uuid4())
    tenant_2 = str(uuid.uuid4())

    # Simulate Request 1
    set_db_tenant_context(tenant_1)
    with connection.cursor() as cursor:
        if connection.vendor == "postgresql":
            cursor.execute("SELECT current_setting('app.tenant_id', true)")
            val = cursor.fetchone()[0]
            assert val == tenant_1

    # End of Request 1 cleanup
    set_db_tenant_context(None)
    with connection.cursor() as cursor:
        if connection.vendor == "postgresql":
            cursor.execute("SELECT current_setting('app.tenant_id', true)")
            val = cursor.fetchone()[0]
            assert val == ""

    # Simulate Request 2
    set_db_tenant_context(tenant_2)
    with connection.cursor() as cursor:
        if connection.vendor == "postgresql":
            cursor.execute("SELECT current_setting('app.tenant_id', true)")
            val = cursor.fetchone()[0]
            assert val == tenant_2

    # End of Request 2 cleanup
    set_db_tenant_context(None)
