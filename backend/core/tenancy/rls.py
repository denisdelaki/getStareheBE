"""PostgreSQL Row-Level Security (RLS) SQL generators and runtime helpers."""

from django.db import connection


def get_enable_rls_sql(table_name: str) -> str:
    """Returns SQL to enable and force Row-Level Security on a tenant table."""
    return f"""
    ALTER TABLE "{table_name}" ENABLE ROW LEVEL SECURITY;
    ALTER TABLE "{table_name}" FORCE ROW LEVEL SECURITY;
    DROP POLICY IF EXISTS "{table_name}_tenant_isolation_policy" ON "{table_name}";
    CREATE POLICY "{table_name}_tenant_isolation_policy" ON "{table_name}"
        FOR ALL
        USING (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid)
        WITH CHECK (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid);
    """


def get_disable_rls_sql(table_name: str) -> str:
    """Returns SQL to drop the RLS policy and disable RLS."""
    return f"""
    DROP POLICY IF EXISTS "{table_name}_tenant_isolation_policy" ON "{table_name}";
    ALTER TABLE "{table_name}" NO FORCE ROW LEVEL SECURITY;
    ALTER TABLE "{table_name}" DISABLE ROW LEVEL SECURITY;
    """


def set_db_tenant_context(tenant_id: str | None) -> None:
    """
    Sets the transaction-local 'app.tenant_id' configuration variable in PostgreSQL.
    is_local=true ensures the setting is automatically reset when the transaction ends,
    preventing setting leakage in PgBouncer transaction pooling mode.
    """
    if connection.vendor != "postgresql":
        return

    with connection.cursor() as cursor:
        if tenant_id:
            cursor.execute("SELECT set_config('app.tenant_id', %s, true)", [str(tenant_id)])
        else:
            cursor.execute("SELECT set_config('app.tenant_id', '', true)")
