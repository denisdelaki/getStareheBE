"""CI script to validate and diff generated OpenAPI 3.1 schema against approved contract specs."""

import sys
from pathlib import Path
import yaml


def check_schema_drift() -> int:
    schema_path = Path("schema.yaml")
    if not schema_path.exists():
        print("ERROR: schema.yaml not found. Run 'python backend/manage.py spectacular --file schema.yaml' first.", file=sys.stderr)
        return 1

    with open(schema_path, "r", encoding="utf-8") as f:
        generated = yaml.safe_load(f)

    openapi_version = generated.get("openapi", "")
    if not openapi_version.startswith("3.1"):
        print(f"ERROR: Expected OpenAPI 3.1.x, but generated schema specifies '{openapi_version}'.", file=sys.stderr)
        return 1

    generated_paths = generated.get("paths", {})

    # Approved thin vertical slice and foundation routes
    required_routes = [
        ("/api/v1/public/rooms", "get"),
        ("/api/v1/public/rooms/{slug}", "get"),
        ("/api/v1/public/tenant/config", "get"),
        ("/api/v1/public/tenant/theme", "get"),
        ("/api/v1/admin/rooms/types", "get"),
        ("/api/v1/member/profile", "get"),
        ("/api/v1/member/profile", "patch"),
        ("/api/v1/platform/tenants", "get"),
        ("/api/v1/platform/tenants/{tenant_id}", "get"),
        ("/api/v1/platform/tenants/{tenant_id}/status", "patch"),
        ("/api/v1/platform/plans", "get"),
        ("/auth/member/login", "post"),
        ("/auth/member/logout", "post"),
        ("/auth/member/session", "get"),
        ("/auth/admin/login", "post"),
        ("/auth/admin/logout", "post"),
        ("/auth/admin/session", "get"),
        ("/auth/platform/login", "post"),
        ("/auth/platform/logout", "post"),
        ("/auth/platform/session", "get"),
    ]

    missing = []
    for path, method in required_routes:
        if path not in generated_paths:
            missing.append(f"Missing path: {method.upper()} {path}")
        elif method not in generated_paths[path]:
            missing.append(f"Missing method: {method.upper()} on {path}")

    if missing:
        print("Contract Drift Detected! The following approved endpoints are missing from schema.yaml:", file=sys.stderr)
        for m in missing:
            print(f"  - {m}", file=sys.stderr)
        return 1

    print("OpenAPI 3.1 Contract Diff Verification Successful:")
    print(f"  - Specification version: {openapi_version}")
    print(f"  - Total paths in schema: {len(generated_paths)}")
    print(f"  - Required slice & foundation endpoints validated: {len(required_routes)}/{len(required_routes)}")
    return 0


if __name__ == "__main__":
    sys.exit(check_schema_drift())
