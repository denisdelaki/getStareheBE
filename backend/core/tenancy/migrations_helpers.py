"""Django migration operation to apply PostgreSQL Row-Level Security."""

from django.db.migrations.operations.base import Operation

from core.tenancy.rls import get_disable_rls_sql, get_enable_rls_sql


class EnableTenantRLS(Operation):
    """
    Migration operation that enables and forces PostgreSQL RLS on a table
    with an isolation policy checking 'app.tenant_id'.
    """

    reduces_to_sql = True
    reversible = True

    def __init__(self, table_name: str) -> None:
        self.table_name = table_name

    def deconstruct(self) -> tuple[str, list[object], dict[str, object]]:
        return (
            self.__class__.__name__,
            [],
            {"table_name": self.table_name},
        )

    def state_forwards(self, app_label: str, state: object) -> None:
        pass

    def database_forwards(
        self, app_label: str, schema_editor: object, from_state: object, to_state: object
    ) -> None:
        if schema_editor.connection.vendor == "postgresql":  # type: ignore[attr-defined]
            schema_editor.execute(get_enable_rls_sql(self.table_name))  # type: ignore[attr-defined]

    def database_backwards(
        self, app_label: str, schema_editor: object, from_state: object, to_state: object
    ) -> None:
        if schema_editor.connection.vendor == "postgresql":  # type: ignore[attr-defined]
            schema_editor.execute(get_disable_rls_sql(self.table_name))  # type: ignore[attr-defined]

    def describe(self) -> str:
        return f"Enable Row-Level Security on table {self.table_name}"
