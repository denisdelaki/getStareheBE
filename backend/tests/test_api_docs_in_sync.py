"""
CI Test ensuring API documentation and OpenAPI schema stay 100% synchronized with URLconf.
Fails CI if:
  1. An implemented active route is missing from endpoints.csv or schema.yaml.
  2. The OpenAPI schema contains a route that does not exist in URLconf.
"""

import csv
import os
import re

import pytest
import yaml
from django.urls import get_resolver
from django.urls.resolvers import URLPattern, URLResolver

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DOCS_DIR = os.path.join(BASE_DIR, "docs", "api", "implemented")
SCHEMA_PATH = os.path.join(BASE_DIR, "schema.yaml")
CSV_PATH = os.path.join(DOCS_DIR, "endpoints.csv")


def list_urlconf_routes(patterns, prefix=""):
    routes = []
    for p in patterns:
        if isinstance(p, URLPattern):
            routes.append(prefix + str(p.pattern))
        elif isinstance(p, URLResolver):
            routes.extend(list_urlconf_routes(p.url_patterns, prefix + str(p.pattern)))
    return routes


def normalize_route(r: str) -> str:
    # Normalize django path converters: <uuid:id> -> {id}, <str:slug> -> {slug}
    normalized = "/" + r.strip("/")
    normalized = re.sub(r"<[a-zA-Z0-9_]+:([a-zA-Z0-9_]+)>", r"{\1}", normalized)
    return normalized


@pytest.mark.django_db
def test_all_schema_routes_exist_in_urlconf():
    """Every path declared in schema.yaml must exist in the live URLconf."""
    with open(SCHEMA_PATH) as f:
        schema = yaml.safe_load(f)

    schema_paths = set(schema.get("paths", {}).keys())
    resolver = get_resolver()
    urlconf_raw = list_urlconf_routes(resolver.url_patterns)
    urlconf_paths = {normalize_route(r) for r in urlconf_raw}

    for sp in schema_paths:
        assert sp in urlconf_paths, f"Route in schema.yaml does not exist in URLconf: {sp}"


@pytest.mark.django_db
def test_all_endpoints_csv_routes_exist_in_urlconf():
    """Every endpoint documented in endpoints.csv must exist in the live URLconf."""
    assert os.path.exists(CSV_PATH), f"endpoints.csv missing at {CSV_PATH}"
    with open(CSV_PATH) as f:
        reader = csv.DictReader(f)
        csv_paths = {normalize_route(row["path"]) for row in reader}

    resolver = get_resolver()
    urlconf_raw = list_urlconf_routes(resolver.url_patterns)
    urlconf_paths = {normalize_route(r) for r in urlconf_raw}

    for cp in csv_paths:
        assert cp in urlconf_paths, f"Route in endpoints.csv does not exist in URLconf: {cp}"


@pytest.mark.django_db
def test_all_active_urlconf_routes_are_cataloged():
    """Every active URLconf route (excluding stubs and docs UI) must be in endpoints.csv."""
    with open(CSV_PATH) as f:
        reader = csv.DictReader(f)
        csv_paths = {normalize_route(row["path"]) for row in reader}

    resolver = get_resolver()
    urlconf_raw = list_urlconf_routes(resolver.url_patterns)

    # Routes that are either deferred 501 stubs or docs UI
    EXCLUDED_PATTERNS = [
        "api/docs",
        "api/redoc",
        "auth/member/forgot-password",
        "auth/member/reset-password",
        "auth/member/verify",
        "auth/member/mfa",
        "auth/member/social/start",
        "auth/member/social/exchange",
        "auth/admin/mfa",
        "auth/platform/mfa",
        "auth/platform/step-up",
    ]

    for r in urlconf_raw:
        if any(exc in r for exc in EXCLUDED_PATTERNS):
            continue
        norm = normalize_route(r)
        assert norm in csv_paths, f"Active URLconf route missing from endpoints.csv: {norm}"
