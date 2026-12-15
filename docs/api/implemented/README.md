# getStarehe Implemented API Reference

This directory contains the **authoritative, evidence-based specification** of every REST endpoint currently implemented in the `getStarehe` Django/DRF modular monolith.

## Provenance & Verification Metadata
- **Generation Timestamp**: `2026-11-25 13:21:02 UTC`
- **Git Commit SHA**: `9d6771fe1f4f6d545d83ad5e2f387c5f9dd62eb7`
- **Total Live Routes in URLconf**: `72`
- **Active Operation Endpoints in Schema**: `60` paths (`67` operations)
- **Total Documented Endpoints in endpoints.csv**: `68`
- **Test Suite Verification**: **151/151 passed** in Pytest (148 domain + 3 CI sync tests)

## Directory Contents
1. [`endpoints.md`](endpoints.md): Full endpoint reference cards grouped by audience (Infrastructure, Auth, Public, Member, Admin, Platform, Webhooks).
2. [`endpoints.csv`](endpoints.csv): Tabular spreadsheet inventory with 25 standard columns.
3. [`openapi.snapshot.yaml`](openapi.snapshot.yaml): Validated OpenAPI 3.1 specification snapshot.
4. [`types.d.ts`](types.d.ts): TypeScript type interfaces generated from the OpenAPI schemas for Angular apps.
5. [`reconciliation.md`](reconciliation.md): Comprehensive drift and alignment analysis against `docs/api/01-api-inventory.md`.
6. [`frontend-handoff.md`](frontend-handoff.md): Developer guide for Angular engineers covering cookies, CSRF, error codes, and concurrency.
7. [`examples/`](examples/): Real captured request/response pairs from test client execution with redacted secrets.
8. [`verification-report.md`](verification-report.md): Executive verification findings and route metrics.

## How to Regenerate This Documentation
Run the automated Make target from the repository root:
```bash
make api-docs
```
This target will:
1. Export the OpenAPI 3.1 schema using `manage.py spectacular --file schema.yaml`.
2. Validate the specification using spectacular's built-in OpenAPI 3.1 validator.
3. Copy the schema to `docs/api/implemented/openapi.snapshot.yaml`.
4. Execute `tools/scripts/generate_docs_artifacts.py` to seed fixtures, capture real HTTP responses, compile CSV and Markdown matrices, and generate TypeScript bindings.
