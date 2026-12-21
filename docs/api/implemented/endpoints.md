# Authoritative Implemented API Endpoint Reference

**Repository**: getStarehe Modular Monolith Backend  
**Generated**: 2026-12-21 09:32:27 UTC  
**Git Commit**: `28cf03b227c11e2c48fe62752780a65ed6ea68b1`  
**Evidence Base**: Live URLconf + Unit/Integration Test Harness + Real Captured Traffic Pairs  

---

## Infrastructure

### `GET` /healthz

**Operation ID**: `INF-HLT-001`  
**Name / Summary**: Liveness Probe  
**Audience**: `infrastructure`  
**Source Implementation**: `core/health/views.py:16` (`LivenessCheckView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: N/A (Host-independent global infrastructure route)
- **Authentication Class**: `None`
- **Session Cookie**: `None`
- **CSRF Enforcement**: No (Unauthenticated health probe)
- **Capability Gate**: `None`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: None
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `None`
- **Response Headers**: `Content-Type: application/json`, `Vary: Accept, origin`, `Allow: GET, HEAD, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 35`, `X-Request-ID: req_261b172bbcd542a9`
**Captured Success Response**:
```json
{
  "status": "alive",
  "timestamp": "ok"
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: Exempt
- **Idempotency Guarantee**: Yes (Safe read-only probe)
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: None
- **Data Sensitivity & Redaction**: None (No tenant or system internals exposed)
- **Test Coverage**: `core/health/tests/test_health.py::test_liveness_check`

---

### `GET` /readyz

**Operation ID**: `INF-HLT-002`  
**Name / Summary**: Readiness Probe  
**Audience**: `infrastructure`  
**Source Implementation**: `core/health/views.py:27` (`ReadinessCheckView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: N/A (Host-independent global infrastructure route)
- **Authentication Class**: `None (Secret header X-Health-Secret required for diagnostic details)`
- **Session Cookie**: `None`
- **CSRF Enforcement**: No (Unauthenticated readiness probe)
- **Capability Gate**: `None`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: X-Health-Secret (optional string; exposes internal subsystem statuses when matched)
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `503 SERVICE_UNAVAILABLE (Database or cache connectivity failure)`
- **Response Headers**: `Content-Type: application/json`, `Vary: Accept, origin`, `Allow: GET, HEAD, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 18`, `X-Request-ID: req_167645074f504c81`
**Captured Success Response**:
```json
{
  "status": "ready"
}
```

**Captured Error Case: `authenticated_details`** (Status `200`):
```json
{
  "status": "ready"
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: Exempt
- **Idempotency Guarantee**: Yes (Safe read-only probe)
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Database ping (SELECT 1) and Redis cache set/get verification
- **Data Sensitivity & Redaction**: Subsystem names and latency metrics withheld unless secret matches
- **Test Coverage**: `core/health/tests/test_health.py::test_readiness_check`

---

### `GET` /api/schema/

**Operation ID**: `INF-DOC-001`  
**Name / Summary**: OpenAPI 3.1 Schema Export  
**Audience**: `infrastructure`  
**Source Implementation**: `drf_spectacular/views.py` (`SpectacularAPIView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: N/A (Host-independent developer documentation)
- **Authentication Class**: `None (Disabled or staff-only in production via ENABLE_API_DOCS setting)`
- **Session Cookie**: `None`
- **CSRF Enforcement**: No
- **Capability Gate**: `None`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: Accept: application/vnd.oai.openapi, application/yaml
- **Path Parameters**: None
- **Query Parameters**: format (yaml|json, default: yaml)

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `404 NOT_FOUND (When ENABLE_API_DOCS=False in production)`
- **Response Headers**: `Content-Type: application/vnd.oai.openapi; charset=utf-8`, `Content-Disposition: inline; filename="getStarehe Hospitality Platform API.yaml"`, `Vary: Accept, origin`, `Allow: GET, HEAD, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 157342`
**Captured Success Response**:
```json
{
  "openapi": "3.1.0",
  "info": {
    "title": "getStarehe Hospitality Platform API",
    "version": "1.0.0",
    "description": "Multi-Tenant Hospitality Modular Monolith REST API"
  },
  "paths": {
    "/api/v1/admin/bookings": {
      "get": {
        "operationId": "api_v1_admin_bookings_list",
        "description": "ADM-BKG-001: Staff view listing hotel bookings with status and date filters.",
        "summary": "List Hotel Bookings",
        "tags": [
          "api"
        ],
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "array",
                  "items": {
                    "$ref": "#/components/schemas/AdminBookingListItem"
                  }
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/admin/bookings/{id}/check-in": {
      "post": {
        "operationId": "api_v1_admin_bookings_check_in_create",
        "parameters": [
          {
            "in": "path",
            "name": "id",
            "schema": {
              "type": "string",
              "format": "uuid"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminBookingCheckInRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/AdminBookingCheckInRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/AdminBookingCheckInRequest"
              }
            }
          },
          "required": true
        },
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminStayCode"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/admin/bookings/{id}/check-out": {
      "post": {
        "operationId": "api_v1_admin_bookings_check_out_create",
        "parameters": [
          {
            "in": "path",
            "name": "id",
            "schema": {
              "type": "string",
              "format": "uuid"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminStayChange"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/admin/bookings/{id}/link-code": {
      "post": {
        "operationId": "api_v1_admin_bookings_link_code_create",
        "parameters": [
          {
            "in": "path",
            "name": "id",
            "schema": {
              "type": "string",
              "format": "uuid"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminStayCode"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/admin/bookings/timeline": {
      "get": {
        "operationId": "api_v1_admin_bookings_timeline_list",
        "description": "ADM-BKG-002: Timeline matrix of rooms and bookings for date span.",
        "summary": "Get Room Bookings Timeline",
        "tags": [
          "api"
        ],
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "array",
                  "items": {
                    "$ref": "#/components/schemas/AdminTimelineRow"
                  }
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/admin/experience-bookings": {
      "get": {
        "operationId": "api_v1_admin_experience_bookings_retrieve",
        "tags": [
          "api"
        ],
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/StaffVisitPage"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/admin/experience-bookings/{booking_id}/status": {
      "patch": {
        "operationId": "api_v1_admin_experience_bookings_status_partial_update",
        "parameters": [
          {
            "in": "path",
            "name": "booking_id",
            "schema": {
              "type": "string",
              "format": "uuid"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/PatchedVisitStatusRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/PatchedVisitStatusRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/PatchedVisitStatusRequest"
              }
            }
          }
        },
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/StaffBooking"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/admin/files/signed-upload": {
      "post": {
        "operationId": "api_v1_admin_files_signed_upload_create",
        "description": "ADM-UPL-001: Request pre-signed direct S3 upload URL for staff assets.",
        "summary": "Request Presigned Upload URL",
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/SignedUploadRequestRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/SignedUploadRequestRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/SignedUploadRequestRequest"
              }
            }
          },
          "required": true
        },
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/SignedUploadResponse"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/admin/guests": {
      "get": {
        "operationId": "api_v1_admin_guests_list",
        "description": "ADM-GST-001: Lists tenant-scoped guests aggregated from members and bookings.",
        "summary": "List Tenant Guests",
        "tags": [
          "api"
        ],
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "array",
                  "items": {
                    "$ref": "#/components/schemas/AdminGuestListItem"
                  }
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/admin/kitchen/orders": {
      "get": {
        "operationId": "api_v1_admin_kitchen_orders_list",
        "description": "ADM-KIT-001: Staff Kitchen Kanban board listing active culinary orders.",
        "summary": "List Kitchen Kanban Orders",
        "tags": [
          "api"
        ],
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "array",
                  "items": {
                    "$ref": "#/components/schemas/AdminKitchenOrder"
                  }
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/admin/kitchen/orders/{id}/status": {
      "patch": {
        "operationId": "api_v1_admin_kitchen_orders_status_partial_update",
        "description": "ADM-KIT-002: Transition kitchen order status with fulfillment matrix validation.",
        "summary": "Update Kitchen Order Status",
        "parameters": [
          {
            "in": "path",
            "name": "id",
            "schema": {
              "type": "string",
              "format": "uuid"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/PatchedAdminKitchenOrderStatusUpdateRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/PatchedAdminKitchenOrderStatusUpdateRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/PatchedAdminKitchenOrderStatusUpdateRequest"
              }
            }
          }
        },
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminKitchenOrder"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/admin/menu/items": {
      "get": {
        "operationId": "api_v1_admin_menu_items_list",
        "description": "ADM-MNU-001 & ADM-MNU-002: List and create menu dishes in dining catalog.",
        "summary": "List Admin Menu Items",
        "tags": [
          "api"
        ],
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "array",
                  "items": {
                    "$ref": "#/components/schemas/AdminMenuItem"
                  }
                }
              }
            },
            "description": ""
          }
        }
      },
      "post": {
        "operationId": "api_v1_admin_menu_items_create",
        "description": "ADM-MNU-001 & ADM-MNU-002: List and create menu dishes in dining catalog.",
        "summary": "Create Menu Item",
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminMenuItemCreateUpdateRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/AdminMenuItemCreateUpdateRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/AdminMenuItemCreateUpdateRequest"
              }
            }
          },
          "required": true
        },
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "201": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminMenuItem"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/admin/menu/items/{id}": {
      "put": {
        "operationId": "api_v1_admin_menu_items_update",
        "description": "ADM-MNU-003: Update dish details, price, recipe, allergens, or station.",
        "summary": "Update Menu Item",
        "parameters": [
          {
            "in": "path",
            "name": "id",
            "schema": {
              "type": "string",
              "format": "uuid"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminMenuItemCreateUpdateRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/AdminMenuItemCreateUpdateRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/AdminMenuItemCreateUpdateRequest"
              }
            }
          },
          "required": true
        },
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminMenuItem"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/admin/payments": {
      "get": {
        "operationId": "api_v1_admin_payments_retrieve",
        "description": "ADM-PAY-001: Lists tenant-scoped payment transactions and live KPI summary.",
        "summary": "List Tenant Payment Transactions",
        "tags": [
          "api"
        ],
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminPaymentsListResponse"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/admin/payments/{payment_id}/refund": {
      "post": {
        "operationId": "api_v1_admin_payments_refund_create",
        "description": "ADM-PAY-002: Issues a refund on a tenant-scoped settled payment transaction.",
        "summary": "Refund Tenant Payment Transaction",
        "parameters": [
          {
            "in": "path",
            "name": "payment_id",
            "schema": {
              "type": "string",
              "format": "uuid"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminPaymentRefundRequestRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/AdminPaymentRefundRequestRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/AdminPaymentRefundRequestRequest"
              }
            }
          },
          "required": true
        },
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminPaymentRefundResponse"
                }
              }
            },
            "description": ""
          },
          "400": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          },
          "404": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/admin/reservations": {
      "get": {
        "operationId": "api_v1_admin_reservations_list",
        "description": "ADM-TAB-003 & ADM-TAB-004: Scheduled dining table reservations.",
        "summary": "List Table Reservations",
        "tags": [
          "api"
        ],
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "array",
                  "items": {
                    "$ref": "#/components/schemas/AdminTableReservationListItem"
                  }
                }
              }
            },
            "description": ""
          }
        }
      },
      "post": {
        "operationId": "api_v1_admin_reservations_create",
        "description": "ADM-TAB-003 & ADM-TAB-004: Scheduled dining table reservations.",
        "summary": "Create Table Reservation",
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminTableReservationCreateRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/AdminTableReservationCreateRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/AdminTableReservationCreateRequest"
              }
            }
          },
          "required": true
        },
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "201": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminTableReservationListItem"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/admin/rooms": {
      "get": {
        "operationId": "api_v1_admin_rooms_list",
        "description": "ADM-ROM-001 & ADM-ROM-002: List and create physical room units in property inventory.",
        "summary": "List Admin Room Inventory",
        "tags": [
          "api"
        ],
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "array",
                  "items": {
                    "$ref": "#/components/schemas/AdminRoomListItem"
                  }
                }
              }
            },
            "description": ""
          }
        }
      },
      "post": {
        "operationId": "api_v1_admin_rooms_create",
        "description": "ADM-ROM-001 & ADM-ROM-002: List and create physical room units in property inventory.",
        "summary": "Create Admin Room Unit",
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminRoomCreateRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/AdminRoomCreateRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/AdminRoomCreateRequest"
              }
            }
          },
          "required": true
        },
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "201": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminRoomListItem"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/admin/rooms/{id}": {
      "get": {
        "operationId": "api_v1_admin_rooms_retrieve",
        "description": "Retrieve or update a physical room unit (number, type, floor, status, notes, images).",
        "summary": "Get Admin Room Unit",
        "parameters": [
          {
            "in": "path",
            "name": "id",
            "schema": {
              "type": "string",
              "format": "uuid"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminRoomListItem"
                }
              }
            },
            "description": ""
          }
        }
      },
      "put": {
        "operationId": "api_v1_admin_rooms_update",
        "description": "Retrieve or update a physical room unit (number, type, floor, status, notes, images).",
        "summary": "Replace Admin Room Unit",
        "parameters": [
          {
            "in": "path",
            "name": "id",
            "schema": {
              "type": "string",
              "format": "uuid"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminRoomUpdateRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/AdminRoomUpdateRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/AdminRoomUpdateRequest"
              }
            }
          }
        },
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminRoomListItem"
                }
              }
            },
            "description": ""
          }
        }
      },
      "patch": {
        "operationId": "api_v1_admin_rooms_partial_update",
        "description": "Retrieve or update a physical room unit (number, type, floor, status, notes, images).",
        "summary": "Update Admin Room Unit",
        "parameters": [
          {
            "in": "path",
            "name": "id",
            "schema": {
              "type": "string",
              "format": "uuid"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/PatchedAdminRoomUpdateRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/PatchedAdminRoomUpdateRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/PatchedAdminRoomUpdateRequest"
              }
            }
          }
        },
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminRoomListItem"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/admin/rooms/{roomNumber}/status": {
      "patch": {
        "operationId": "api_v1_admin_rooms_status_partial_update",
        "description": "ADM-ROM-003: Update room housekeeping status with optimistic concurrency (If-Match).",
        "summary": "Update Room Housekeeping Status",
        "parameters": [
          {
            "in": "path",
            "name": "roomNumber",
            "schema": {
              "type": "string"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/PatchedAdminRoomStatusUpdateRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/PatchedAdminRoomStatusUpdateRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/PatchedAdminRoomStatusUpdateRequest"
              }
            }
          }
        },
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminRoomListItem"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/admin/rooms/types": {
      "get": {
        "operationId": "api_v1_admin_rooms_types_retrieve",
        "description": "Tenant room type catalog, including unpublished types for inventory assignment.",
        "summary": "List Admin Room Types",
        "tags": [
          "api"
        ],
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminRoomTypePage"
                }
              }
            },
            "description": ""
          }
        }
      },
      "post": {
        "operationId": "api_v1_admin_rooms_types_create",
        "description": "Tenant room type catalog, including unpublished types for inventory assignment.",
        "summary": "Create Admin Room Type",
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminRoomTypeCreateRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/AdminRoomTypeCreateRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/AdminRoomTypeCreateRequest"
              }
            }
          },
          "required": true
        },
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "201": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminRoomType"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/admin/rooms/types/{id}": {
      "get": {
        "operationId": "api_v1_admin_rooms_types_retrieve_2",
        "description": "Retrieve or update an existing tenant RoomType (including adding/removing images).",
        "summary": "Get Admin Room Type",
        "parameters": [
          {
            "in": "path",
            "name": "id",
            "schema": {
              "type": "string",
              "format": "uuid"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminRoomType"
                }
              }
            },
            "description": ""
          }
        }
      },
      "put": {
        "operationId": "api_v1_admin_rooms_types_update",
        "description": "Retrieve or update an existing tenant RoomType (including adding/removing images).",
        "summary": "Replace Admin Room Type",
        "parameters": [
          {
            "in": "path",
            "name": "id",
            "schema": {
              "type": "string",
              "format": "uuid"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminRoomTypeUpdateRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/AdminRoomTypeUpdateRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/AdminRoomTypeUpdateRequest"
              }
            }
          }
        },
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminRoomType"
                }
              }
            },
            "description": ""
          }
        }
      },
      "patch": {
        "operationId": "api_v1_admin_rooms_types_partial_update",
        "description": "Retrieve or update an existing tenant RoomType (including adding/removing images).",
        "summary": "Update Admin Room Type",
        "parameters": [
          {
            "in": "path",
            "name": "id",
            "schema": {
              "type": "string",
              "format": "uuid"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/PatchedAdminRoomTypeUpdateRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/PatchedAdminRoomTypeUpdateRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/PatchedAdminRoomTypeUpdateRequest"
              }
            }
          }
        },
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminRoomType"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/admin/services": {
      "get": {
        "operationId": "api_v1_admin_services_list",
        "description": "ADM-SRV-001 & ADM-SRV-002: Service / experience offerings catalog for admin staff.",
        "summary": "List Services Catalog",
        "tags": [
          "api"
        ],
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "array",
                  "items": {
                    "$ref": "#/components/schemas/AdminServiceListItem"
                  }
                }
              }
            },
            "description": ""
          }
        }
      },
      "post": {
        "operationId": "api_v1_admin_services_create",
        "description": "ADM-SRV-001 & ADM-SRV-002: Service / experience offerings catalog for admin staff.",
        "summary": "Create Service Offering",
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminServiceCreateRequest"
              }
            }
          },
          "required": true
        },
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "201": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminServiceListItem"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/admin/services/{id}/images": {
      "get": {
        "operationId": "api_v1_admin_services_images_retrieve",
        "description": "Retrieve images only for a service belonging to the authenticated tenant.",
        "summary": "Get service images",
        "parameters": [
          {
            "in": "path",
            "name": "id",
            "schema": {
              "type": "string",
              "format": "uuid"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/admin/services/{id}/publish": {
      "post": {
        "operationId": "api_v1_admin_services_publish_create",
        "description": "ADM-SRV-003: Toggle or update service published status.",
        "summary": "Publish or Unpublish Service",
        "parameters": [
          {
            "in": "path",
            "name": "id",
            "schema": {
              "type": "string",
              "format": "uuid"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminServicePublishRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/AdminServicePublishRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/AdminServicePublishRequest"
              }
            }
          }
        },
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminServiceListItem"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/admin/staff": {
      "get": {
        "operationId": "api_v1_admin_staff_list",
        "description": "ADM-STF-001 / ADM-STF-002: List or create tenant employee accounts.",
        "summary": "List Tenant Employees",
        "tags": [
          "api"
        ],
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "array",
                  "items": {
                    "$ref": "#/components/schemas/AdminStaffListItem"
                  }
                }
              }
            },
            "description": ""
          }
        }
      },
      "post": {
        "operationId": "api_v1_admin_staff_create",
        "description": "ADM-STF-001 / ADM-STF-002: List or create tenant employee accounts.",
        "summary": "Create Tenant Employee",
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminStaffCreateRequestRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/AdminStaffCreateRequestRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/AdminStaffCreateRequestRequest"
              }
            }
          },
          "required": true
        },
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "201": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          },
          "400": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          },
          "409": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/admin/staff/{employee_id}/reset-password": {
      "post": {
        "operationId": "api_v1_admin_staff_reset_password_create",
        "description": "ADM-STF-003: Tenant admin resets an employee's password within their own tenant.",
        "summary": "Reset Tenant Employee Password",
        "parameters": [
          {
            "in": "path",
            "name": "employee_id",
            "schema": {
              "type": "string",
              "format": "uuid"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminStaffResetPasswordRequestRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/AdminStaffResetPasswordRequestRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/AdminStaffResetPasswordRequestRequest"
              }
            }
          }
        },
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          },
          "404": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/admin/tables": {
      "get": {
        "operationId": "api_v1_admin_tables_list",
        "description": "ADM-TAB-001: Staff view listing physical restaurant tables, capacity and statuses.",
        "summary": "List Restaurant Tables",
        "tags": [
          "api"
        ],
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "array",
                  "items": {
                    "$ref": "#/components/schemas/AdminTableListItem"
                  }
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/admin/tables/{id}/status": {
      "patch": {
        "operationId": "api_v1_admin_tables_status_partial_update",
        "description": "ADM-TAB-002: Update table occupancy state (Available, Occupied, Reserved).",
        "summary": "Update Table Status",
        "parameters": [
          {
            "in": "path",
            "name": "id",
            "schema": {
              "type": "string",
              "format": "uuid"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/PatchedAdminTableStatusUpdateRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/PatchedAdminTableStatusUpdateRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/PatchedAdminTableStatusUpdateRequest"
              }
            }
          }
        },
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminTableListItem"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/member/bookings": {
      "get": {
        "operationId": "api_v1_member_bookings_retrieve",
        "tags": [
          "api"
        ],
        "security": [
          {
            "MemberSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/MemberStayPage"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/member/bookings/{id}/check-out": {
      "post": {
        "operationId": "api_v1_member_bookings_check_out_create",
        "parameters": [
          {
            "in": "path",
            "name": "id",
            "schema": {
              "type": "string",
              "format": "uuid"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "security": [
          {
            "MemberSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/MemberStay"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/member/bookings/link": {
      "post": {
        "operationId": "api_v1_member_bookings_link_create",
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/LinkStayRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/LinkStayRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/LinkStayRequest"
              }
            }
          },
          "required": true
        },
        "security": [
          {
            "MemberSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/MemberStay"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/member/consent": {
      "get": {
        "operationId": "api_v1_member_consent_retrieve",
        "description": "MBR-CNS-001: Member privacy consent and GDPR/DPA flags.",
        "summary": "Get Member Consent Status",
        "tags": [
          "api"
        ],
        "security": [
          {
            "MemberSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/MemberConsent"
                }
              }
            },
            "description": ""
          }
        }
      },
      "patch": {
        "operationId": "api_v1_member_consent_partial_update",
        "description": "MBR-CNS-001: Member privacy consent and GDPR/DPA flags.",
        "summary": "Update Member Consent Status",
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/PatchedMemberConsentUpdateRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/PatchedMemberConsentUpdateRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/PatchedMemberConsentUpdateRequest"
              }
            }
          }
        },
        "security": [
          {
            "MemberSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/MemberConsent"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/member/experience-bookings": {
      "get": {
        "operationId": "api_v1_member_experience_bookings_retrieve",
        "tags": [
          "api"
        ],
        "security": [
          {
            "MemberSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/MemberVisitPage"
                }
              }
            },
            "description": ""
          }
        }
      },
      "post": {
        "operationId": "api_v1_member_experience_bookings_create",
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/RequestVisitRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/RequestVisitRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/RequestVisitRequest"
              }
            }
          },
          "required": true
        },
        "security": [
          {
            "MemberSessionCookie": []
          }
        ],
        "responses": {
          "201": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/MemberBooking"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/member/experience-bookings/{booking_id}/review": {
      "put": {
        "operationId": "api_v1_member_experience_bookings_review_update",
        "parameters": [
          {
            "in": "path",
            "name": "booking_id",
            "schema": {
              "type": "string",
              "format": "uuid"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/ReviewRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/ReviewRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/ReviewRequest"
              }
            }
          },
          "required": true
        },
        "security": [
          {
            "MemberSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/MemberBooking"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/member/favorites": {
      "get": {
        "operationId": "api_v1_member_favorites_list",
        "description": "MEM-FAV-001: List member saved favorites.\nMEM-FAV-002: Add item to member saved favorites.",
        "summary": "List Member Favorites",
        "parameters": [
          {
            "in": "query",
            "name": "category",
            "schema": {
              "type": "string"
            },
            "description": "Filter by category (e.g. stays, experiences, comparisons)"
          }
        ],
        "tags": [
          "api"
        ],
        "security": [
          {
            "MemberSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "array",
                  "items": {
                    "$ref": "#/components/schemas/MemberFavorite"
                  }
                }
              }
            },
            "description": ""
          }
        }
      },
      "post": {
        "operationId": "api_v1_member_favorites_create",
        "description": "MEM-FAV-001: List member saved favorites.\nMEM-FAV-002: Add item to member saved favorites.",
        "summary": "Add Member Favorite",
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/MemberFavoriteCreateRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/MemberFavoriteCreateRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/MemberFavoriteCreateRequest"
              }
            }
          },
          "required": true
        },
        "security": [
          {
            "MemberSessionCookie": []
          }
        ],
        "responses": {
          "201": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/MemberFavorite"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/member/favorites/{favorite_id}": {
      "delete": {
        "operationId": "api_v1_member_favorites_destroy",
        "description": "MEM-FAV-003: Remove item from member saved favorites.",
        "summary": "Remove Member Favorite",
        "parameters": [
          {
            "in": "path",
            "name": "favorite_id",
            "schema": {
              "type": "string",
              "format": "uuid"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "security": [
          {
            "MemberSessionCookie": []
          }
        ],
        "responses": {
          "204": {
            "description": "No response body"
          }
        }
      }
    },
    "/api/v1/member/notifications": {
      "get": {
        "operationId": "api_v1_member_notifications_list",
        "description": "MBR-NTF-001: List personal in-app and push notifications.",
        "summary": "List Member Notifications",
        "parameters": [
          {
            "in": "query",
            "name": "unread_only",
            "schema": {
              "type": "boolean"
            },
            "description": "Filter to unread notifications only"
          }
        ],
        "tags": [
          "api"
        ],
        "security": [
          {
            "MemberSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "array",
                  "items": {
                    "$ref": "#/components/schemas/MemberNotification"
                  }
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/member/notifications/{notification_id}/read": {
      "patch": {
        "operationId": "api_v1_member_notifications_read_partial_update",
        "description": "MBR-NTF-002: Mark specific notification as read.",
        "summary": "Mark Notification as Read",
        "parameters": [
          {
            "in": "path",
            "name": "notification_id",
            "schema": {
              "type": "string",
              "format": "uuid"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "security": [
          {
            "MemberSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/MemberNotification"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/member/profile": {
      "get": {
        "operationId": "api_v1_member_profile_retrieve",
        "description": "MBR-PRF-001 / MBR-PRF-002: Member personal profile and preferences.\nSupports optimistic concurrency via HTTP 'If-Match' header (412 on mismatch).",
        "summary": "Get Member Profile",
        "tags": [
          "api"
        ],
        "security": [
          {
            "MemberSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/MemberProfile"
                }
              }
            },
            "description": ""
          }
        }
      },
      "patch": {
        "operationId": "api_v1_member_profile_partial_update",
        "description": "MBR-PRF-001 / MBR-PRF-002: Member personal profile and preferences.\nSupports optimistic concurrency via HTTP 'If-Match' header (412 on mismatch).",
        "summary": "Update Member Profile",
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/PatchedMemberProfileUpdateRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/PatchedMemberProfileUpdateRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/PatchedMemberProfileUpdateRequest"
              }
            }
          }
        },
        "security": [
          {
            "MemberSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/MemberProfile"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/member/referral": {
      "get": {
        "operationId": "api_v1_member_referral_retrieve",
        "description": "MBR-REF-001: Retrieve member referral link, code, and reward tier balance.",
        "summary": "Get Member Referral Info",
        "tags": [
          "api"
        ],
        "security": [
          {
            "MemberSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/MemberReferral"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/platform/plans": {
      "get": {
        "operationId": "api_v1_platform_plans_list",
        "description": "PLT-PLN-001: List platform subscription pricing plans catalog.",
        "summary": "List Platform Plans",
        "tags": [
          "api"
        ],
        "security": [
          {
            "PlatformSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "array",
                  "items": {
                    "$ref": "#/components/schemas/PlatformPlan"
                  }
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/platform/tenants": {
      "get": {
        "operationId": "api_v1_platform_tenants_list",
        "description": "PLT-TEN-001 / PLT-TEN-006: List managed tenants or provision a new tenant.",
        "summary": "List Platform Tenants",
        "tags": [
          "api"
        ],
        "security": [
          {
            "PlatformSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "array",
                  "items": {
                    "$ref": "#/components/schemas/PlatformTenantItem"
                  }
                }
              }
            },
            "description": ""
          }
        }
      },
      "post": {
        "operationId": "api_v1_platform_tenants_create",
        "description": "PLT-TEN-001 / PLT-TEN-006: List managed tenants or provision a new tenant.",
        "summary": "Create Platform Tenant",
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/PlatformTenantCreateRequestRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/PlatformTenantCreateRequestRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/PlatformTenantCreateRequestRequest"
              }
            }
          }
        },
        "security": [
          {
            "PlatformSessionCookie": []
          }
        ],
        "responses": {
          "201": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/PlatformTenantItem"
                }
              }
            },
            "description": ""
          },
          "400": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          },
          "409": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/platform/tenants/{tenant_id}": {
      "get": {
        "operationId": "api_v1_platform_tenants_retrieve",
        "description": "PLT-TEN-002: Fetch single tenant contract, domains, and status.",
        "summary": "Get Platform Tenant Details",
        "parameters": [
          {
            "in": "path",
            "name": "tenant_id",
            "schema": {
              "type": "string",
              "format": "uuid"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "security": [
          {
            "PlatformSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/PlatformTenantDetail"
                }
              }
            },
            "description": ""
          },
          "404": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/platform/tenants/{tenant_id}/admin-credentials/reset": {
      "post": {
        "operationId": "api_v1_platform_tenants_admin_credentials_reset_create",
        "description": "PLT-TEN-007: Platform superadmin resets a tenant's primary admin password.",
        "summary": "Reset Tenant Admin Password",
        "parameters": [
          {
            "in": "path",
            "name": "tenant_id",
            "schema": {
              "type": "string",
              "format": "uuid"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/PlatformAdminPasswordResetRequestRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/PlatformAdminPasswordResetRequestRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/PlatformAdminPasswordResetRequestRequest"
              }
            }
          }
        },
        "security": [
          {
            "PlatformSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/TemporaryCredentials"
                }
              }
            },
            "description": ""
          },
          "404": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/platform/tenants/{tenant_id}/capabilities": {
      "patch": {
        "operationId": "api_v1_platform_tenants_capabilities_partial_update",
        "description": "Update a tenant's canonical capabilities with an audit reason.",
        "summary": "Update tenant capabilities",
        "parameters": [
          {
            "in": "path",
            "name": "tenant_id",
            "schema": {
              "type": "string",
              "format": "uuid"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/PatchedPlatformTenantCapabilitiesRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/PatchedPlatformTenantCapabilitiesRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/PatchedPlatformTenantCapabilitiesRequest"
              }
            }
          }
        },
        "security": [
          {
            "PlatformSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/PlatformTenantCapabilitiesResponse"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/platform/tenants/{tenant_id}/status": {
      "patch": {
        "operationId": "api_v1_platform_tenants_status_partial_update",
        "description": "PLT-TEN-003: Update tenant lifecycle status (active, suspended) with audit reason.",
        "summary": "Update Tenant Status",
        "parameters": [
          {
            "in": "path",
            "name": "tenant_id",
            "schema": {
              "type": "string",
              "format": "uuid"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/PatchedPlatformTenantStatusUpdateRequestRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/PatchedPlatformTenantStatusUpdateRequestRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/PatchedPlatformTenantStatusUpdateRequestRequest"
              }
            }
          }
        },
        "security": [
          {
            "PlatformSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/PlatformTenantStatusUpdateResponse"
                }
              }
            },
            "description": ""
          },
          "400": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          },
          "404": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/public/bookings": {
      "post": {
        "operationId": "api_v1_public_bookings_create",
        "description": "PUB-BKG-002: Creates lodging stay reservation hold/booking.",
        "summary": "Create Stay Reservation",
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/PublicBookingCreateRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/PublicBookingCreateRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/PublicBookingCreateRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "201": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/PublicBookingDetail"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/public/bookings/{reference}": {
      "get": {
        "operationId": "api_v1_public_bookings_retrieve",
        "description": "PUB-BKG-003: Retrieves confirmed booking summary by reference & access token.",
        "summary": "Get Booking Details",
        "parameters": [
          {
            "in": "path",
            "name": "reference",
            "schema": {
              "type": "string"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/PublicBookingDetail"
                }
              }
            },
            "description": ""
          },
          "404": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/public/bookings/quote": {
      "post": {
        "operationId": "api_v1_public_bookings_quote_create",
        "description": "PUB-BKG-001: Computes authoritative stay quotation with statutory 18% tax breakdown.",
        "summary": "Calculate Stay Quotation",
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/PublicBookingQuoteInputRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/PublicBookingQuoteInputRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/PublicBookingQuoteInputRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/PublicBookingQuoteOutput"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/public/dining/menu": {
      "get": {
        "operationId": "api_v1_public_dining_menu_list",
        "description": "PUB-DIN-001: Fetch culinary menu items grouped by category with dietary tags.",
        "summary": "Get Public Dining Menu",
        "tags": [
          "api"
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "array",
                  "items": {
                    "$ref": "#/components/schemas/PublicMenuCategory"
                  }
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/public/dining/orders": {
      "post": {
        "operationId": "api_v1_public_dining_orders_create",
        "description": "PUB-DIN-002: Places a guest dining order (table dine-in, takeaway, room service).",
        "summary": "Place Dining Order",
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/PublicOrderCreateRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/PublicOrderCreateRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/PublicOrderCreateRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "201": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/PublicOrderDetail"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/public/dining/orders/{trackingToken}": {
      "get": {
        "operationId": "api_v1_public_dining_orders_retrieve",
        "description": "PUB-DIN-003: Public order tracking by unguessable tracking token.",
        "summary": "Track Dining Order",
        "parameters": [
          {
            "in": "path",
            "name": "trackingToken",
            "schema": {
              "type": "string"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/PublicOrderDetail"
                }
              }
            },
            "description": ""
          },
          "404": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/public/dining/reservations": {
      "post": {
        "operationId": "api_v1_public_dining_reservations_create",
        "description": "PUB-DIN-004: Book dining table reservation for party size, date and slot.",
        "summary": "Book Table Reservation",
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/PublicTableReservationCreateRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/PublicTableReservationCreateRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/PublicTableReservationCreateRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "201": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/PublicTableReservationDetail"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/public/dining/tables/{qrToken}": {
      "get": {
        "operationId": "api_v1_public_dining_tables_retrieve",
        "description": "PUB-DIN-005: Resolves table number and capacity from scanned QR code token.",
        "summary": "Resolve Table by QR Token",
        "parameters": [
          {
            "in": "path",
            "name": "qrToken",
            "schema": {
              "type": "string"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/PublicTableResolve"
                }
              }
            },
            "description": ""
          },
          "404": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/public/experiences": {
      "get": {
        "operationId": "api_v1_public_experiences_list",
        "description": "PUB-EXP-001: List curated experiences and retreat activities by category.",
        "summary": "List Curated Experiences",
        "tags": [
          "api"
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "array",
                  "items": {
                    "$ref": "#/components/schemas/PublicExperience"
                  }
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/public/experiences/{experience_id}/images/{index}": {
      "get": {
        "operationId": "api_v1_public_experiences_images_retrieve",
        "parameters": [
          {
            "in": "path",
            "name": "experience_id",
            "schema": {
              "type": "string",
              "format": "uuid"
            },
            "required": true
          },
          {
            "in": "path",
            "name": "index",
            "schema": {
              "type": "integer"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "responses": {
          "200": {
            "content": {
              "image/jpeg": {
                "schema": {
                  "type": "string",
                  "format": "binary"
                }
              },
              "image/png": {
                "schema": {
                  "type": "string",
                  "format": "binary"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/public/experiences/{experience_id}/reviews": {
      "get": {
        "operationId": "api_v1_public_experiences_reviews_retrieve",
        "parameters": [
          {
            "in": "path",
            "name": "experience_id",
            "schema": {
              "type": "string",
              "format": "uuid"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/ExperienceReviewPage"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/public/experiences/{slug}": {
      "get": {
        "operationId": "api_v1_public_experiences_retrieve",
        "description": "PUB-EXP-002: Fetch full experience itinerary, inclusions, and duration.",
        "summary": "Get Experience Details",
        "parameters": [
          {
            "in": "path",
            "name": "slug",
            "schema": {
              "type": "string"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/PublicExperience"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/public/files/signed-upload": {
      "post": {
        "operationId": "api_v1_public_files_signed_upload_create",
        "description": "PUB-UPL-001: Request pre-signed direct S3 upload URL for guest attachments.",
        "summary": "Request Presigned Upload URL",
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/SignedUploadRequestRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/SignedUploadRequestRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/SignedUploadRequestRequest"
              }
            }
          },
          "required": true
        },
        "security": [
          {}
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/SignedUploadResponse"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/public/payments/{paymentId}/status": {
      "get": {
        "operationId": "api_v1_public_payments_status_retrieve",
        "description": "PUB-PAY-002: Poll asynchronous status of payment transaction.",
        "summary": "Poll Payment Status",
        "parameters": [
          {
            "in": "path",
            "name": "paymentId",
            "schema": {
              "type": "string",
              "format": "uuid"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "security": [
          {}
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/PublicPaymentStatusResponse"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/public/payments/initiate": {
      "post": {
        "operationId": "api_v1_public_payments_initiate_create",
        "description": "PUB-PAY-001: Initiate M-Pesa STK push or Card PSP payment intent.",
        "summary": "Initiate Payment Intent",
        "tags": [
          "api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/PublicPaymentInitiateRequestRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/PublicPaymentInitiateRequestRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/PublicPaymentInitiateRequestRequest"
              }
            }
          }
        },
        "security": [
          {}
        ],
        "responses": {
          "201": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/PublicPaymentInitiateResponse"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/public/rooms": {
      "get": {
        "operationId": "api_v1_public_rooms_list",
        "description": "PUB-CAT-001: List published room types with basic specs and starting rates.",
        "summary": "List Published Rooms",
        "tags": [
          "api"
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "array",
                  "items": {
                    "$ref": "#/components/schemas/PublicRoomListItem"
                  }
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/public/rooms/{slug}": {
      "get": {
        "operationId": "api_v1_public_rooms_retrieve",
        "description": "PUB-CAT-003: Fetch full room details, amenities, gallery, and policies.",
        "summary": "Get Public Room Details",
        "parameters": [
          {
            "in": "path",
            "name": "slug",
            "schema": {
              "type": "string"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/PublicRoomDetail"
                }
              }
            },
            "description": ""
          },
          "404": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/public/rooms/types/{room_type_id}/images/{index}": {
      "get": {
        "operationId": "api_v1_public_rooms_types_images_retrieve",
        "description": "Streams an uploaded room-type image stored as a validated data URI.",
        "parameters": [
          {
            "in": "path",
            "name": "index",
            "schema": {
              "type": "integer"
            },
            "required": true
          },
          {
            "in": "path",
            "name": "room_type_id",
            "schema": {
              "type": "string",
              "format": "uuid"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "responses": {
          "200": {
            "content": {
              "image/jpeg": {
                "schema": {
                  "type": "string",
                  "format": "binary"
                }
              },
              "image/png": {
                "schema": {
                  "type": "string",
                  "format": "binary"
                }
              },
              "image/webp": {
                "schema": {
                  "type": "string",
                  "format": "binary"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/public/rooms/units/{room_id}/images/{index}": {
      "get": {
        "operationId": "api_v1_public_rooms_units_images_retrieve",
        "description": "Streams an uploaded physical room image stored as a validated data URI.",
        "parameters": [
          {
            "in": "path",
            "name": "index",
            "schema": {
              "type": "integer"
            },
            "required": true
          },
          {
            "in": "path",
            "name": "room_id",
            "schema": {
              "type": "string",
              "format": "uuid"
            },
            "required": true
          }
        ],
        "tags": [
          "api"
        ],
        "responses": {
          "200": {
            "content": {
              "image/jpeg": {
                "schema": {
                  "type": "string",
                  "format": "binary"
                }
              },
              "image/png": {
                "schema": {
                  "type": "string",
                  "format": "binary"
                }
              },
              "image/webp": {
                "schema": {
                  "type": "string",
                  "format": "binary"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/public/tenant/config": {
      "get": {
        "operationId": "api_v1_public_tenant_config_retrieve",
        "description": "PUB-TEN-001: Fetches active tenant branding, URLs, business type & capabilities.",
        "summary": "Get Public Tenant Configuration",
        "tags": [
          "api"
        ],
        "security": [
          {}
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/PublicTenantConfig"
                }
              }
            },
            "description": ""
          },
          "404": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/api/v1/public/tenant/theme": {
      "get": {
        "operationId": "api_v1_public_tenant_theme_retrieve",
        "description": "PUB-TEN-002: Fetches tenant runtime CSS variables & typography tokens.",
        "summary": "Get Public Tenant Theme Tokens",
        "tags": [
          "api"
        ],
        "security": [
          {}
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/PublicTenantTheme"
                }
              }
            },
            "description": ""
          },
          "404": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/auth/admin/change-password": {
      "post": {
        "operationId": "auth_admin_change_password_create",
        "description": "AUTH-ADM-006: Completes forced first-login or voluntary staff password change.",
        "summary": "Change Admin/Employee Password",
        "tags": [
          "auth"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/ChangePasswordRequestRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/ChangePasswordRequestRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/ChangePasswordRequestRequest"
              }
            }
          }
        },
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          },
          "400": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          },
          "401": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/auth/admin/login": {
      "post": {
        "operationId": "auth_admin_login_create",
        "tags": [
          "auth"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/LoginRequestRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/LoginRequestRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/LoginRequestRequest"
              }
            }
          },
          "required": true
        },
        "security": [
          {}
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AuthSessionResponse"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/auth/admin/logout": {
      "post": {
        "operationId": "auth_admin_logout_create",
        "tags": [
          "auth"
        ],
        "security": [
          {
            "MemberSessionCookie": []
          },
          {
            "AdminSessionCookie": []
          },
          {
            "PlatformSessionCookie": []
          },
          {}
        ],
        "responses": {
          "204": {
            "description": "No response body"
          }
        }
      }
    },
    "/auth/admin/refresh": {
      "post": {
        "operationId": "auth_admin_refresh_create",
        "tags": [
          "auth"
        ],
        "security": [
          {
            "MemberSessionCookie": []
          },
          {
            "AdminSessionCookie": []
          },
          {
            "PlatformSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/auth/admin/session": {
      "get": {
        "operationId": "auth_admin_session_retrieve",
        "description": "Base session view that bootstraps XSRF-TOKEN on GET (both 200 and unauthenticated 401).",
        "tags": [
          "auth"
        ],
        "security": [
          {
            "AdminSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AuthSessionResponse"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/auth/member/login": {
      "post": {
        "operationId": "auth_member_login_create",
        "summary": "Member Login",
        "tags": [
          "auth"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/LoginRequestRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/LoginRequestRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/LoginRequestRequest"
              }
            }
          },
          "required": true
        },
        "security": [
          {}
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AuthSessionResponse"
                }
              }
            },
            "description": ""
          },
          "401": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          },
          "429": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/auth/member/logout": {
      "post": {
        "operationId": "auth_member_logout_create",
        "tags": [
          "auth"
        ],
        "security": [
          {
            "MemberSessionCookie": []
          },
          {
            "AdminSessionCookie": []
          },
          {
            "PlatformSessionCookie": []
          },
          {}
        ],
        "responses": {
          "204": {
            "description": "No response body"
          }
        }
      }
    },
    "/auth/member/refresh": {
      "post": {
        "operationId": "auth_member_refresh_create",
        "description": "Session Extension: extends sliding idle timeout.",
        "tags": [
          "auth"
        ],
        "security": [
          {
            "MemberSessionCookie": []
          },
          {
            "AdminSessionCookie": []
          },
          {
            "PlatformSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/auth/member/register": {
      "post": {
        "operationId": "auth_member_register_create",
        "summary": "Member Registration",
        "tags": [
          "auth"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/MemberRegisterRequestRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/MemberRegisterRequestRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/MemberRegisterRequestRequest"
              }
            }
          },
          "required": true
        },
        "security": [
          {}
        ],
        "responses": {
          "201": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AuthSessionResponse"
                }
              }
            },
            "description": ""
          },
          "409": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/auth/member/session": {
      "get": {
        "operationId": "auth_member_session_retrieve",
        "description": "Base session view that bootstraps XSRF-TOKEN on GET (both 200 and unauthenticated 401).",
        "tags": [
          "auth"
        ],
        "security": [
          {
            "MemberSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AuthSessionResponse"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/auth/platform/login": {
      "post": {
        "operationId": "auth_platform_login_create",
        "tags": [
          "auth"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/LoginRequestRequest"
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "$ref": "#/components/schemas/LoginRequestRequest"
              }
            },
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/LoginRequestRequest"
              }
            }
          },
          "required": true
        },
        "security": [
          {}
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AuthSessionResponse"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/auth/platform/logout": {
      "post": {
        "operationId": "auth_platform_logout_create",
        "tags": [
          "auth"
        ],
        "security": [
          {
            "MemberSessionCookie": []
          },
          {
            "AdminSessionCookie": []
          },
          {
            "PlatformSessionCookie": []
          },
          {}
        ],
        "responses": {
          "204": {
            "description": "No response body"
          }
        }
      }
    },
    "/auth/platform/session": {
      "get": {
        "operationId": "auth_platform_session_retrieve",
        "description": "Base session view that bootstraps XSRF-TOKEN on GET (both 200 and unauthenticated 401).",
        "tags": [
          "auth"
        ],
        "security": [
          {
            "PlatformSessionCookie": []
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AuthSessionResponse"
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/healthz": {
      "get": {
        "operationId": "healthz_retrieve",
        "description": "Tenant-independent liveness health check returning 200 OK.",
        "summary": "Liveness Probe",
        "tags": [
          "healthz"
        ],
        "security": [
          {}
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/readyz": {
      "get": {
        "operationId": "readyz_retrieve",
        "description": "Tenant-independent readiness probe verifying database and cache availability.",
        "summary": "Readiness Probe",
        "tags": [
          "readyz"
        ],
        "security": [
          {}
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          },
          "503": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/webhooks/payments/mpesa": {
      "post": {
        "operationId": "webhooks_payments_mpesa_create",
        "description": "WH-PAY-001: Safaricom Daraja STK push asynchronous callback handler.",
        "summary": "M-Pesa STK Callback",
        "tags": [
          "webhooks"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "type": "object",
                "additionalProperties": {}
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "type": "object",
                "additionalProperties": {}
              }
            },
            "multipart/form-data": {
              "schema": {
                "type": "object",
                "additionalProperties": {}
              }
            }
          }
        },
        "security": [
          {}
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          }
        }
      }
    },
    "/webhooks/payments/stripe": {
      "post": {
        "operationId": "webhooks_payments_stripe_create",
        "description": "WH-PAY-002: Stripe webhook event handler.",
        "summary": "Stripe Event Webhook",
        "tags": [
          "webhooks"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "type": "object",
                "additionalProperties": {}
              }
            },
            "application/x-www-form-urlencoded": {
              "schema": {
                "type": "object",
                "additionalProperties": {}
              }
            },
            "multipart/form-data": {
              "schema": {
                "type": "object",
                "additionalProperties": {}
              }
            }
          }
        },
        "security": [
          {}
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "additionalProperties": {}
                }
              }
            },
            "description": ""
          }
        }
      }
    }
  },
  "components": {
    "schemas": {
      "AdminBookingCheckInRequest": {
        "type": "object",
        "description": "ADM-BKG-004: Check-in arrival ceremony payload assigning physical room.",
        "properties": {
          "roomId": {
            "type": "string",
            "format": "uuid"
          }
        },
        "required": [
          "roomId"
        ]
      },
      "AdminBookingListItem": {
        "type": "object",
        "description": "ADM-BKG-001: Staff view of hotel stay reservations.",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "reference": {
            "type": "string"
          },
          "status": {
            "type": "string"
          },
          "roomTypeId": {
            "type": "string",
            "format": "uuid"
          },
          "memberLinked": {
            "type": "boolean",
            "readOnly": true
          },
          "roomTitle": {
            "type": "string"
          },
          "roomNumber": {
            "type": "string",
            "readOnly": true
          },
          "guestName": {
            "type": "string",
            "readOnly": true
          },
          "guestEmail": {
            "type": "string"
          },
          "guestPhone": {
            "type": "string"
          },
          "checkIn": {
            "type": "string",
            "format": "date"
          },
          "checkOut": {
            "type": "string",
            "format": "date"
          },
          "nights": {
            "type": "integer"
          },
          "adults": {
            "type": "integer"
          },
          "children": {
            "type": "integer"
          },
          "totalMinor": {
            "type": "integer"
          },
          "currency": {
            "type": "string"
          },
          "createdAt": {
            "type": "string",
            "format": "date-time"
          },
          "version": {
            "type": "integer"
          }
        },
        "required": [
          "adults",
          "checkIn",
          "checkOut",
          "children",
          "createdAt",
          "currency",
          "guestEmail",
          "guestName",
          "guestPhone",
          "id",
          "memberLinked",
          "nights",
          "reference",
          "roomNumber",
          "roomTitle",
          "roomTypeId",
          "status",
          "totalMinor",
          "version"
        ]
      },
      "AdminGuestListItem": {
        "type": "object",
        "description": "ADM-GST-001: Tenant-scoped guest CRM profile aggregated from members & bookings.",
        "properties": {
          "id": {
            "type": "string"
          },
          "name": {
            "type": "string"
          },
          "email": {
            "type": "string",
            "format": "email"
          },
          "phone": {
            "type": "string"
          },
          "staysCount": {
            "type": "integer"
          },
          "stays": {
            "type": "string"
          },
          "lifetimeValue": {
            "type": "number",
            "format": "double"
          },
          "currency": {
            "type": "string"
          },
          "segment": {
            "type": "string"
          },
          "nextVisit": {
            "type": "string"
          },
          "nextVisitDetails": {
            "type": "string"
          },
          "preferences": {
            "type": "string"
          },
          "notes": {
            "type": "string"
          },
          "createdAt": {
            "type": [
              "string",
              "null"
            ],
            "format": "date-time"
          }
        },
        "required": [
          "createdAt",
          "currency",
          "email",
          "id",
          "lifetimeValue",
          "name",
          "nextVisit",
          "nextVisitDetails",
          "notes",
          "phone",
          "preferences",
          "segment",
          "stays",
          "staysCount"
        ]
      },
      "AdminKitchenOrder": {
        "type": "object",
        "description": "ADM-KIT-001: Kitchen order ticket for Kanban board.",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "sequentialId": {
            "type": "string"
          },
          "fulfillment": {
            "type": "string"
          },
          "status": {
            "type": "string"
          },
          "tableNumber": {
            "type": "string",
            "readOnly": true
          },
          "roomNumber": {
            "type": "string"
          },
          "customerName": {
            "type": "string"
          },
          "specialInstructions": {
            "type": "string"
          },
          "items": {
            "type": "array",
            "items": {
              "$ref": "#/components/schemas/AdminKitchenOrderItem"
            }
          },
          "version": {
            "type": "integer"
          },
          "createdAt": {
            "type": "string",
            "format": "date-time"
          },
          "updatedAt": {
            "type": "string",
            "format": "date-time"
          }
        },
        "required": [
          "createdAt",
          "customerName",
          "fulfillment",
          "id",
          "items",
          "roomNumber",
          "sequentialId",
          "specialInstructions",
          "status",
          "tableNumber",
          "updatedAt",
          "version"
        ]
      },
      "AdminKitchenOrderItem": {
        "type": "object",
        "description": "Line item displayed on kitchen display system / Kanban ticket.",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "itemName": {
            "type": "string"
          },
          "quantity": {
            "type": "integer"
          },
          "station": {
            "type": "string"
          },
          "specialNotes": {
            "type": "string"
          },
          "modifiers": {
            "type": "array",
            "items": {
              "type": "string"
            }
          }
        },
        "required": [
          "id",
          "itemName",
          "quantity",
          "specialNotes",
          "station"
        ]
      },
      "AdminMenuItem": {
        "type": "object",
        "description": "ADM-MNU-001: Staff view of menu item with cost and station.",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "categoryId": {
            "type": "string",
            "format": "uuid"
          },
          "categoryName": {
            "type": "string",
            "readOnly": true
          },
          "name": {
            "type": "string"
          },
          "slug": {
            "type": "string"
          },
          "description": {
            "type": "string"
          },
          "priceMinor": {
            "type": "integer"
          },
          "currency": {
            "type": "string"
          },
          "station": {
            "type": "string"
          },
          "dietaryTags": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "allergens": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "imageUrl": {
            "type": "string"
          },
          "isAvailable": {
            "type": "boolean"
          },
          "version": {
            "type": "integer"
          },
          "updatedAt": {
            "type": "string",
            "format": "date-time"
          }
        },
        "required": [
          "allergens",
          "categoryId",
          "categoryName",
          "currency",
          "description",
          "dietaryTags",
          "id",
          "imageUrl",
          "isAvailable",
          "name",
          "priceMinor",
          "slug",
          "station",
          "updatedAt",
          "version"
        ]
      },
      "AdminMenuItemCreateUpdateRequest": {
        "type": "object",
        "description": "ADM-MNU-002 & ADM-MNU-003: Create or update menu item details.",
        "properties": {
          "categoryId": {
            "type": "string",
            "format": "uuid"
          },
          "category": {
            "type": "string",
            "writeOnly": true,
            "minLength": 1,
            "maxLength": 100
          },
          "name": {
            "type": "string",
            "minLength": 1,
            "maxLength": 255
          },
          "slug": {
            "oneOf": [
              {
                "type": "string",
                "maxLength": 255,
                "pattern": "^[-a-zA-Z0-9_]+$"
              },
              {
                "type": "string",
                "maxLength": 0
              }
            ]
          },
          "description": {
            "type": "string",
            "default": ""
          },
          "priceMinor": {
            "type": "integer"
          },
          "currency": {
            "type": "string",
            "minLength": 1,
            "default": "KES",
            "maxLength": 3
          },
          "station": {
            "allOf": [
              {
                "$ref": "#/components/schemas/StationEnum"
              }
            ],
            "default": "kitchen"
          },
          "dietaryTags": {
            "type": "array",
            "items": {
              "type": "string",
              "minLength": 1
            }
          },
          "allergens": {
            "type": "array",
            "items": {
              "type": "string",
              "minLength": 1
            }
          },
          "imageUrl": {
            "type": "string",
            "default": ""
          },
          "isAvailable": {
            "type": "boolean",
            "default": true
          }
        },
        "required": [
          "name",
          "priceMinor"
        ]
      },
      "AdminPaymentRefundRequestRequest": {
        "type": "object",
        "description": "ADM-PAY-002: Refund request payload.",
        "properties": {
          "reason": {
            "type": "string",
            "minLength": 1,
            "maxLength": 500
          }
        },
        "required": [
          "reason"
        ]
      },
      "AdminPaymentRefundResponse": {
        "type": "object",
        "description": "ADM-PAY-002: Updated transaction and refreshed tenant summary.",
        "properties": {
          "payment": {
            "$ref": "#/components/schemas/AdminPaymentTransaction"
          },
          "summary": {
            "$ref": "#/components/schemas/AdminPaymentsSummary"
          }
        },
        "required": [
          "payment",
          "summary"
        ]
      },
      "AdminPaymentTransaction": {
        "type": "object",
        "description": "ADM-PAY-001: Tenant-scoped payment transaction ledger item.",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "reference": {
            "type": "string"
          },
          "tenantId": {
            "type": "string",
            "format": "uuid"
          },
          "guestName": {
            "type": "string"
          },
          "description": {
            "type": "string"
          },
          "gateway": {
            "type": "string"
          },
          "paymentMethod": {
            "type": "string"
          },
          "method": {
            "type": "string"
          },
          "methodDisplay": {
            "type": "string"
          },
          "amountMinor": {
            "type": "integer"
          },
          "amount": {
            "type": "number",
            "format": "double"
          },
          "currency": {
            "type": "string"
          },
          "status": {
            "type": "string"
          },
          "displayStatus": {
            "type": "string"
          },
          "bookingId": {
            "type": [
              "string",
              "null"
            ],
            "format": "uuid"
          },
          "orderId": {
            "type": [
              "string",
              "null"
            ],
            "format": "uuid"
          },
          "gatewayReference": {
            "type": "string"
          },
          "phoneNumber": {
            "type": "string"
          },
          "failureReason": {
            "type": "string"
          },
          "refundReason": {
            "type": "string"
          },
          "createdAt": {
            "type": "string",
            "format": "date-time"
          },
          "updatedAt": {
            "type": "string",
            "format": "date-time"
          },
          "version": {
            "type": "integer"
          }
        },
        "required": [
          "amount",
          "amountMinor",
          "bookingId",
          "createdAt",
          "currency",
          "description",
          "displayStatus",
          "failureReason",
          "gateway",
          "gatewayReference",
          "guestName",
          "id",
          "method",
          "methodDisplay",
          "orderId",
          "paymentMethod",
          "phoneNumber",
          "reference",
          "refundReason",
          "status",
          "tenantId",
          "updatedAt",
          "version"
        ]
      },
      "AdminPaymentsListResponse": {
        "type": "object",
        "description": "ADM-PAY-001: Combined tenant payment list and KPI summary.",
        "properties": {
          "items": {
            "type": "array",
            "items": {
              "$ref": "#/components/schemas/AdminPaymentTransaction"
            }
          },
          "summary": {
            "$ref": "#/components/schemas/AdminPaymentsSummary"
          }
        },
        "required": [
          "items",
          "summary"
        ]
      },
      "AdminPaymentsSummary": {
        "type": "object",
        "description": "ADM-PAY-001: Live database KPI aggregates for tenant payments.",
        "properties": {
          "currency": {
            "type": "string"
          },
          "collectedMinor": {
            "type": "integer"
          },
          "succeededCount": {
            "type": "integer"
          },
          "pendingMinor": {
            "type": "integer"
          },
          "pendingCount": {
            "type": "integer"
          },
          "refundedMinor": {
            "type": "integer"
          },
          "refundedCount": {
            "type": "integer"
          },
          "failedCount": {
            "type": "integer"
          },
          "totalCount": {
            "type": "integer"
          },
          "successRate": {
            "type": "number",
            "format": "double"
          }
        },
        "required": [
          "collectedMinor",
          "currency",
          "failedCount",
          "pendingCount",
          "pendingMinor",
          "refundedCount",
          "refundedMinor",
          "succeededCount",
          "successRate",
          "totalCount"
        ]
      },
      "AdminRoomCreateRequest": {
        "type": "object",
        "description": "ADM-ROM-002: Add new room unit (with optional images) to property inventory.",
        "properties": {
          "roomTypeId": {
            "type": "string",
            "format": "uuid"
          },
          "roomNumber": {
            "type": "string",
            "minLength": 1,
            "maxLength": 50
          },
          "floor": {
            "type": "string",
            "default": "",
            "maxLength": 50
          },
          "status": {
            "allOf": [
              {
                "$ref": "#/components/schemas/RoomStatusEnum"
              }
            ],
            "default": "available"
          },
          "notes": {
            "type": "string",
            "default": ""
          },
          "images": {
            "type": "array",
            "items": {
              "type": "string",
              "minLength": 1,
              "maxLength": 13981080
            },
            "maxItems": 5
          }
        },
        "required": [
          "roomNumber",
          "roomTypeId"
        ]
      },
      "AdminRoomListItem": {
        "type": "object",
        "description": "ADM-ROM-001: Staff room unit list item with current status and images.",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "roomNumber": {
            "type": "string"
          },
          "floor": {
            "type": "string"
          },
          "status": {
            "type": "string"
          },
          "statusDisplay": {
            "type": "string",
            "readOnly": true
          },
          "notes": {
            "type": "string"
          },
          "images": {
            "type": "array",
            "items": {
              "type": "string"
            },
            "readOnly": true
          },
          "roomType": {
            "type": "object",
            "additionalProperties": {},
            "readOnly": true
          },
          "version": {
            "type": "integer"
          },
          "updatedAt": {
            "type": "string",
            "format": "date-time"
          }
        },
        "required": [
          "floor",
          "id",
          "images",
          "notes",
          "roomNumber",
          "roomType",
          "status",
          "statusDisplay",
          "updatedAt",
          "version"
        ]
      },
      "AdminRoomType": {
        "type": "object",
        "description": "ADM-CAT-001: Staff room type specification, including images and live status summary.",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "name": {
            "type": "string"
          },
          "slug": {
            "type": "string"
          },
          "description": {
            "type": "string"
          },
          "baseOccupancy": {
            "type": "integer"
          },
          "maxOccupancy": {
            "type": "integer"
          },
          "basePriceMinor": {
            "type": "integer"
          },
          "currency": {
            "type": "string"
          },
          "priceDisplay": {
            "type": "string",
            "readOnly": true
          },
          "amenities": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "images": {
            "type": "array",
            "items": {
              "type": "string"
            },
            "readOnly": true
          },
          "isPublished": {
            "type": "boolean"
          },
          "status": {
            "type": "string",
            "readOnly": true
          },
          "statusDisplay": {
            "type": "string",
            "readOnly": true
          },
          "availableUnits": {
            "type": "integer",
            "readOnly": true
          },
          "occupiedUnits": {
            "type": "integer",
            "readOnly": true
          },
          "totalUnits": {
            "type": "integer",
            "readOnly": true
          },
          "version": {
            "type": "integer"
          },
          "createdAt": {
            "type": "string",
            "format": "date-time"
          },
          "updatedAt": {
            "type": "string",
            "format": "date-time"
          }
        },
        "required": [
          "availableUnits",
          "baseOccupancy",
          "basePriceMinor",
          "createdAt",
          "currency",
          "description",
          "id",
          "images",
          "isPublished",
          "maxOccupancy",
          "name",
          "occupiedUnits",
          "priceDisplay",
          "slug",
          "status",
          "statusDisplay",
          "totalUnits",
          "updatedAt",
          "version"
        ]
      },
      "AdminRoomTypeCreateRequest": {
        "type": "object",
        "properties": {
          "name": {
            "type": "string",
            "minLength": 1,
            "maxLength": 255
          },
          "description": {
            "type": "string",
            "minLength": 1
          },
          "basePriceMinor": {
            "type": "integer",
            "maximum": 9007199254740991,
            "minimum": 100,
            "format": "int64"
          },
          "baseOccupancy": {
            "type": "integer",
            "maximum": 20,
            "minimum": 1,
            "default": 2
          },
          "maxOccupancy": {
            "type": "integer",
            "maximum": 20,
            "minimum": 1,
            "default": 2
          },
          "amenities": {
            "type": "array",
            "items": {
              "type": "string",
              "minLength": 1,
              "maxLength": 100
            }
          },
          "images": {
            "type": "array",
            "items": {
              "type": "string",
              "minLength": 1,
              "maxLength": 13981080
            },
            "maxItems": 5
          },
          "isPublished": {
            "type": "boolean",
            "default": false
          }
        },
        "required": [
          "basePriceMinor",
          "description",
          "name"
        ]
      },
      "AdminRoomTypePage": {
        "type": "object",
        "properties": {
          "items": {
            "type": "array",
            "items": {
              "$ref": "#/components/schemas/AdminRoomType"
            }
          },
          "nextCursor": {
            "type": [
              "string",
              "null"
            ]
          },
          "hasMore": {
            "type": "boolean"
          },
          "canCreate": {
            "type": "boolean"
          }
        },
        "required": [
          "canCreate",
          "hasMore",
          "items",
          "nextCursor"
        ]
      },
      "AdminRoomTypeUpdateRequest": {
        "type": "object",
        "properties": {
          "name": {
            "type": "string",
            "minLength": 1,
            "maxLength": 255
          },
          "description": {
            "type": "string"
          },
          "basePriceMinor": {
            "type": "integer",
            "maximum": 9007199254740991,
            "minimum": 100,
            "format": "int64"
          },
          "baseOccupancy": {
            "type": "integer",
            "maximum": 20,
            "minimum": 1
          },
          "maxOccupancy": {
            "type": "integer",
            "maximum": 20,
            "minimum": 1
          },
          "amenities": {
            "type": "array",
            "items": {
              "type": "string",
              "minLength": 1,
              "maxLength": 100
            }
          },
          "images": {
            "type": "array",
            "items": {
              "type": "string",
              "minLength": 1,
              "maxLength": 13981080
            },
            "maxItems": 5
          },
          "isPublished": {
            "type": "boolean"
          }
        }
      },
      "AdminRoomUpdateRequest": {
        "type": "object",
        "description": "Update physical room unit details, status, and images (add or remove).",
        "properties": {
          "roomTypeId": {
            "type": "string",
            "format": "uuid"
          },
          "roomNumber": {
            "type": "string",
            "minLength": 1,
            "maxLength": 50
          },
          "floor": {
            "type": "string",
            "maxLength": 50
          },
          "status": {
            "$ref": "#/components/schemas/RoomStatusEnum"
          },
          "notes": {
            "type": "string"
          },
          "images": {
            "type": "array",
            "items": {
              "type": "string",
              "minLength": 1,
              "maxLength": 13981080
            },
            "maxItems": 5
          }
        }
      },
      "AdminServiceCreateRequest": {
        "type": "object",
        "description": "ADM-SRV-002: Create service / spa / transfer offering.",
        "properties": {
          "name": {
            "type": "string",
            "minLength": 1,
            "maxLength": 255
          },
          "slug": {
            "type": "string",
            "minLength": 1,
            "maxLength": 255,
            "pattern": "^[-a-zA-Z0-9_]+$"
          },
          "category": {
            "type": "string",
            "minLength": 1,
            "default": "Experiences",
            "maxLength": 100
          },
          "tag": {
            "type": "string",
            "default": "",
            "maxLength": 50
          },
          "headline": {
            "type": "string",
            "default": "",
            "maxLength": 255
          },
          "description": {
            "type": "string",
            "default": ""
          },
          "fullDescription": {
            "type": "string",
            "default": ""
          },
          "duration": {
            "type": "string",
            "default": "",
            "maxLength": 100
          },
          "priceKes": {
            "type": "integer",
            "default": 0
          },
          "basePriceMinor": {
            "type": "integer",
            "default": 0
          },
          "currency": {
            "type": "string",
            "minLength": 1,
            "default": "KES",
            "maxLength": 3
          },
          "priceDisplay": {
            "type": "string",
            "default": "",
            "maxLength": 100
          },
          "imageUrl": {
            "type": "string",
            "default": "",
            "maxLength": 500
          },
          "imageAlt": {
            "type": "string",
            "default": "",
            "maxLength": 255
          },
          "images": {
            "type": "array",
            "items": {
              "type": "string",
              "minLength": 1,
              "maxLength": 13981048
            },
            "maxItems": 5
          },
          "inclusions": {
            "type": "array",
            "items": {
              "type": "string",
              "minLength": 1
            }
          },
          "schedule": {
            "type": "string",
            "default": "",
            "maxLength": 255
          },
          "location": {
            "type": "string",
            "default": "",
            "maxLength": 255
          },
          "status": {
            "allOf": [
              {
                "$ref": "#/components/schemas/AdminServiceCreateStatusEnum"
              }
            ],
            "default": "draft"
          },
          "isPublished": {
            "type": "boolean",
            "default": false
          },
          "sortOrder": {
            "type": "integer",
            "default": 0
          }
        },
        "required": [
          "name",
          "slug"
        ]
      },
      "AdminServiceCreateStatusEnum": {
        "enum": [
          "draft",
          "published",
          "archived"
        ],
        "type": "string",
        "description": "* `draft` - draft\n* `published` - published\n* `archived` - archived"
      },
      "AdminServiceListItem": {
        "type": "object",
        "description": "ADM-SRV-001: Staff view of catalog service/experience item.",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "name": {
            "type": "string"
          },
          "slug": {
            "type": "string"
          },
          "category": {
            "type": "string"
          },
          "tag": {
            "type": "string"
          },
          "headline": {
            "type": "string"
          },
          "description": {
            "type": "string"
          },
          "fullDescription": {
            "type": "string"
          },
          "duration": {
            "type": "string"
          },
          "priceKes": {
            "type": "integer",
            "readOnly": true
          },
          "price": {
            "type": "integer",
            "readOnly": true
          },
          "basePriceMinor": {
            "type": "integer"
          },
          "currency": {
            "type": "string"
          },
          "priceDisplay": {
            "type": "string",
            "readOnly": true
          },
          "imageUrl": {
            "type": "string"
          },
          "imageAlt": {
            "type": "string"
          },
          "inclusions": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "schedule": {
            "type": "string"
          },
          "location": {
            "type": "string"
          },
          "status": {
            "type": "string"
          },
          "isPublished": {
            "type": "boolean"
          },
          "visibility": {
            "type": "string",
            "readOnly": true
          },
          "sortOrder": {
            "type": "integer"
          },
          "version": {
            "type": "integer"
          }
        },
        "required": [
          "basePriceMinor",
          "category",
          "currency",
          "description",
          "duration",
          "fullDescription",
          "headline",
          "id",
          "imageAlt",
          "imageUrl",
          "inclusions",
          "isPublished",
          "location",
          "name",
          "price",
          "priceDisplay",
          "priceKes",
          "schedule",
          "slug",
          "sortOrder",
          "status",
          "tag",
          "version",
          "visibility"
        ]
      },
      "AdminServicePublishRequest": {
        "type": "object",
        "description": "ADM-SRV-003: Toggle or update service published status.",
        "properties": {
          "publish": {
            "type": "boolean",
            "default": true
          }
        }
      },
      "AdminStaffCreateRequestRequest": {
        "type": "object",
        "description": "ADM-STF-002: Tenant admin creates an employee account with autogenerated credentials.",
        "properties": {
          "email": {
            "type": "string",
            "format": "email",
            "minLength": 1,
            "maxLength": 255
          },
          "firstName": {
            "type": "string",
            "maxLength": 150
          },
          "first_name": {
            "type": "string",
            "maxLength": 150
          },
          "lastName": {
            "type": "string",
            "maxLength": 150
          },
          "last_name": {
            "type": "string",
            "maxLength": 150
          },
          "name": {
            "type": "string",
            "maxLength": 255
          },
          "phone": {
            "type": "string",
            "default": "",
            "maxLength": 32
          },
          "role": {
            "type": "string",
            "minLength": 1,
            "default": "staff",
            "maxLength": 50
          }
        },
        "required": [
          "email"
        ]
      },
      "AdminStaffListItem": {
        "type": "object",
        "description": "ADM-STF-001: Tenant employee directory item.",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "email": {
            "type": "string",
            "format": "email"
          },
          "firstName": {
            "type": "string"
          },
          "lastName": {
            "type": "string"
          },
          "name": {
            "type": "string",
            "readOnly": true
          },
          "phone": {
            "type": [
              "string",
              "null"
            ]
          },
          "role": {
            "type": "string"
          },
          "isActive": {
            "type": "boolean"
          },
          "mustChangePassword": {
            "type": "boolean"
          },
          "tempPasswordExpiresAt": {
            "type": [
              "string",
              "null"
            ],
            "format": "date-time"
          },
          "createdAt": {
            "type": "string",
            "format": "date-time"
          }
        },
        "required": [
          "createdAt",
          "email",
          "firstName",
          "id",
          "isActive",
          "lastName",
          "mustChangePassword",
          "name",
          "role",
          "tempPasswordExpiresAt"
        ]
      },
      "AdminStaffResetPasswordRequestRequest": {
        "type": "object",
        "description": "Optional reason when tenant admin resets an employee's password.",
        "properties": {
          "reason": {
            "type": "string",
            "default": "",
            "maxLength": 1000
          }
        }
      },
      "AdminStayChange": {
        "type": "object",
        "description": "ADM-BKG-001: Staff view of hotel stay reservations.",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "reference": {
            "type": "string"
          },
          "status": {
            "type": "string"
          },
          "roomTypeId": {
            "type": "string",
            "format": "uuid"
          },
          "memberLinked": {
            "type": "boolean",
            "readOnly": true
          },
          "roomTitle": {
            "type": "string"
          },
          "roomNumber": {
            "type": "string",
            "readOnly": true
          },
          "guestName": {
            "type": "string",
            "readOnly": true
          },
          "guestEmail": {
            "type": "string"
          },
          "guestPhone": {
            "type": "string"
          },
          "checkIn": {
            "type": "string",
            "format": "date"
          },
          "checkOut": {
            "type": "string",
            "format": "date"
          },
          "nights": {
            "type": "integer"
          },
          "adults": {
            "type": "integer"
          },
          "children": {
            "type": "integer"
          },
          "totalMinor": {
            "type": "integer"
          },
          "currency": {
            "type": "string"
          },
          "createdAt": {
            "type": "string",
            "format": "date-time"
          },
          "version": {
            "type": "integer"
          },
          "roomId": {
            "type": "string",
            "format": "uuid"
          },
          "roomStatus": {
            "type": "string"
          },
          "roomVersion": {
            "type": "integer"
          }
        },
        "required": [
          "adults",
          "checkIn",
          "checkOut",
          "children",
          "createdAt",
          "currency",
          "guestEmail",
          "guestName",
          "guestPhone",
          "id",
          "memberLinked",
          "nights",
          "reference",
          "roomId",
          "roomNumber",
          "roomStatus",
          "roomTitle",
          "roomTypeId",
          "roomVersion",
          "status",
          "totalMinor",
          "version"
        ]
      },
      "AdminStayCode": {
        "type": "object",
        "description": "ADM-BKG-001: Staff view of hotel stay reservations.",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "reference": {
            "type": "string"
          },
          "status": {
            "type": "string"
          },
          "roomTypeId": {
            "type": "string",
            "format": "uuid"
          },
          "memberLinked": {
            "type": "boolean",
            "readOnly": true
          },
          "roomTitle": {
            "type": "string"
          },
          "roomNumber": {
            "type": "string",
            "readOnly": true
          },
          "guestName": {
            "type": "string",
            "readOnly": true
          },
          "guestEmail": {
            "type": "string"
          },
          "guestPhone": {
            "type": "string"
          },
          "checkIn": {
            "type": "string",
            "format": "date"
          },
          "checkOut": {
            "type": "string",
            "format": "date"
          },
          "nights": {
            "type": "integer"
          },
          "adults": {
            "type": "integer"
          },
          "children": {
            "type": "integer"
          },
          "totalMinor": {
            "type": "integer"
          },
          "currency": {
            "type": "string"
          },
          "createdAt": {
            "type": "string",
            "format": "date-time"
          },
          "version": {
            "type": "integer"
          },
          "roomId": {
            "type": "string",
            "format": "uuid"
          },
          "roomStatus": {
            "type": "string"
          },
          "roomVersion": {
            "type": "integer"
          },
          "linkCode": {
            "type": "string",
            "readOnly": true
          },
          "linkCodeExpiresAt": {
            "type": "string",
            "format": "date-time"
          }
        },
        "required": [
          "adults",
          "checkIn",
          "checkOut",
          "children",
          "createdAt",
          "currency",
          "guestEmail",
          "guestName",
          "guestPhone",
          "id",
          "linkCode",
          "linkCodeExpiresAt",
          "memberLinked",
          "nights",
          "reference",
          "roomId",
          "roomNumber",
          "roomStatus",
          "roomTitle",
          "roomTypeId",
          "roomVersion",
          "status",
          "totalMinor",
          "version"
        ]
      },
      "AdminTableListItem": {
        "type": "object",
        "description": "ADM-TAB-001: Staff view of restaurant table inventory.",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "tableNumber": {
            "type": "string"
          },
          "capacity": {
            "type": "integer"
          },
          "station": {
            "type": "string"
          },
          "status": {
            "type": "string"
          },
          "qrToken": {
            "type": "string"
          },
          "isActive": {
            "type": "boolean"
          },
          "version": {
            "type": "integer"
          }
        },
        "required": [
          "capacity",
          "id",
          "isActive",
          "qrToken",
          "station",
          "status",
          "tableNumber",
          "version"
        ]
      },
      "AdminTableReservationCreateRequest": {
        "type": "object",
        "description": "ADM-TAB-004: Create scheduled table reservation by staff.",
        "properties": {
          "customerName": {
            "type": "string",
            "minLength": 1,
            "maxLength": 255
          },
          "customerEmail": {
            "type": "string",
            "format": "email",
            "minLength": 1
          },
          "customerPhone": {
            "type": "string",
            "default": "",
            "maxLength": 50
          },
          "reservationDate": {
            "type": "string",
            "format": "date"
          },
          "slot": {
            "type": "string",
            "minLength": 1,
            "maxLength": 50
          },
          "partySize": {
            "type": "integer",
            "minimum": 1,
            "default": 2
          },
          "seatingArea": {
            "type": "string",
            "minLength": 1,
            "default": "main_dining",
            "maxLength": 50
          },
          "specialRequests": {
            "type": "string",
            "default": ""
          },
          "tableId": {
            "type": [
              "string",
              "null"
            ],
            "format": "uuid"
          }
        },
        "required": [
          "customerEmail",
          "customerName",
          "reservationDate",
          "slot"
        ]
      },
      "AdminTableReservationListItem": {
        "type": "object",
        "description": "ADM-TAB-003: Staff view of scheduled dining table reservations.",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "reference": {
            "type": "string"
          },
          "status": {
            "type": "string"
          },
          "tableNumber": {
            "type": "string",
            "readOnly": true
          },
          "customerName": {
            "type": "string"
          },
          "customerEmail": {
            "type": "string"
          },
          "customerPhone": {
            "type": "string"
          },
          "reservationDate": {
            "type": "string",
            "format": "date"
          },
          "slot": {
            "type": "string"
          },
          "partySize": {
            "type": "integer"
          },
          "seatingArea": {
            "type": "string"
          },
          "specialRequests": {
            "type": "string"
          },
          "createdAt": {
            "type": "string",
            "format": "date-time"
          },
          "version": {
            "type": "integer"
          }
        },
        "required": [
          "createdAt",
          "customerEmail",
          "customerName",
          "customerPhone",
          "id",
          "partySize",
          "reference",
          "reservationDate",
          "seatingArea",
          "slot",
          "specialRequests",
          "status",
          "tableNumber",
          "version"
        ]
      },
      "AdminTableStatusUpdateStatusEnum": {
        "enum": [
          "available",
          "occupied",
          "reserved"
        ],
        "type": "string",
        "description": "* `available` - available\n* `occupied` - occupied\n* `reserved` - reserved"
      },
      "AdminTimelineBar": {
        "type": "object",
        "description": "Timeline bar representing a confirmed or in-house stay.",
        "properties": {
          "bookingId": {
            "type": "string"
          },
          "guestName": {
            "type": "string"
          },
          "startDate": {
            "type": "string"
          },
          "endDate": {
            "type": "string"
          },
          "color": {
            "$ref": "#/components/schemas/ColorEnum"
          },
          "status": {
            "$ref": "#/components/schemas/AdminTimelineBarStatusEnum"
          }
        },
        "required": [
          "bookingId",
          "color",
          "endDate",
          "guestName",
          "startDate",
          "status"
        ]
      },
      "AdminTimelineBarStatusEnum": {
        "enum": [
          "confirmed",
          "in_house"
        ],
        "type": "string",
        "description": "* `confirmed` - confirmed\n* `in_house` - in_house"
      },
      "AdminTimelineRow": {
        "type": "object",
        "description": "ADM-BKG-002: Timeline matrix row for a physical room.",
        "properties": {
          "roomLabel": {
            "type": "string"
          },
          "roomNumber": {
            "type": "string"
          },
          "bars": {
            "type": "array",
            "items": {
              "$ref": "#/components/schemas/AdminTimelineBar"
            }
          }
        },
        "required": [
          "bars",
          "roomLabel",
          "roomNumber"
        ]
      },
      "AuthSessionResponse": {
        "type": "object",
        "properties": {
          "user": {
            "$ref": "#/components/schemas/AuthUserResponse"
          },
          "idle_expires_at": {
            "type": "string",
            "format": "date-time"
          },
          "absolute_expires_at": {
            "type": "string",
            "format": "date-time"
          }
        },
        "required": [
          "absolute_expires_at",
          "idle_expires_at",
          "user"
        ]
      },
      "AuthUserResponse": {
        "type": "object",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "email": {
            "type": "string",
            "format": "email"
          },
          "first_name": {
            "type": "string"
          },
          "last_name": {
            "type": "string"
          },
          "phone": {
            "type": [
              "string",
              "null"
            ]
          },
          "audience": {
            "type": "string"
          },
          "role": {
            "type": "string"
          },
          "tenant_id": {
            "type": [
              "string",
              "null"
            ],
            "format": "uuid"
          },
          "must_change_password": {
            "type": "boolean",
            "default": false
          },
          "mustChangePassword": {
            "type": "boolean",
            "default": false
          }
        },
        "required": [
          "audience",
          "email",
          "first_name",
          "id",
          "last_name",
          "phone",
          "tenant_id"
        ]
      },
      "CapabilitiesEnum": {
        "enum": [
          "lodging",
          "dining",
          "experiences",
          "loyalty",
          "crm",
          "aiConcierge",
          "favorites",
          "tableReservations",
          "qrTableOrdering",
          "posQuickBilling",
          "happyHourOffers",
          "splitBill",
          "printerRouting"
        ],
        "type": "string",
        "description": "* `lodging` - lodging\n* `dining` - dining\n* `experiences` - experiences\n* `loyalty` - loyalty\n* `crm` - crm\n* `aiConcierge` - aiConcierge\n* `favorites` - favorites\n* `tableReservations` - tableReservations\n* `qrTableOrdering` - qrTableOrdering\n* `posQuickBilling` - posQuickBilling\n* `happyHourOffers` - happyHourOffers\n* `splitBill` - splitBill\n* `printerRouting` - printerRouting"
      },
      "ChangePasswordRequestRequest": {
        "type": "object",
        "properties": {
          "currentPassword": {
            "type": "string",
            "writeOnly": true,
            "minLength": 1,
            "maxLength": 128
          },
          "current_password": {
            "type": "string",
            "writeOnly": true,
            "minLength": 1,
            "maxLength": 128
          },
          "newPassword": {
            "type": "string",
            "writeOnly": true,
            "minLength": 1,
            "maxLength": 128
          },
          "new_password": {
            "type": "string",
            "writeOnly": true,
            "minLength": 1,
            "maxLength": 128
          }
        }
      },
      "ColorEnum": {
        "enum": [
          "gold",
          "dark"
        ],
        "type": "string",
        "description": "* `gold` - gold\n* `dark` - dark"
      },
      "ExperienceReviewPage": {
        "type": "object",
        "properties": {
          "nextCursor": {
            "type": [
              "string",
              "null"
            ]
          },
          "hasMore": {
            "type": "boolean"
          },
          "items": {
            "type": "array",
            "items": {
              "$ref": "#/components/schemas/Review"
            }
          },
          "count": {
            "type": "integer"
          },
          "average": {
            "type": [
              "number",
              "null"
            ],
            "format": "double"
          }
        },
        "required": [
          "average",
          "count",
          "hasMore",
          "items",
          "nextCursor"
        ]
      },
      "FulfillmentEnum": {
        "enum": [
          "dine_in",
          "takeaway",
          "delivery",
          "room_service"
        ],
        "type": "string",
        "description": "* `dine_in` - dine_in\n* `takeaway` - takeaway\n* `delivery` - delivery\n* `room_service` - room_service"
      },
      "KitchenOrderStatusEnum": {
        "enum": [
          "received",
          "preparing",
          "ready",
          "ready_for_pickup",
          "on_the_way",
          "dispatched",
          "served",
          "collected",
          "delivered",
          "completed",
          "cancelled"
        ],
        "type": "string",
        "description": "* `received` - received\n* `preparing` - preparing\n* `ready` - ready\n* `ready_for_pickup` - ready_for_pickup\n* `on_the_way` - on_the_way\n* `dispatched` - dispatched\n* `served` - served\n* `collected` - collected\n* `delivered` - delivered\n* `completed` - completed\n* `cancelled` - cancelled"
      },
      "LinkStayRequest": {
        "type": "object",
        "properties": {
          "code": {
            "type": "string",
            "minLength": 1,
            "maxLength": 32
          }
        },
        "required": [
          "code"
        ]
      },
      "LoginRequestRequest": {
        "type": "object",
        "properties": {
          "identifier": {
            "type": "string",
            "minLength": 1,
            "maxLength": 255
          },
          "password": "***REDACTED***"
        },
        "required": [
          "identifier",
          "password"
        ]
      },
      "MemberBooking": {
        "type": "object",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "experienceId": {
            "type": "string",
            "format": "uuid"
          },
          "title": {
            "type": "string"
          },
          "startsAt": {
            "type": "string",
            "format": "date-time"
          },
          "status": {
            "type": "string"
          },
          "rating": {
            "type": [
              "integer",
              "null"
            ]
          },
          "comment": {
            "type": "string"
          },
          "canReview": {
            "type": "boolean",
            "readOnly": true
          }
        },
        "required": [
          "canReview",
          "comment",
          "experienceId",
          "id",
          "rating",
          "startsAt",
          "status",
          "title"
        ]
      },
      "MemberConsent": {
        "type": "object",
        "description": "MBR-CNS-001: Member privacy & GDPR/DPA consent status.",
        "properties": {
          "marketingEmail": {
            "type": "boolean"
          },
          "marketingSms": {
            "type": "boolean"
          },
          "thirdPartyAnalytics": {
            "type": "boolean"
          },
          "essentialCookies": {
            "type": "boolean",
            "readOnly": true
          },
          "consentHistory": {
            "type": "array",
            "items": {},
            "readOnly": true
          },
          "updatedAt": {
            "type": "string",
            "format": "date-time",
            "readOnly": true
          },
          "version": {
            "type": "integer",
            "readOnly": true
          }
        },
        "required": [
          "consentHistory",
          "essentialCookies",
          "marketingEmail",
          "marketingSms",
          "thirdPartyAnalytics",
          "updatedAt",
          "version"
        ]
      },
      "MemberFavorite": {
        "type": "object",
        "description": "MEM-FAV-001 / MEM-FAV-002: Member saved favorite item representation.",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid",
            "readOnly": true
          },
          "category": {
            "type": "string",
            "default": "stays",
            "maxLength": 50
          },
          "itemId": {
            "type": "string",
            "default": ""
          },
          "title": {
            "type": "string",
            "maxLength": 255
          },
          "subtitle": {
            "type": "string",
            "default": "",
            "maxLength": 255
          },
          "imageUrl": {
            "type": "string",
            "default": ""
          },
          "rate": {
            "type": "string",
            "default": "",
            "maxLength": 100
          },
          "link": {
            "type": "string",
            "default": "",
            "maxLength": 500
          },
          "metadata": {
            "type": "object",
            "additionalProperties": {}
          },
          "createdAt": {
            "type": "string",
            "format": "date-time",
            "readOnly": true
          }
        },
        "required": [
          "createdAt",
          "id",
          "title"
        ]
      },
      "MemberFavoriteCreateRequest": {
        "type": "object",
        "description": "MEM-FAV-002: Member favorite create payload.",
        "properties": {
          "category": {
            "type": "string",
            "minLength": 1,
            "default": "stays",
            "maxLength": 50
          },
          "itemId": {
            "type": "string",
            "default": ""
          },
          "title": {
            "type": "string",
            "minLength": 1,
            "maxLength": 255
          },
          "subtitle": {
            "type": "string",
            "default": "",
            "maxLength": 255
          },
          "imageUrl": {
            "type": "string",
            "default": ""
          },
          "rate": {
            "type": "string",
            "default": "",
            "maxLength": 100
          },
          "link": {
            "type": "string",
            "default": "",
            "maxLength": 500
          },
          "metadata": {
            "type": "object",
            "additionalProperties": {}
          }
        },
        "required": [
          "title"
        ]
      },
      "MemberNotification": {
        "type": "object",
        "description": "MBR-NTF-001 / MBR-NTF-002: Member in-app notification representation.",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid",
            "readOnly": true
          },
          "title": {
            "type": "string",
            "maxLength": 255
          },
          "message": {
            "type": "string"
          },
          "notificationType": {
            "type": "string"
          },
          "isRead": {
            "type": "boolean"
          },
          "readAt": {
            "type": [
              "string",
              "null"
            ],
            "format": "date-time"
          },
          "actionUrl": {
            "type": "string",
            "default": ""
          },
          "createdAt": {
            "type": "string",
            "format": "date-time",
            "readOnly": true
          }
        },
        "required": [
          "createdAt",
          "id",
          "isRead",
          "message",
          "notificationType",
          "readAt",
          "title"
        ]
      },
      "MemberPreferences": {
        "type": "object",
        "description": "Strictly validated schema for member stay preferences with 1024-byte size cap.",
        "properties": {
          "pillow": {
            "$ref": "#/components/schemas/PillowEnum"
          },
          "dietary": {
            "type": "array",
            "items": {
              "type": "string",
              "maxLength": 50
            },
            "maxItems": 10
          },
          "roomLocation": {
            "$ref": "#/components/schemas/RoomLocationEnum"
          },
          "newspaper": {
            "type": "string",
            "maxLength": 100
          },
          "specialRequests": {
            "type": "string",
            "maxLength": 500
          }
        }
      },
      "MemberPreferencesRequest": {
        "type": "object",
        "description": "Strictly validated schema for member stay preferences with 1024-byte size cap.",
        "properties": {
          "pillow": {
            "$ref": "#/components/schemas/PillowEnum"
          },
          "dietary": {
            "type": "array",
            "items": {
              "type": "string",
              "minLength": 1,
              "maxLength": 50
            },
            "maxItems": 10
          },
          "roomLocation": {
            "$ref": "#/components/schemas/RoomLocationEnum"
          },
          "newspaper": {
            "type": "string",
            "maxLength": 100
          },
          "specialRequests": {
            "type": "string",
            "maxLength": 500
          }
        }
      },
      "MemberProfile": {
        "type": "object",
        "description": "MBR-PRF-001: Member profile representation.",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid",
            "readOnly": true
          },
          "email": {
            "type": "string",
            "format": "email",
            "readOnly": true
          },
          "firstName": {
            "type": "string"
          },
          "lastName": {
            "type": "string"
          },
          "phone": {
            "type": [
              "string",
              "null"
            ]
          },
          "preferences": {
            "$ref": "#/components/schemas/MemberPreferences"
          },
          "version": {
            "type": "integer",
            "readOnly": true
          }
        },
        "required": [
          "email",
          "firstName",
          "id",
          "lastName",
          "phone",
          "version"
        ]
      },
      "MemberReferral": {
        "type": "object",
        "description": "MBR-REF-001: Member referral program details.",
        "properties": {
          "referralCode": {
            "type": "string",
            "readOnly": true
          },
          "referralUrl": {
            "type": "string",
            "readOnly": true
          },
          "totalReferred": {
            "type": "integer",
            "readOnly": true
          },
          "successfulBookings": {
            "type": "integer",
            "readOnly": true
          },
          "rewardBalanceMinor": {
            "type": "integer",
            "readOnly": true
          },
          "currency": {
            "type": "string",
            "readOnly": true
          }
        },
        "required": [
          "currency",
          "referralCode",
          "referralUrl",
          "rewardBalanceMinor",
          "successfulBookings",
          "totalReferred"
        ]
      },
      "MemberRegisterRequestRequest": {
        "type": "object",
        "properties": {
          "first_name": {
            "type": "string",
            "minLength": 1,
            "maxLength": 150
          },
          "last_name": {
            "type": "string",
            "minLength": 1,
            "maxLength": 150
          },
          "email": {
            "type": "string",
            "format": "email",
            "minLength": 1,
            "maxLength": 255
          },
          "phone": {
            "type": "string",
            "maxLength": 32
          },
          "password": "***REDACTED***",
          "marketing_consent": {
            "type": "boolean",
            "default": false
          }
        },
        "required": [
          "email",
          "first_name",
          "last_name",
          "password"
        ]
      },
      "MemberStay": {
        "type": "object",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "reference": {
            "type": "string"
          },
          "roomNumber": {
            "type": "string",
            "readOnly": true
          },
          "roomTitle": {
            "type": "string"
          },
          "roomSlug": {
            "type": "string"
          },
          "checkIn": {
            "type": "string",
            "format": "date"
          },
          "checkOut": {
            "type": "string",
            "format": "date"
          },
          "nights": {
            "type": "integer"
          },
          "adults": {
            "type": "integer"
          },
          "children": {
            "type": "integer"
          },
          "totalMinor": {
            "type": "integer"
          },
          "status": {
            "type": "string"
          },
          "version": {
            "type": "integer"
          }
        },
        "required": [
          "adults",
          "checkIn",
          "checkOut",
          "children",
          "id",
          "nights",
          "reference",
          "roomNumber",
          "roomSlug",
          "roomTitle",
          "status",
          "totalMinor",
          "version"
        ]
      },
      "MemberStayPage": {
        "type": "object",
        "properties": {
          "items": {
            "type": "array",
            "items": {
              "$ref": "#/components/schemas/MemberStay"
            }
          },
          "nextCursor": {
            "type": [
              "string",
              "null"
            ]
          },
          "hasMore": {
            "type": "boolean"
          }
        },
        "required": [
          "hasMore",
          "items",
          "nextCursor"
        ]
      },
      "MemberVisitPage": {
        "type": "object",
        "properties": {
          "nextCursor": {
            "type": [
              "string",
              "null"
            ]
          },
          "hasMore": {
            "type": "boolean"
          },
          "items": {
            "type": "array",
            "items": {
              "$ref": "#/components/schemas/MemberBooking"
            }
          }
        },
        "required": [
          "hasMore",
          "items",
          "nextCursor"
        ]
      },
      "MethodEnum": {
        "enum": [
          "mpesa",
          "card",
          "mpesa_stk"
        ],
        "type": "string",
        "description": "* `mpesa` - mpesa\n* `card` - card\n* `mpesa_stk` - mpesa_stk"
      },
      "PatchedAdminKitchenOrderStatusUpdateRequest": {
        "type": "object",
        "description": "ADM-KIT-002: Transition order status across fulfillment pipeline.",
        "properties": {
          "status": {
            "$ref": "#/components/schemas/KitchenOrderStatusEnum"
          }
        }
      },
      "PatchedAdminRoomStatusUpdateRequest": {
        "type": "object",
        "description": "ADM-ROM-003: Update room housekeeping / operational status.",
        "properties": {
          "status": {
            "$ref": "#/components/schemas/RoomStatusEnum"
          },
          "notes": {
            "type": "string"
          }
        }
      },
      "PatchedAdminRoomTypeUpdateRequest": {
        "type": "object",
        "properties": {
          "name": {
            "type": "string",
            "minLength": 1,
            "maxLength": 255
          },
          "description": {
            "type": "string"
          },
          "basePriceMinor": {
            "type": "integer",
            "maximum": 9007199254740991,
            "minimum": 100,
            "format": "int64"
          },
          "baseOccupancy": {
            "type": "integer",
            "maximum": 20,
            "minimum": 1
          },
          "maxOccupancy": {
            "type": "integer",
            "maximum": 20,
            "minimum": 1
          },
          "amenities": {
            "type": "array",
            "items": {
              "type": "string",
              "minLength": 1,
              "maxLength": 100
            }
          },
          "images": {
            "type": "array",
            "items": {
              "type": "string",
              "minLength": 1,
              "maxLength": 13981080
            },
            "maxItems": 5
          },
          "isPublished": {
            "type": "boolean"
          }
        }
      },
      "PatchedAdminRoomUpdateRequest": {
        "type": "object",
        "description": "Update physical room unit details, status, and images (add or remove).",
        "properties": {
          "roomTypeId": {
            "type": "string",
            "format": "uuid"
          },
          "roomNumber": {
            "type": "string",
            "minLength": 1,
            "maxLength": 50
          },
          "floor": {
            "type": "string",
            "maxLength": 50
          },
          "status": {
            "$ref": "#/components/schemas/RoomStatusEnum"
          },
          "notes": {
            "type": "string"
          },
          "images": {
            "type": "array",
            "items": {
              "type": "string",
              "minLength": 1,
              "maxLength": 13981080
            },
            "maxItems": 5
          }
        }
      },
      "PatchedAdminTableStatusUpdateRequest": {
        "type": "object",
        "description": "ADM-TAB-002: Update table occupancy status.",
        "properties": {
          "status": {
            "$ref": "#/components/schemas/AdminTableStatusUpdateStatusEnum"
          }
        }
      },
      "PatchedMemberConsentUpdateRequest": {
        "type": "object",
        "description": "MBR-CNS-001: Member privacy consent update request.",
        "properties": {
          "marketingEmail": {
            "type": "boolean"
          },
          "marketingSms": {
            "type": "boolean"
          },
          "thirdPartyAnalytics": {
            "type": "boolean"
          }
        }
      },
      "PatchedMemberProfileUpdateRequest": {
        "type": "object",
        "description": "MBR-PRF-002: Member profile update request.",
        "properties": {
          "firstName": {
            "type": "string",
            "minLength": 1
          },
          "lastName": {
            "type": "string",
            "minLength": 1
          },
          "phone": {
            "type": [
              "string",
              "null"
            ]
          },
          "preferences": {
            "$ref": "#/components/schemas/MemberPreferencesRequest"
          }
        }
      },
      "PatchedPlatformTenantCapabilitiesRequest": {
        "type": "object",
        "properties": {
          "capabilities": {
            "type": "array",
            "items": {
              "$ref": "#/components/schemas/CapabilitiesEnum"
            }
          },
          "expectedCapabilities": {
            "type": "array",
            "items": {
              "type": "string",
              "minLength": 1,
              "maxLength": 64
            }
          },
          "reason": {
            "type": "string",
            "minLength": 5,
            "maxLength": 1000
          }
        }
      },
      "PatchedPlatformTenantStatusUpdateRequestRequest": {
        "type": "object",
        "description": "Request payload for updating tenant status (PLT-TEN-003).",
        "properties": {
          "status": {
            "$ref": "#/components/schemas/PlatformTenantStatusUpdateRequestStatusEnum"
          },
          "reason": {
            "type": "string",
            "minLength": 5,
            "maxLength": 1000
          }
        }
      },
      "PatchedVisitStatusRequest": {
        "type": "object",
        "properties": {
          "status": {
            "$ref": "#/components/schemas/VisitStatusStatusEnum"
          }
        }
      },
      "PillowEnum": {
        "enum": [
          "soft",
          "medium",
          "firm",
          "feather",
          "hypoallergenic"
        ],
        "type": "string",
        "description": "* `soft` - soft\n* `medium` - medium\n* `firm` - firm\n* `feather` - feather\n* `hypoallergenic` - hypoallergenic"
      },
      "PlatformAdminPasswordResetRequestRequest": {
        "type": "object",
        "description": "Optional audit reason for platform superadmin resetting a tenant admin's password.",
        "properties": {
          "reason": {
            "type": "string",
            "default": "",
            "maxLength": 1000
          }
        }
      },
      "PlatformPlan": {
        "type": "object",
        "description": "Platform subscription tier serializer (PLT-PLN-001).",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "name": {
            "type": "string"
          },
          "slug": {
            "type": "string"
          },
          "monthlyPriceMinor": {
            "type": "integer"
          },
          "currency": {
            "type": "string"
          },
          "maxRooms": {
            "type": [
              "integer",
              "null"
            ]
          },
          "features": {
            "type": "array",
            "items": {
              "type": "string"
            }
          }
        },
        "required": [
          "currency",
          "features",
          "id",
          "maxRooms",
          "monthlyPriceMinor",
          "name",
          "slug"
        ]
      },
      "PlatformTenantCapabilitiesResponse": {
        "type": "object",
        "properties": {
          "capabilities": {
            "type": "array",
            "items": {
              "type": "string"
            }
          }
        },
        "required": [
          "capabilities"
        ]
      },
      "PlatformTenantCreateRequestRequest": {
        "type": "object",
        "description": "Request payload for creating a new tenant organization (POST /api/v1/platform/tenants).",
        "properties": {
          "name": {
            "type": "string",
            "minLength": 1,
            "maxLength": 255
          },
          "hotelName": {
            "type": "string",
            "minLength": 1,
            "maxLength": 255
          },
          "slug": {
            "type": "string",
            "maxLength": 63
          },
          "subdomain": {
            "type": "string",
            "maxLength": 255
          },
          "businessType": {
            "type": "string",
            "maxLength": 64
          },
          "business_type": {
            "type": "string",
            "maxLength": 64
          },
          "propertyType": {
            "type": "string",
            "maxLength": 64
          },
          "isDiningOnly": {
            "type": "boolean"
          },
          "is_dining_only": {
            "type": "boolean"
          },
          "country": {
            "type": "string",
            "minLength": 1,
            "default": "KE",
            "maxLength": 64
          },
          "roomsCount": {
            "type": "integer",
            "minimum": 0
          },
          "numberOfRooms": {
            "type": "integer",
            "minimum": 0
          },
          "plan": {
            "type": "string",
            "maxLength": 64
          },
          "planSlug": {
            "type": "string",
            "maxLength": 64
          },
          "features": {
            "type": "array",
            "items": {
              "type": "string",
              "minLength": 1,
              "maxLength": 64
            }
          },
          "capabilities": {
            "type": "array",
            "items": {
              "type": "string",
              "minLength": 1,
              "maxLength": 64
            }
          },
          "fulfillment": {
            "type": "object",
            "additionalProperties": {
              "type": "boolean"
            }
          },
          "ownerEmail": {
            "oneOf": [
              {
                "type": "string",
                "format": "email"
              },
              {
                "type": "string",
                "maxLength": 0
              }
            ]
          },
          "owner_email": {
            "oneOf": [
              {
                "type": "string",
                "format": "email"
              },
              {
                "type": "string",
                "maxLength": 0
              }
            ]
          },
          "status": {
            "allOf": [
              {
                "$ref": "#/components/schemas/PlatformTenantCreateRequestStatusEnum"
              }
            ],
            "default": "active"
          },
          "branding": {
            "type": "object",
            "additionalProperties": {}
          },
          "contact": {
            "type": "object",
            "additionalProperties": {}
          }
        }
      },
      "PlatformTenantCreateRequestStatusEnum": {
        "enum": [
          "active",
          "onboarding",
          "draft",
          "provisioning"
        ],
        "type": "string",
        "description": "* `active` - active\n* `onboarding` - onboarding\n* `draft` - draft\n* `provisioning` - provisioning"
      },
      "PlatformTenantDetail": {
        "type": "object",
        "description": "Full tenant profile for platform administration (PLT-TEN-002).",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid",
            "readOnly": true
          },
          "tenantId": {
            "type": "string",
            "format": "uuid",
            "readOnly": true
          },
          "name": {
            "type": "string"
          },
          "slug": {
            "type": "string"
          },
          "businessType": {
            "type": "string"
          },
          "status": {
            "type": "string"
          },
          "subdomain": {
            "type": "string",
            "readOnly": true
          },
          "url": {
            "type": "string",
            "readOnly": true
          },
          "publicUrl": {
            "type": "string",
            "readOnly": true
          },
          "memberUrl": {
            "type": "string",
            "readOnly": true
          },
          "adminUrl": {
            "type": "string",
            "readOnly": true
          },
          "links": {
            "type": "object",
            "additionalProperties": {
              "type": "string"
            },
            "readOnly": true
          },
          "domains": {
            "type": "array",
            "items": {
              "type": "object",
              "additionalProperties": {}
            },
            "readOnly": true
          },
          "createdAt": {
            "type": "string",
            "format": "date-time"
          },
          "updatedAt": {
            "type": "string",
            "format": "date-time"
          }
        },
        "required": [
          "adminUrl",
          "businessType",
          "createdAt",
          "domains",
          "id",
          "links",
          "memberUrl",
          "name",
          "publicUrl",
          "slug",
          "status",
          "subdomain",
          "tenantId",
          "updatedAt",
          "url"
        ]
      },
      "PlatformTenantItem": {
        "type": "object",
        "description": "Tenant summary item for platform tenant directory (PLT-TEN-001).",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid",
            "readOnly": true
          },
          "tenantId": {
            "type": "string",
            "format": "uuid",
            "readOnly": true
          },
          "name": {
            "type": "string"
          },
          "slug": {
            "type": "string"
          },
          "subdomain": {
            "type": "string",
            "readOnly": true
          },
          "url": {
            "type": "string",
            "readOnly": true
          },
          "publicUrl": {
            "type": "string",
            "readOnly": true
          },
          "memberUrl": {
            "type": "string",
            "readOnly": true
          },
          "adminUrl": {
            "type": "string",
            "readOnly": true
          },
          "links": {
            "type": "object",
            "additionalProperties": {
              "type": "string"
            },
            "readOnly": true
          },
          "country": {
            "type": "string",
            "readOnly": true
          },
          "propertyType": {
            "type": "string",
            "readOnly": true
          },
          "isDiningOnly": {
            "type": "boolean",
            "readOnly": true
          },
          "roomsCount": {
            "type": "integer",
            "readOnly": true
          },
          "plan": {
            "type": "string",
            "readOnly": true
          },
          "priceDisplay": {
            "type": "string",
            "readOnly": true
          },
          "status": {
            "type": "string"
          },
          "features": {
            "type": "array",
            "items": {
              "type": "string"
            },
            "readOnly": true
          }
        },
        "required": [
          "adminUrl",
          "country",
          "features",
          "id",
          "isDiningOnly",
          "links",
          "memberUrl",
          "name",
          "plan",
          "priceDisplay",
          "propertyType",
          "publicUrl",
          "roomsCount",
          "slug",
          "status",
          "subdomain",
          "tenantId",
          "url"
        ]
      },
      "PlatformTenantStatusUpdateRequestStatusEnum": {
        "enum": [
          "active",
          "suspended",
          "onboarding",
          "past_due",
          "cancelled"
        ],
        "type": "string",
        "description": "* `active` - active\n* `suspended` - suspended\n* `onboarding` - onboarding\n* `past_due` - past_due\n* `cancelled` - cancelled"
      },
      "PlatformTenantStatusUpdateResponse": {
        "type": "object",
        "description": "Response payload for updated tenant status (PLT-TEN-003).",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "name": {
            "type": "string"
          },
          "status": {
            "type": "string"
          },
          "updatedAt": {
            "type": "string",
            "format": "date-time"
          },
          "auditEventId": {
            "type": "string"
          }
        },
        "required": [
          "auditEventId",
          "id",
          "name",
          "status",
          "updatedAt"
        ]
      },
      "PublicBookingCreateRequest": {
        "type": "object",
        "description": "PUB-BKG-002: Guest stay reservation hold/booking request.",
        "properties": {
          "roomSlug": {
            "type": "string",
            "minLength": 1
          },
          "checkIn": {
            "type": "string",
            "format": "date"
          },
          "checkOut": {
            "type": "string",
            "format": "date"
          },
          "guests": {
            "$ref": "#/components/schemas/PublicBookingGuestsInputRequest"
          },
          "guestDetails": {
            "$ref": "#/components/schemas/PublicGuestDetailsRequest"
          },
          "addOns": {
            "type": "array",
            "items": {
              "type": "object",
              "additionalProperties": {}
            }
          },
          "payment": {
            "type": "object",
            "additionalProperties": {}
          }
        },
        "required": [
          "checkIn",
          "checkOut",
          "guestDetails",
          "roomSlug"
        ]
      },
      "PublicBookingDetail": {
        "type": "object",
        "description": "PUB-BKG-002 & PUB-BKG-003: Confirmed booking summary.",
        "properties": {
          "reference": {
            "type": "string"
          },
          "accessToken": {
            "type": "string"
          },
          "status": {
            "type": "string"
          },
          "roomTitle": {
            "type": "string"
          },
          "roomSlug": {
            "type": "string"
          },
          "checkIn": {
            "type": "string",
            "format": "date"
          },
          "checkOut": {
            "type": "string",
            "format": "date"
          },
          "datesDisplay": {
            "type": "string",
            "readOnly": true
          },
          "nights": {
            "type": "integer"
          },
          "guests": {
            "type": "object",
            "additionalProperties": {},
            "readOnly": true
          },
          "pricing": {
            "type": "object",
            "additionalProperties": {},
            "readOnly": true
          },
          "calendarInviteUrl": {
            "type": "string",
            "readOnly": true
          },
          "createdAt": {
            "type": "string",
            "format": "date-time"
          },
          "version": {
            "type": "integer"
          }
        },
        "required": [
          "accessToken",
          "calendarInviteUrl",
          "checkIn",
          "checkOut",
          "createdAt",
          "datesDisplay",
          "guests",
          "nights",
          "pricing",
          "reference",
          "roomSlug",
          "roomTitle",
          "status",
          "version"
        ]
      },
      "PublicBookingGuestsInputRequest": {
        "type": "object",
        "properties": {
          "adults": {
            "type": "integer",
            "minimum": 1,
            "default": 1
          },
          "children": {
            "type": "integer",
            "minimum": 0,
            "default": 0
          }
        }
      },
      "PublicBookingQuoteInputRequest": {
        "type": "object",
        "description": "PUB-BKG-001: Input for calculating stay quotation.",
        "properties": {
          "roomSlug": {
            "type": "string",
            "minLength": 1
          },
          "checkIn": {
            "type": "string",
            "format": "date"
          },
          "checkOut": {
            "type": "string",
            "format": "date"
          },
          "guests": {
            "$ref": "#/components/schemas/PublicBookingGuestsInputRequest"
          },
          "addOns": {
            "type": "array",
            "items": {
              "type": "object",
              "additionalProperties": {}
            }
          }
        },
        "required": [
          "checkIn",
          "checkOut",
          "roomSlug"
        ]
      },
      "PublicBookingQuoteOutput": {
        "type": "object",
        "description": "PUB-BKG-001: Authoritative stay quotation response.",
        "properties": {
          "roomTitle": {
            "type": "string"
          },
          "roomSlug": {
            "type": "string"
          },
          "checkIn": {
            "type": "string"
          },
          "checkOut": {
            "type": "string"
          },
          "datesDisplay": {
            "type": "string"
          },
          "nights": {
            "type": "integer"
          },
          "guests": {
            "type": "object",
            "additionalProperties": {}
          },
          "pricing": {
            "$ref": "#/components/schemas/PublicStayPricing"
          }
        },
        "required": [
          "checkIn",
          "checkOut",
          "datesDisplay",
          "guests",
          "nights",
          "pricing",
          "roomSlug",
          "roomTitle"
        ]
      },
      "PublicExperience": {
        "type": "object",
        "description": "PUB-EXP-001 & PUB-EXP-002: Curated experiences and retreat activities.",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "slug": {
            "type": "string"
          },
          "title": {
            "type": "string"
          },
          "category": {
            "type": "string"
          },
          "tag": {
            "type": "string"
          },
          "headline": {
            "type": "string"
          },
          "description": {
            "type": "string"
          },
          "fullDescription": {
            "type": "string"
          },
          "duration": {
            "type": "string"
          },
          "priceKes": {
            "type": "integer",
            "readOnly": true
          },
          "priceDisplay": {
            "type": "string",
            "readOnly": true
          },
          "imageUrl": {
            "type": "string",
            "readOnly": true
          },
          "images": {
            "type": "array",
            "items": {
              "type": "string"
            },
            "readOnly": true
          },
          "imageAlt": {
            "type": "string",
            "readOnly": true
          },
          "inclusions": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "schedule": {
            "type": "string"
          },
          "location": {
            "type": "string"
          }
        },
        "required": [
          "category",
          "description",
          "duration",
          "fullDescription",
          "headline",
          "id",
          "imageAlt",
          "imageUrl",
          "images",
          "inclusions",
          "location",
          "priceDisplay",
          "priceKes",
          "schedule",
          "slug",
          "tag",
          "title"
        ]
      },
      "PublicGuestDetailsRequest": {
        "type": "object",
        "properties": {
          "firstName": {
            "type": "string",
            "minLength": 1,
            "maxLength": 100
          },
          "lastName": {
            "type": "string",
            "minLength": 1,
            "maxLength": 100
          },
          "email": {
            "type": "string",
            "format": "email",
            "minLength": 1
          },
          "phone": {
            "type": "string",
            "default": "",
            "maxLength": 50
          },
          "specialRequests": {
            "type": "string",
            "default": ""
          }
        },
        "required": [
          "email",
          "firstName",
          "lastName"
        ]
      },
      "PublicMenuCategory": {
        "type": "object",
        "description": "PUB-DIN-001: Menu category grouping dishes for public diner view.",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "name": {
            "type": "string"
          },
          "slug": {
            "type": "string"
          },
          "description": {
            "type": "string"
          },
          "items": {
            "type": "array",
            "items": {
              "$ref": "#/components/schemas/PublicMenuItem"
            }
          }
        },
        "required": [
          "description",
          "id",
          "items",
          "name",
          "slug"
        ]
      },
      "PublicMenuItem": {
        "type": "object",
        "description": "PUB-DIN-001: Individual dish inside public culinary menu category.",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "name": {
            "type": "string"
          },
          "slug": {
            "type": "string"
          },
          "description": {
            "type": "string"
          },
          "priceMinor": {
            "type": "integer"
          },
          "currency": {
            "type": "string"
          },
          "station": {
            "type": "string"
          },
          "dietaryTags": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "allergens": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "imageUrl": {
            "type": "string",
            "default": ""
          },
          "isAvailable": {
            "type": "boolean"
          }
        },
        "required": [
          "currency",
          "description",
          "id",
          "isAvailable",
          "name",
          "priceMinor",
          "slug",
          "station"
        ]
      },
      "PublicOrderCreateRequest": {
        "type": "object",
        "description": "PUB-DIN-002: Guest dining order placement payload.",
        "properties": {
          "fulfillment": {
            "allOf": [
              {
                "$ref": "#/components/schemas/FulfillmentEnum"
              }
            ],
            "default": "dine_in"
          },
          "tableId": {
            "type": [
              "string",
              "null"
            ],
            "format": "uuid"
          },
          "roomNumber": {
            "type": "string",
            "default": "",
            "maxLength": 50
          },
          "customerName": {
            "type": "string",
            "default": "",
            "maxLength": 255
          },
          "customerPhone": {
            "type": "string",
            "default": "",
            "maxLength": 50
          },
          "specialInstructions": {
            "type": "string",
            "default": ""
          },
          "items": {
            "type": "array",
            "items": {
              "$ref": "#/components/schemas/PublicOrderItemInputRequest"
            }
          }
        },
        "required": [
          "items"
        ]
      },
      "PublicOrderDetail": {
        "type": "object",
        "description": "PUB-DIN-003: Public dining order status and line items payload.",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "sequentialId": {
            "type": "string"
          },
          "trackingToken": {
            "type": "string"
          },
          "fulfillment": {
            "type": "string"
          },
          "status": {
            "type": "string"
          },
          "subtotalMinor": {
            "type": "integer"
          },
          "taxMinor": {
            "type": "integer"
          },
          "totalMinor": {
            "type": "integer"
          },
          "currency": {
            "type": "string"
          },
          "roomNumber": {
            "type": "string"
          },
          "customerName": {
            "type": "string"
          },
          "specialInstructions": {
            "type": "string"
          },
          "items": {
            "type": "array",
            "items": {
              "$ref": "#/components/schemas/PublicOrderItemDetail"
            }
          },
          "version": {
            "type": "integer"
          },
          "createdAt": {
            "type": "string",
            "format": "date-time"
          },
          "updatedAt": {
            "type": "string",
            "format": "date-time"
          }
        },
        "required": [
          "createdAt",
          "currency",
          "customerName",
          "fulfillment",
          "id",
          "items",
          "roomNumber",
          "sequentialId",
          "specialInstructions",
          "status",
          "subtotalMinor",
          "taxMinor",
          "totalMinor",
          "trackingToken",
          "updatedAt",
          "version"
        ]
      },
      "PublicOrderItemDetail": {
        "type": "object",
        "description": "Line item representation in confirmed dining order.",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "itemName": {
            "type": "string"
          },
          "quantity": {
            "type": "integer"
          },
          "unitPriceMinor": {
            "type": "integer"
          },
          "totalPriceMinor": {
            "type": "integer"
          },
          "station": {
            "type": "string"
          },
          "specialNotes": {
            "type": "string"
          },
          "modifiers": {
            "type": "array",
            "items": {
              "type": "string"
            }
          }
        },
        "required": [
          "id",
          "itemName",
          "quantity",
          "specialNotes",
          "station",
          "totalPriceMinor",
          "unitPriceMinor"
        ]
      },
      "PublicOrderItemInputRequest": {
        "type": "object",
        "description": "Line item input payload when placing a guest dining order.",
        "properties": {
          "menuItemId": {
            "type": "string",
            "format": "uuid"
          },
          "quantity": {
            "type": "integer",
            "minimum": 1,
            "default": 1
          },
          "specialNotes": {
            "type": "string",
            "default": "",
            "maxLength": 255
          },
          "modifiers": {
            "type": "array",
            "items": {
              "type": "string",
              "minLength": 1
            }
          }
        },
        "required": [
          "menuItemId"
        ]
      },
      "PublicPaymentInitiateRequestRequest": {
        "type": "object",
        "description": "PUB-PAY-001: Initiate payment checkout intent.",
        "properties": {
          "bookingId": {
            "type": [
              "string",
              "null"
            ],
            "format": "uuid"
          },
          "orderId": {
            "type": [
              "string",
              "null"
            ],
            "format": "uuid"
          },
          "method": {
            "allOf": [
              {
                "$ref": "#/components/schemas/MethodEnum"
              }
            ],
            "default": "mpesa"
          },
          "phoneNumber": {
            "type": "string",
            "default": "",
            "maxLength": 50
          },
          "returnUrl": {
            "type": "string",
            "default": "",
            "maxLength": 500
          }
        }
      },
      "PublicPaymentInitiateResponse": {
        "type": "object",
        "description": "PUB-PAY-001: Initiated payment checkout intent response.",
        "properties": {
          "paymentId": {
            "type": "string",
            "format": "uuid"
          },
          "reference": {
            "type": "string"
          },
          "status": {
            "type": "string"
          },
          "amountMinor": {
            "type": "integer"
          },
          "currency": {
            "type": "string"
          },
          "gateway": {
            "type": "string"
          },
          "paymentMethod": {
            "type": "string"
          },
          "gatewayReference": {
            "type": "string"
          },
          "checkoutInstructions": {
            "type": "string",
            "readOnly": true
          }
        },
        "required": [
          "amountMinor",
          "checkoutInstructions",
          "currency",
          "gateway",
          "gatewayReference",
          "paymentId",
          "paymentMethod",
          "reference",
          "status"
        ]
      },
      "PublicPaymentStatusResponse": {
        "type": "object",
        "description": "PUB-PAY-002: Poll payment transaction status.",
        "properties": {
          "paymentId": {
            "type": "string",
            "format": "uuid"
          },
          "reference": {
            "type": "string"
          },
          "status": {
            "type": "string"
          },
          "amountMinor": {
            "type": "integer"
          },
          "currency": {
            "type": "string"
          },
          "isCompleted": {
            "type": "boolean",
            "readOnly": true
          },
          "failureReason": {
            "type": "string"
          }
        },
        "required": [
          "amountMinor",
          "currency",
          "failureReason",
          "isCompleted",
          "paymentId",
          "reference",
          "status"
        ]
      },
      "PublicRoomDetail": {
        "type": "object",
        "description": "PUB-CAT-003: Full room type detail, amenities, and policies.",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "name": {
            "type": "string"
          },
          "slug": {
            "type": "string"
          },
          "description": {
            "type": "string"
          },
          "baseOccupancy": {
            "type": "integer"
          },
          "maxOccupancy": {
            "type": "integer"
          },
          "basePriceMinor": {
            "type": "integer"
          },
          "currency": {
            "type": "string"
          },
          "priceDisplay": {
            "type": "string",
            "readOnly": true
          },
          "amenities": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "images": {
            "type": "array",
            "items": {
              "type": "string"
            },
            "readOnly": true
          },
          "isPublished": {
            "type": "boolean"
          },
          "status": {
            "type": "string",
            "readOnly": true
          },
          "statusDisplay": {
            "type": "string",
            "readOnly": true
          },
          "availableUnits": {
            "type": "integer",
            "readOnly": true
          },
          "occupiedUnits": {
            "type": "integer",
            "readOnly": true
          },
          "totalUnits": {
            "type": "integer",
            "readOnly": true
          },
          "rooms": {
            "type": "array",
            "items": {
              "type": "object",
              "additionalProperties": {}
            },
            "readOnly": true
          },
          "version": {
            "type": "integer"
          }
        },
        "required": [
          "availableUnits",
          "baseOccupancy",
          "basePriceMinor",
          "currency",
          "description",
          "id",
          "images",
          "isPublished",
          "maxOccupancy",
          "name",
          "occupiedUnits",
          "priceDisplay",
          "rooms",
          "slug",
          "status",
          "statusDisplay",
          "totalUnits",
          "version"
        ]
      },
      "PublicRoomListItem": {
        "type": "object",
        "description": "PUB-CAT-001: Room Type item in public catalog directory, including live room status.",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "name": {
            "type": "string"
          },
          "slug": {
            "type": "string"
          },
          "description": {
            "type": "string"
          },
          "baseOccupancy": {
            "type": "integer"
          },
          "maxOccupancy": {
            "type": "integer"
          },
          "basePriceMinor": {
            "type": "integer"
          },
          "currency": {
            "type": "string"
          },
          "priceDisplay": {
            "type": "string",
            "readOnly": true
          },
          "amenities": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "images": {
            "type": "array",
            "items": {
              "type": "string"
            },
            "readOnly": true
          },
          "isPublished": {
            "type": "boolean"
          },
          "status": {
            "type": "string",
            "readOnly": true
          },
          "statusDisplay": {
            "type": "string",
            "readOnly": true
          },
          "availableUnits": {
            "type": "integer",
            "readOnly": true
          },
          "occupiedUnits": {
            "type": "integer",
            "readOnly": true
          },
          "totalUnits": {
            "type": "integer",
            "readOnly": true
          },
          "rooms": {
            "type": "array",
            "items": {
              "type": "object",
              "additionalProperties": {}
            },
            "readOnly": true
          }
        },
        "required": [
          "availableUnits",
          "baseOccupancy",
          "basePriceMinor",
          "currency",
          "description",
          "id",
          "images",
          "isPublished",
          "maxOccupancy",
          "name",
          "occupiedUnits",
          "priceDisplay",
          "rooms",
          "slug",
          "status",
          "statusDisplay",
          "totalUnits"
        ]
      },
      "PublicStayPricing": {
        "type": "object",
        "description": "Standardized stay pricing breakdown (Known Problem 1).",
        "properties": {
          "nightlyRateMinor": {
            "type": "integer"
          },
          "nights": {
            "type": "integer"
          },
          "roomTotalMinor": {
            "type": "integer"
          },
          "addOnsTotalMinor": {
            "type": "integer"
          },
          "taxMinor": {
            "type": "integer"
          },
          "totalAmountMinor": {
            "type": "integer"
          },
          "currency": {
            "type": "string"
          },
          "displayTotal": {
            "type": "string"
          }
        },
        "required": [
          "addOnsTotalMinor",
          "currency",
          "displayTotal",
          "nightlyRateMinor",
          "nights",
          "roomTotalMinor",
          "taxMinor",
          "totalAmountMinor"
        ]
      },
      "PublicTableReservationCreateRequest": {
        "type": "object",
        "description": "PUB-DIN-004: Guest table reservation booking payload.",
        "properties": {
          "customerName": {
            "type": "string",
            "minLength": 1,
            "maxLength": 255
          },
          "customerEmail": {
            "type": "string",
            "format": "email",
            "minLength": 1
          },
          "customerPhone": {
            "type": "string",
            "default": "",
            "maxLength": 50
          },
          "reservationDate": {
            "type": "string",
            "format": "date"
          },
          "slot": {
            "type": "string",
            "minLength": 1,
            "maxLength": 50
          },
          "partySize": {
            "type": "integer",
            "minimum": 1,
            "default": 2
          },
          "seatingArea": {
            "type": "string",
            "minLength": 1,
            "default": "main_dining",
            "maxLength": 50
          },
          "specialRequests": {
            "type": "string",
            "default": ""
          },
          "tableId": {
            "type": [
              "string",
              "null"
            ],
            "format": "uuid"
          }
        },
        "required": [
          "customerEmail",
          "customerName",
          "reservationDate",
          "slot"
        ]
      },
      "PublicTableReservationDetail": {
        "type": "object",
        "description": "PUB-DIN-004: Confirmed dining table reservation details.",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "reference": {
            "type": "string"
          },
          "accessToken": {
            "type": "string"
          },
          "status": {
            "type": "string"
          },
          "reservationDate": {
            "type": "string",
            "format": "date"
          },
          "slot": {
            "type": "string"
          },
          "partySize": {
            "type": "integer"
          },
          "seatingArea": {
            "type": "string"
          },
          "tableNumber": {
            "type": "string",
            "readOnly": true
          },
          "customerName": {
            "type": "string"
          },
          "createdAt": {
            "type": "string",
            "format": "date-time"
          },
          "version": {
            "type": "integer"
          }
        },
        "required": [
          "accessToken",
          "createdAt",
          "customerName",
          "id",
          "partySize",
          "reference",
          "reservationDate",
          "seatingArea",
          "slot",
          "status",
          "tableNumber",
          "version"
        ]
      },
      "PublicTableResolve": {
        "type": "object",
        "description": "PUB-DIN-005: Scanned QR code physical table resolution.",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "tableNumber": {
            "type": "string"
          },
          "capacity": {
            "type": "integer"
          },
          "station": {
            "type": "string"
          }
        },
        "required": [
          "capacity",
          "id",
          "station",
          "tableNumber"
        ]
      },
      "PublicTenantBranding": {
        "type": "object",
        "properties": {
          "logoUrl": {
            "type": "string",
            "default": ""
          },
          "faviconUrl": {
            "type": "string",
            "default": ""
          },
          "heroTitle": {
            "type": "string",
            "default": ""
          },
          "heroSubtitle": {
            "type": "string",
            "default": ""
          },
          "primaryColor": {
            "type": "string",
            "default": "#1b4d3e"
          },
          "accentColor": {
            "type": "string",
            "default": "#c5a059"
          }
        }
      },
      "PublicTenantConfig": {
        "type": "object",
        "description": "PUB-TEN-001 public tenant configuration payload.",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "name": {
            "type": "string"
          },
          "slug": {
            "type": "string"
          },
          "businessType": {
            "type": "string"
          },
          "status": {
            "type": "string"
          },
          "subdomain": {
            "type": "string"
          },
          "urls": {
            "type": "object",
            "additionalProperties": {
              "type": "string"
            }
          },
          "capabilities": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "fulfillment": {
            "type": "object",
            "additionalProperties": {
              "type": "boolean"
            }
          },
          "branding": {
            "$ref": "#/components/schemas/PublicTenantBranding"
          },
          "contact": {
            "$ref": "#/components/schemas/PublicTenantContact"
          }
        },
        "required": [
          "branding",
          "businessType",
          "capabilities",
          "contact",
          "fulfillment",
          "id",
          "name",
          "slug",
          "status",
          "subdomain"
        ]
      },
      "PublicTenantContact": {
        "type": "object",
        "properties": {
          "email": {
            "type": "string",
            "format": "email"
          },
          "phone": {
            "type": "string",
            "default": ""
          },
          "address": {
            "type": "string",
            "default": ""
          }
        },
        "required": [
          "email"
        ]
      },
      "PublicTenantTheme": {
        "type": "object",
        "description": "PUB-TEN-002 public runtime CSS variables and typography tokens.",
        "properties": {
          "primaryColor": {
            "type": "string"
          },
          "accentColor": {
            "type": "string"
          },
          "backgroundColor": {
            "type": "string"
          },
          "surfaceColor": {
            "type": "string"
          },
          "textColor": {
            "type": "string"
          },
          "fontFamily": {
            "type": "string"
          },
          "headingFontFamily": {
            "type": "string"
          },
          "cssVariables": {
            "type": "object",
            "additionalProperties": {
              "type": "string"
            }
          }
        },
        "required": [
          "accentColor",
          "backgroundColor",
          "cssVariables",
          "fontFamily",
          "headingFontFamily",
          "primaryColor",
          "surfaceColor",
          "textColor"
        ]
      },
      "RequestVisitRequest": {
        "type": "object",
        "properties": {
          "experienceId": {
            "type": "string",
            "format": "uuid"
          },
          "startsAt": {
            "type": "string",
            "format": "date-time"
          }
        },
        "required": [
          "experienceId",
          "startsAt"
        ]
      },
      "Review": {
        "type": "object",
        "properties": {
          "rating": {
            "type": "integer",
            "maximum": 5,
            "minimum": 1
          },
          "comment": {
            "type": "string",
            "maxLength": 1500
          },
          "reviewedAt": {
            "type": "string",
            "format": "date-time",
            "readOnly": true
          }
        },
        "required": [
          "comment",
          "rating",
          "reviewedAt"
        ]
      },
      "ReviewRequest": {
        "type": "object",
        "properties": {
          "rating": {
            "type": "integer",
            "maximum": 5,
            "minimum": 1
          },
          "comment": {
            "type": "string",
            "minLength": 1,
            "maxLength": 1500
          }
        },
        "required": [
          "comment",
          "rating"
        ]
      },
      "RoomLocationEnum": {
        "enum": [
          "high_floor",
          "low_floor",
          "away_from_elevator",
          "near_elevator",
          "quiet"
        ],
        "type": "string",
        "description": "* `high_floor` - high_floor\n* `low_floor` - low_floor\n* `away_from_elevator` - away_from_elevator\n* `near_elevator` - near_elevator\n* `quiet` - quiet"
      },
      "RoomStatusEnum": {
        "enum": [
          "available",
          "occupied",
          "cleaning",
          "maintenance",
          "out_of_order"
        ],
        "type": "string",
        "description": "* `available` - available\n* `occupied` - occupied\n* `cleaning` - cleaning\n* `maintenance` - maintenance\n* `out_of_order` - out_of_order"
      },
      "SignedUploadRequestRequest": {
        "type": "object",
        "description": "ADM-UPL-001 & PUB-UPL-001: Request pre-signed direct S3 upload URL.",
        "properties": {
          "fileName": {
            "type": "string",
            "minLength": 1,
            "maxLength": 255
          },
          "contentType": {
            "type": "string",
            "minLength": 1,
            "maxLength": 100
          },
          "folder": {
            "type": "string",
            "minLength": 1,
            "default": "uploads",
            "maxLength": 50
          }
        },
        "required": [
          "contentType",
          "fileName"
        ]
      },
      "SignedUploadResponse": {
        "type": "object",
        "description": "Pre-signed direct S3 upload URL response.",
        "properties": {
          "uploadUrl": {
            "type": "string"
          },
          "objectKey": {
            "type": "string"
          },
          "bucket": {
            "type": "string"
          },
          "expiresIn": {
            "type": "integer"
          }
        },
        "required": [
          "bucket",
          "expiresIn",
          "objectKey",
          "uploadUrl"
        ]
      },
      "StaffBooking": {
        "type": "object",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "experienceId": {
            "type": "string",
            "format": "uuid"
          },
          "title": {
            "type": "string"
          },
          "startsAt": {
            "type": "string",
            "format": "date-time"
          },
          "status": {
            "type": "string"
          },
          "memberName": {
            "type": "string",
            "readOnly": true
          }
        },
        "required": [
          "experienceId",
          "id",
          "memberName",
          "startsAt",
          "status",
          "title"
        ]
      },
      "StaffVisitPage": {
        "type": "object",
        "properties": {
          "nextCursor": {
            "type": [
              "string",
              "null"
            ]
          },
          "hasMore": {
            "type": "boolean"
          },
          "items": {
            "type": "array",
            "items": {
              "$ref": "#/components/schemas/StaffBooking"
            }
          }
        },
        "required": [
          "hasMore",
          "items",
          "nextCursor"
        ]
      },
      "StationEnum": {
        "enum": [
          "kitchen",
          "bar",
          "grill",
          "pastry"
        ],
        "type": "string",
        "description": "* `kitchen` - kitchen\n* `bar` - bar\n* `grill` - grill\n* `pastry` - pastry"
      },
      "TemporaryCredentials": {
        "type": "object",
        "description": "Autogenerated temporary credentials payload (expires in 1 hour, forces change on login).",
        "properties": {
          "userId": {
            "type": "string",
            "format": "uuid"
          },
          "email": {
            "type": "string",
            "format": "email"
          },
          "temporaryPassword": {
            "type": "string"
          },
          "expiresAt": {
            "type": "string",
            "format": "date-time"
          },
          "mustChangePassword": {
            "type": "boolean",
            "default": true
          }
        },
        "required": [
          "email",
          "expiresAt",
          "temporaryPassword",
          "userId"
        ]
      },
      "VisitStatusStatusEnum": {
        "enum": [
          "confirmed",
          "completed",
          "cancelled"
        ],
        "type": "string",
        "description": "* `confirmed` - confirmed\n* `completed` - completed\n* `cancelled` - cancelled"
      }
    },
    "securitySchemes": {
      "AdminSessionCookie": {
        "type": "apiKey",
        "in": "cookie",
        "name": "__Host-adm_sid",
        "description": "Host-only session cookie for staff administrators (__Host-adm_sid)."
      },
      "MemberSessionCookie": {
        "type": "apiKey",
        "in": "cookie",
        "name": "__Host-mbr_sid",
        "description": "Host-only session cookie for guest members (__Host-mbr_sid)."
      },
      "PlatformSessionCookie": {
        "type": "apiKey",
        "in": "cookie",
        "name": "__Host-plt_sid",
        "description": "Host-only session cookie for platform administrators (__Host-plt_sid)."
      }
    }
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: Exempt
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: Public CDN cacheable with ETag
- **Side Effects & Auditing**: Dynamic OpenAPI specification generation
- **Data Sensitivity & Redaction**: Full API contract metadata
- **Test Coverage**: `backend/tests/test_tenant_config_and_platform.py::test_docs_exposure`

---

## Authentication - Member Portal

### `POST` /auth/member/login

**Operation ID**: `AUTH-MBR-001`  
**Name / Summary**: Member Login  
**Audience**: `auth:member`  
**Source Implementation**: `identity/views.py:84` (`MemberLoginView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Host header (must match tenant primary domain or verified subdomain)
- **Authentication Class**: `None (Public credential challenge)`
- **Session Cookie**: `Sets __Host-mbr_sid on success (HttpOnly, Secure, SameSite=Lax, Path=/)`
- **CSRF Enforcement**: Yes (Requires X-XSRF-TOKEN obtained via public config / session)
- **Capability Gate**: `None`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: X-XSRF-TOKEN (mandatory string), Content-Type: application/json
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: email (string, required, email format), password (string, required, min 8 chars)

**Captured Request Example**:
```json
{
  "email": "guest.wanjiku@example.com",
  "password": "***REDACTED***"
}
```

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `401 INVALID_CREDENTIALS, 429 TOO_MANY_REQUESTS, 403 CSRF_FAILED`
**Captured Error Case: `invalid_credentials`** (Status `500`):
```json
null
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: 5/min per IP + Email combination
- **Idempotency Guarantee**: No (Session creation ceremony)
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache, no-store
- **Side Effects & Auditing**: Creates Session record, logs AuditEvent, sets __Host-mbr_sid cookie
- **Data Sensitivity & Redaction**: Email, password redacted from logs
- **Test Coverage**: `identity/tests/test_auth_flows.py::test_member_login_success`

---

### `POST` /auth/member/register

**Operation ID**: `AUTH-MBR-002`  
**Name / Summary**: Member Registration  
**Audience**: `auth:member`  
**Source Implementation**: `identity/views.py:155` (`MemberRegisterView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Host header (binds account strictly to active tenant organization)
- **Authentication Class**: `None`
- **Session Cookie**: `Sets __Host-mbr_sid on successful registration`
- **CSRF Enforcement**: Yes (X-XSRF-TOKEN header)
- **Capability Gate**: `None`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: X-XSRF-TOKEN, Content-Type: application/json
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: email (string, required), password (string, required), firstName (string, required), lastName (string, required), phone (string, optional)

**Captured Request Example**:
```json
{
  "email": "new.traveler@example.com",
  "password": "***REDACTED***",
  "firstName": "New",
  "lastName": "Traveler",
  "phone": "+254700999888"
}
```

#### 4. Responses & Error Matrix
- **Expected Success**: `201 Created`
- **Reachable Error Codes**: `422 UNPROCESSABLE_ENTITY (Weak password or invalid email format)`
**Captured Error Case: `weak_password`** (Status `500`):
```json
null
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: 3/min per IP
- **Idempotency Guarantee**: No (Account enumeration equalized: existing emails return identical generic success)
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Creates User record, initial Session, loyalty account, emits welcome email event
- **Data Sensitivity & Redaction**: Password hashed with Argon2id, phone & email PII
- **Test Coverage**: `identity/tests/test_auth_flows.py::test_member_registration_enumeration_safe`

---

### `POST` /auth/member/refresh

**Operation ID**: `AUTH-MBR-003`  
**Name / Summary**: Member Session Refresh  
**Audience**: `auth:member`  
**Source Implementation**: `identity/views.py:228` (`MemberRefreshView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from __Host-mbr_sid session tenant
- **Authentication Class**: `MemberSessionAuthentication`
- **Session Cookie**: `Rotates __Host-mbr_sid cookie`
- **CSRF Enforcement**: Yes (X-XSRF-TOKEN header)
- **Capability Gate**: `None`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: X-XSRF-TOKEN
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `401 UNAUTHORIZED (Expired or invalid session token)`
- **Response Headers**: `Content-Type: application/json`, `Vary: Accept, origin`, `Allow: POST, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 69`, `X-Request-ID: req_4f29195086054f4e`
**Captured Success Response**:
```json
{
  "status": "extended",
  "idle_expires_at": "2026-12-21 09:47:30.216492+00:00"
}
```

**Captured Error Case: `unauthorized`** (Status `403`):
```json
{
  "error": {
    "code": "CSRF_FAILED",
    "message": "CSRF validation failed: CSRF token missing from header or cookie."
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: 10/min per session
- **Idempotency Guarantee**: No (Session key rotation)
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Invalidates old session hash, persists new session key, updates idle timer
- **Data Sensitivity & Redaction**: None
- **Test Coverage**: `identity/tests/test_auth_flows.py::test_member_refresh_rotation`

---

### `POST` /auth/member/logout

**Operation ID**: `AUTH-MBR-004`  
**Name / Summary**: Member Logout  
**Audience**: `auth:member`  
**Source Implementation**: `identity/views.py:284` (`MemberLogoutView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from session record
- **Authentication Class**: `MemberSessionAuthentication`
- **Session Cookie**: `Clears __Host-mbr_sid cookie (Max-Age=0)`
- **CSRF Enforcement**: Yes (X-XSRF-TOKEN header)
- **Capability Gate**: `None`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: X-XSRF-TOKEN
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `401 UNAUTHORIZED`
- **Response Headers**: `Vary: Accept, origin`, `Allow: POST, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 0`, `X-Request-ID: req_72c6bd7578ed4ec6`, `X-Content-Type-Options: nosniff`
#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes (Idempotently deletes session record and clears cookies)
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Deletes Session record, logs audit logout event
- **Data Sensitivity & Redaction**: None
- **Test Coverage**: `identity/tests/test_auth_flows.py::test_member_logout`

---

### `GET` /auth/member/session

**Operation ID**: `AUTH-MBR-005`  
**Name / Summary**: Verify Member Session  
**Audience**: `auth:member`  
**Source Implementation**: `identity/views.py:326` (`MemberSessionView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from verified session token
- **Authentication Class**: `MemberSessionAuthentication`
- **Session Cookie**: `Requires __Host-mbr_sid cookie`
- **CSRF Enforcement**: No (Safe state check)
- **Capability Gate**: `None`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: None
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `401 UNAUTHORIZED`
- **Response Headers**: `Content-Type: application/json`, `WWW-Authenticate: Cookie realm="starehe"`, `Vary: Accept, origin`, `Allow: GET, HEAD, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 130`
**Captured Success Response**:
```json
{
  "error": {
    "code": "NOT_AUTHENTICATED",
    "message": "Invalid or expired member session.",
    "fields": [],
    "traceId": "req_7218f1cfe05b4a95"
  }
}
```

**Captured Error Case: `unauthenticated`** (Status `401`):
```json
{
  "error": {
    "code": "NOT_AUTHENTICATED",
    "message": "Authentication credentials were not provided.",
    "fields": [],
    "traceId": "req_7e1ae28e34a9423b"
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes (Safe read)
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache, no-store
- **Side Effects & Auditing**: Extends idle session expiration timer by 15 minutes
- **Data Sensitivity & Redaction**: User full name and email
- **Test Coverage**: `identity/tests/test_auth_flows.py::test_member_session_bootstrap`

---

## Authentication - Tenant Staff Admin

### `POST` /auth/admin/login

**Operation ID**: `AUTH-ADM-001`  
**Name / Summary**: Staff Admin Login  
**Audience**: `auth:admin`  
**Source Implementation**: `identity/views.py:382` (`AdminLoginView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Host header (Option A: Host-Bound Staff Resolution)
- **Authentication Class**: `None`
- **Session Cookie**: `Sets __Host-adm_sid cookie on success`
- **CSRF Enforcement**: Yes (X-XSRF-TOKEN header)
- **Capability Gate**: `None`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: X-XSRF-TOKEN, Content-Type: application/json
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: email (string, required), password (string, required)

**Captured Request Example**:
```json
{
  "email": "manager@hotela.com",
  "password": "***REDACTED***"
}
```

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `401 INVALID_CREDENTIALS, 429 TOO_MANY_REQUESTS`
**Captured Error Case: `invalid_credentials`** (Status `500`):
```json
null
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: 5/min per IP + Email
- **Idempotency Guarantee**: No
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Creates staff Session record, sets __Host-adm_sid cookie
- **Data Sensitivity & Redaction**: Staff role and permissions map returned
- **Test Coverage**: `identity/tests/test_auth_flows.py::test_staff_login_host_bound`

---

### `POST` /auth/admin/logout

**Operation ID**: `AUTH-ADM-004`  
**Name / Summary**: Staff Admin Logout  
**Audience**: `auth:admin`  
**Source Implementation**: `identity/views.py:440` (`AdminLogoutView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from staff session record
- **Authentication Class**: `AdminSessionAuthentication`
- **Session Cookie**: `Clears __Host-adm_sid cookie`
- **CSRF Enforcement**: Yes (X-XSRF-TOKEN header)
- **Capability Gate**: `None`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: X-XSRF-TOKEN
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `401 UNAUTHORIZED`
- **Response Headers**: `Vary: Accept, origin`, `Allow: POST, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 0`, `X-Request-ID: req_cdc90484751d4c4e`, `X-Content-Type-Options: nosniff`
#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Deletes Session record and clears __Host-adm_sid
- **Data Sensitivity & Redaction**: None
- **Test Coverage**: `identity/tests/test_auth_flows.py::test_admin_logout`

---

### `POST` /auth/admin/refresh

**Operation ID**: `AUTH-ADM-003`  
**Name / Summary**: Staff Session Refresh  
**Audience**: `auth:admin`  
**Source Implementation**: `identity/views.py:465` (`AdminRefreshView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from staff session record
- **Authentication Class**: `AdminSessionAuthentication`
- **Session Cookie**: `Rotates __Host-adm_sid cookie`
- **CSRF Enforcement**: Yes (X-XSRF-TOKEN header)
- **Capability Gate**: `None`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: X-XSRF-TOKEN
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `401 UNAUTHORIZED`
- **Response Headers**: `Content-Type: application/json`, `WWW-Authenticate: Cookie realm="starehe"`, `Vary: Accept, origin`, `Allow: POST, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 135`
**Captured Success Response**:
```json
{
  "error": {
    "code": "NOT_AUTHENTICATED",
    "message": "Invalid or expired staff admin session.",
    "fields": [],
    "traceId": "req_1f7a980d18494053"
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: 10/min
- **Idempotency Guarantee**: No (Session rotation)
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Rotates session hash
- **Data Sensitivity & Redaction**: None
- **Test Coverage**: `identity/tests/test_auth_flows.py::test_admin_refresh`

---

### `GET` /auth/admin/session

**Operation ID**: `AUTH-ADM-005`  
**Name / Summary**: Verify Staff Admin Session  
**Audience**: `auth:admin`  
**Source Implementation**: `identity/views.py:495` (`AdminSessionView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from staff session record
- **Authentication Class**: `AdminSessionAuthentication`
- **Session Cookie**: `Requires __Host-adm_sid cookie`
- **CSRF Enforcement**: No (Safe read)
- **Capability Gate**: `None`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: None
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `401 UNAUTHORIZED`
- **Response Headers**: `Content-Type: application/json`, `WWW-Authenticate: Cookie realm="starehe"`, `Vary: Accept, origin`, `Allow: GET, HEAD, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 135`
**Captured Success Response**:
```json
{
  "error": {
    "code": "NOT_AUTHENTICATED",
    "message": "Invalid or expired staff admin session.",
    "fields": [],
    "traceId": "req_5ec354923df44c2c"
  }
}
```

**Captured Error Case: `unauthenticated`** (Status `401`):
```json
{
  "error": {
    "code": "NOT_AUTHENTICATED",
    "message": "Authentication credentials were not provided.",
    "fields": [],
    "traceId": "req_7508c6fe4251434b"
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Extends staff idle session timeout
- **Data Sensitivity & Redaction**: Staff role, assigned granular permissions array
- **Test Coverage**: `identity/tests/test_auth_flows.py::test_admin_session`

---

## Authentication - Platform Control Plane

### `POST` /auth/platform/login

**Operation ID**: `AUTH-PLT-001`  
**Name / Summary**: Platform Superadmin Login  
**Audience**: `auth:platform`  
**Source Implementation**: `identity/views.py:520` (`PlatformLoginView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: None (Global platform control plane user, tenant_id=null)
- **Authentication Class**: `None`
- **Session Cookie**: `Sets __Host-plt_sid cookie on success`
- **CSRF Enforcement**: Yes (X-XSRF-TOKEN header)
- **Capability Gate**: `None`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: X-XSRF-TOKEN, Content-Type: application/json
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: email (string, required), password (string, required)

**Captured Request Example**:
```json
{
  "email": "owner@getstarehe.com",
  "password": "***REDACTED***"
}
```

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `401 INVALID_CREDENTIALS, 403 NOT_PLATFORM_USER`
**Captured Error Case: `non_platform_credentials`** (Status `500`):
```json
null
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: 5/min per IP
- **Idempotency Guarantee**: No
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Creates platform Session, sets __Host-plt_sid cookie
- **Data Sensitivity & Redaction**: Platform role and administrative permissions
- **Test Coverage**: `backend/tests/test_isolation_matrix.py::test_platform_login`

---

### `POST` /auth/platform/logout

**Operation ID**: `AUTH-PLT-002`  
**Name / Summary**: Platform Admin Logout  
**Audience**: `auth:platform`  
**Source Implementation**: `identity/views.py:545` (`PlatformLogoutView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from platform session record
- **Authentication Class**: `PlatformSessionAuthentication`
- **Session Cookie**: `Clears __Host-plt_sid cookie`
- **CSRF Enforcement**: Yes (X-XSRF-TOKEN header)
- **Capability Gate**: `None`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: X-XSRF-TOKEN
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `401 UNAUTHORIZED`
- **Response Headers**: `Vary: Accept, origin`, `Allow: POST, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 0`, `X-Request-ID: req_228295fb99b64972`, `X-Content-Type-Options: nosniff`
#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Deletes platform Session
- **Data Sensitivity & Redaction**: None
- **Test Coverage**: `backend/tests/test_isolation_matrix.py::test_platform_logout`

---

### `GET` /auth/platform/session

**Operation ID**: `AUTH-PLT-003`  
**Name / Summary**: Verify Platform Session  
**Audience**: `auth:platform`  
**Source Implementation**: `identity/views.py:555` (`PlatformSessionView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from verified platform session
- **Authentication Class**: `PlatformSessionAuthentication`
- **Session Cookie**: `Requires __Host-plt_sid cookie`
- **CSRF Enforcement**: No
- **Capability Gate**: `None`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: None
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `401 UNAUTHORIZED`
- **Response Headers**: `Content-Type: application/json`, `WWW-Authenticate: Cookie realm="starehe"`, `Vary: Accept, origin`, `Allow: GET, HEAD, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 144`
**Captured Success Response**:
```json
{
  "error": {
    "code": "NOT_AUTHENTICATED",
    "message": "Invalid or expired platform super-admin session.",
    "fields": [],
    "traceId": "req_5121721280b248e1"
  }
}
```

**Captured Error Case: `unauthorized`** (Status `401`):
```json
{
  "error": {
    "code": "NOT_AUTHENTICATED",
    "message": "Authentication credentials were not provided.",
    "fields": [],
    "traceId": "req_125ed3498d6242c8"
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Extends session idle timeout
- **Data Sensitivity & Redaction**: Platform superuser profile and privileges
- **Test Coverage**: `backend/tests/test_isolation_matrix.py::test_platform_session`

---

## Public Site & Guest Engine

### `GET` /api/v1/public/tenant/config

**Operation ID**: `PUB-TEN-001`  
**Name / Summary**: Get Public Tenant Config  
**Audience**: `public`  
**Source Implementation**: `api/v1/public/views.py:38` (`PublicTenantConfigView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Host header (matched against verified Domain entries)
- **Authentication Class**: `None`
- **Session Cookie**: `Sets XSRF-TOKEN cookie for CSRF bootstrapping`
- **CSRF Enforcement**: No
- **Capability Gate**: `None`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: Host: {subdomain}.getstarehe.com
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `404 TENANT_NOT_FOUND, 403 TENANT_SUSPENDED`
- **Response Headers**: `Content-Type: application/json`, `Cache-Control: public, max-age=300`, `Vary: Host, Accept-Encoding, Accept, origin`, `Allow: GET, HEAD, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 827`
**Captured Success Response**:
```json
{
  "id": "afa6cef1-0003-4a78-bb36-8d7afdf20a93",
  "name": "Serena Mountain Lodge",
  "slug": "serena-mountain",
  "businessType": "hotel",
  "status": "active",
  "subdomain": "hotela.getstarehe.com",
  "urls": {
    "public": "https://hotela.getstarehe.com",
    "member": "https://hotela.getstarehe.com/member",
    "admin": "https://hotela.getstarehe.com/admin"
  },
  "capabilities": [
    "lodging",
    "dining",
    "experiences",
    "loyalty",
    "favorites",
    "tableReservations",
    "qrTableOrdering"
  ],
  "fulfillment": {
    "dineIn": true,
    "roomService": true,
    "takeaway": false,
    "delivery": false
  },
  "branding": {
    "logoUrl": "",
    "faviconUrl": "",
    "heroTitle": "Serena Mountain Sanctuary",
    "heroSubtitle": "Untamed luxury at the foot of Mount Kenya",
    "primaryColor": "#1b4d3e",
    "accentColor": "#c5a059"
  },
  "contact": {
    "email": "concierge@serenamountain.com",
    "phone": "+254700000001",
    "address": "Nanyuki, Mount Kenya National Park"
  }
}
```

**Captured Error Case: `tenant_not_found`** (Status `404`):
```json
{
  "error": {
    "code": "NOT_FOUND",
    "message": "Unknown tenant domain: 'nonexistent.getstarehe.com'."
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: 100/min per IP
- **Idempotency Guarantee**: Yes (Safe read)
- **Concurrency Mechanism**: ETag supported in response headers
- **Pagination Style**: None
- **Caching & Invalidation**: Cache-Control: public, max-age=60; Vary: Host
- **Side Effects & Auditing**: Generates CSRF bootstrap cookie for anonymous visitors
- **Data Sensitivity & Redaction**: Public property name, branding, contact email/phone, enabled capabilities
- **Test Coverage**: `backend/tests/test_tenant_config_and_platform.py::test_public_tenant_config`

---

### `GET` /api/v1/public/tenant/theme

**Operation ID**: `PUB-TEN-002`  
**Name / Summary**: Get Public Tenant Theme  
**Audience**: `public`  
**Source Implementation**: `api/v1/public/views.py:80` (`PublicTenantThemeView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Host header
- **Authentication Class**: `None`
- **Session Cookie**: `None`
- **CSRF Enforcement**: No
- **Capability Gate**: `None`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: Host
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `404 TENANT_NOT_FOUND, 403 TENANT_SUSPENDED`
- **Response Headers**: `Content-Type: application/json`, `Cache-Control: public, max-age=3600`, `Vary: Host, Accept-Encoding, Accept, origin`, `Allow: GET, HEAD, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 352`
**Captured Success Response**:
```json
{
  "primaryColor": "#1b4d3e",
  "accentColor": "#c5a059",
  "backgroundColor": "#fcfbf7",
  "surfaceColor": "#ffffff",
  "textColor": "#1a1a1a",
  "fontFamily": "Inter, sans-serif",
  "headingFontFamily": "Playfair Display, serif",
  "cssVariables": {
    "--color-primary": "#1b4d3e",
    "--color-accent": "#c5a059",
    "--color-bg": "#fcfbf7",
    "--color-surface": "#ffffff",
    "--color-text": "#1a1a1a"
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: 100/min per IP
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: ETag supported
- **Pagination Style**: None
- **Caching & Invalidation**: Cache-Control: public, max-age=300; Vary: Host
- **Side Effects & Auditing**: Sanitizes hex colors and builds CSS variables map
- **Data Sensitivity & Redaction**: None (Public visual design tokens)
- **Test Coverage**: `backend/tests/test_tenant_config_and_platform.py::test_public_tenant_theme`

---

### `GET` /api/v1/public/rooms

**Operation ID**: `PUB-CAT-001`  
**Name / Summary**: List Public Rooms Catalog  
**Audience**: `public`  
**Source Implementation**: `api/v1/public/views.py:118` (`PublicRoomsListView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Host header
- **Authentication Class**: `None`
- **Session Cookie**: `None`
- **CSRF Enforcement**: No
- **Capability Gate**: `lodging`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: Host
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `403 CAPABILITY_DISABLED (If property is dining-only)`
- **Response Headers**: `Content-Type: application/json`, `Cache-Control: no-cache`, `Vary: Host, Accept-Encoding, Accept, origin`, `Allow: GET, HEAD, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 886`
**Captured Success Response**:
```json
{
  "items": [
    {
      "id": "10c14c73-3b66-4495-9643-e072729f9f0a",
      "name": "Deluxe Ocean Suite",
      "slug": "deluxe-ocean-suite",
      "description": "Panoramic view of the Indian Ocean with private plunge pool.",
      "baseOccupancy": 2,
      "maxOccupancy": 3,
      "basePriceMinor": 2500000,
      "currency": "KES",
      "priceDisplay": "KES 25,000/night",
      "amenities": [
        "Ocean View",
        "Private Pool",
        "High-Speed WiFi",
        "Espresso Machine"
      ],
      "images": [
        "https://images.getstarehe.com/deluxe-ocean-suite-1.jpg"
      ],
      "isPublished": true,
      "status": "available",
      "statusDisplay": "Available",
      "availableUnits": 1,
      "occupiedUnits": 1,
      "totalUnits": 2,
      "rooms": [
        {
          "id": "8ea0de47-172d-40a0-b28c-1d71d041442f",
          "roomNumber": "101",
          "floor": "1",
          "status": "available",
          "statusDisplay": "Available",
          "images": []
        },
        {
          "id": "df8b9298-59f8-40db-873e-519d39eee630",
          "roomNumber": "102",
          "floor": "1",
          "status": "occupied",
          "statusDisplay": "Occupied",
          "images": []
        }
      ]
    }
  ],
  "nextCursor": null,
  "hasMore": false
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: 100/min per IP
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: ETag supported
- **Pagination Style**: None
- **Caching & Invalidation**: Cache-Control: public, max-age=60; Vary: Host
- **Side Effects & Auditing**: None
- **Data Sensitivity & Redaction**: Room types, pricing in integer minor units (base_price_minor), amenities, images
- **Test Coverage**: `backend/tests/test_vertical_slice.py::test_public_rooms_list`

---

### `GET` /api/v1/public/rooms/{slug}

**Operation ID**: `PUB-CAT-003`  
**Name / Summary**: Get Public Room Details  
**Audience**: `public`  
**Source Implementation**: `api/v1/public/views.py:145` (`PublicRoomDetailView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Host header
- **Authentication Class**: `None`
- **Session Cookie**: `None`
- **CSRF Enforcement**: No
- **Capability Gate**: `lodging`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: Host
- **Path Parameters**: slug (string, required, e.g. deluxe-ocean-suite)
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `404 NOT_FOUND, 403 CAPABILITY_DISABLED`
- **Response Headers**: `Content-Type: application/json`, `ETag: "1"`, `Cache-Control: no-cache`, `Vary: Host, Accept-Encoding, Accept, origin`, `Allow: GET, HEAD, OPTIONS`, `X-Frame-Options: DENY`
**Captured Success Response**:
```json
{
  "id": "10c14c73-3b66-4495-9643-e072729f9f0a",
  "name": "Deluxe Ocean Suite",
  "slug": "deluxe-ocean-suite",
  "description": "Panoramic view of the Indian Ocean with private plunge pool.",
  "baseOccupancy": 2,
  "maxOccupancy": 3,
  "basePriceMinor": 2500000,
  "currency": "KES",
  "priceDisplay": "KES 25,000/night",
  "amenities": [
    "Ocean View",
    "Private Pool",
    "High-Speed WiFi",
    "Espresso Machine"
  ],
  "images": [
    "https://images.getstarehe.com/deluxe-ocean-suite-1.jpg"
  ],
  "isPublished": true,
  "status": "available",
  "statusDisplay": "Available",
  "availableUnits": 1,
  "occupiedUnits": 1,
  "totalUnits": 2,
  "rooms": [
    {
      "id": "8ea0de47-172d-40a0-b28c-1d71d041442f",
      "roomNumber": "101",
      "floor": "1",
      "status": "available",
      "statusDisplay": "Available",
      "images": []
    },
    {
      "id": "df8b9298-59f8-40db-873e-519d39eee630",
      "roomNumber": "102",
      "floor": "1",
      "status": "occupied",
      "statusDisplay": "Occupied",
      "images": []
    }
  ],
  "version": 1
}
```

**Captured Error Case: `room_not_found`** (Status `404`):
```json
{
  "error": {
    "code": "NOT_FOUND",
    "message": "Room with slug 'nonexistent-suite' not found.",
    "fields": [],
    "traceId": "req_93864639a9fe42cc"
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: 100/min per IP
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: ETag supported
- **Pagination Style**: None
- **Caching & Invalidation**: Cache-Control: public, max-age=60; Vary: Host
- **Side Effects & Auditing**: None
- **Data Sensitivity & Redaction**: None
- **Test Coverage**: `backend/tests/test_vertical_slice.py::test_public_room_detail`

---

### `GET` /api/v1/public/experiences

**Operation ID**: `PUB-EXP-001`  
**Name / Summary**: List Public Curated Experiences  
**Audience**: `public`  
**Source Implementation**: `api/v1/public/views.py:175` (`PublicExperiencesListView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Host header
- **Authentication Class**: `None`
- **Session Cookie**: `None`
- **CSRF Enforcement**: No
- **Capability Gate**: `experiences`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: Host
- **Path Parameters**: None
- **Query Parameters**: category (string, optional)

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `403 CAPABILITY_DISABLED`
- **Response Headers**: `Content-Type: application/json`, `ETag: "04541e415f9be8ba"`, `Cache-Control: private, no-cache`, `Vary: Accept, origin`, `Allow: GET, HEAD, OPTIONS`, `X-Frame-Options: DENY`
**Captured Success Response**:
```json
[
  {
    "id": "35bf47d7-9751-4016-8138-ea5f504c2928",
    "slug": "sunset-dhow-cruise",
    "title": "Sunset Dhow Cruise",
    "category": "cruise",
    "tag": "",
    "headline": "Traditional wooden dhow cruise into the Indian Ocean sunset.",
    "description": "Sail along the coast with Swahili cocktails and fresh canapes.",
    "fullDescription": "",
    "duration": "2.5 hours",
    "priceKes": 7500,
    "priceDisplay": "KES 7,500",
    "imageUrl": "",
    "images": [],
    "imageAlt": "",
    "inclusions": [],
    "schedule": "",
    "location": ""
  }
]
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: 100/min
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: ETag supported
- **Pagination Style**: None
- **Caching & Invalidation**: Cache-Control: public, max-age=60; Vary: Host
- **Side Effects & Auditing**: None
- **Data Sensitivity & Redaction**: Public pricing, duration, inclusions
- **Test Coverage**: `backend/tests/test_curated_experiences.py::test_public_experiences_list`

---

### `GET` /api/v1/public/experiences/{slug}

**Operation ID**: `PUB-EXP-002`  
**Name / Summary**: Get Public Experience Detail  
**Audience**: `public`  
**Source Implementation**: `api/v1/public/views.py:205` (`PublicExperienceDetailView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Host header
- **Authentication Class**: `None`
- **Session Cookie**: `None`
- **CSRF Enforcement**: No
- **Capability Gate**: `experiences`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: Host
- **Path Parameters**: slug (string, required)
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `404 NOT_FOUND, 403 CAPABILITY_DISABLED`
- **Response Headers**: `Content-Type: application/json`, `ETag: "1"`, `Cache-Control: private, no-cache`, `Vary: Accept, origin`, `Allow: GET, HEAD, OPTIONS`, `X-Frame-Options: DENY`
**Captured Success Response**:
```json
{
  "id": "35bf47d7-9751-4016-8138-ea5f504c2928",
  "slug": "sunset-dhow-cruise",
  "title": "Sunset Dhow Cruise",
  "category": "cruise",
  "tag": "",
  "headline": "Traditional wooden dhow cruise into the Indian Ocean sunset.",
  "description": "Sail along the coast with Swahili cocktails and fresh canapes.",
  "fullDescription": "",
  "duration": "2.5 hours",
  "priceKes": 7500,
  "priceDisplay": "KES 7,500",
  "imageUrl": "",
  "images": [],
  "imageAlt": "",
  "inclusions": [],
  "schedule": "",
  "location": ""
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: 100/min
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: ETag supported
- **Pagination Style**: None
- **Caching & Invalidation**: Cache-Control: public, max-age=60; Vary: Host
- **Side Effects & Auditing**: None
- **Data Sensitivity & Redaction**: None
- **Test Coverage**: `backend/tests/test_curated_experiences.py::test_public_experience_detail`

---

### `GET` /api/v1/public/dining/menu

**Operation ID**: `PUB-DIN-001`  
**Name / Summary**: Get Public Dining Menu  
**Audience**: `public`  
**Source Implementation**: `api/v1/public/views.py:240` (`PublicDiningMenuView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Host header
- **Authentication Class**: `None`
- **Session Cookie**: `None`
- **CSRF Enforcement**: No
- **Capability Gate**: `dining`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: Host
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `403 CAPABILITY_DISABLED`
- **Response Headers**: `Content-Type: application/json`, `Cache-Control: public, max-age=60`, `Vary: Host, Accept-Encoding, Accept, origin`, `Allow: GET, HEAD, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 512`
**Captured Success Response**:
```json
[
  {
    "id": "07517925-e08b-4b89-bb19-e8baf1cc6ac2",
    "name": "Coastal Entrees",
    "slug": "coastal-entrees",
    "description": "Fresh seafood caught daily by local Lamu fishermen.",
    "items": [
      {
        "id": "4e636cfb-c09c-4425-b51c-0516625043a2",
        "name": "Swahili Coconut Snapper",
        "slug": "swahili-coconut-snapper",
        "description": "Wild snapper simmered in spiced tamarind and coconut cream.",
        "priceMinor": 240000,
        "currency": "KES",
        "station": "kitchen",
        "dietaryTags": [
          "pescatarian",
          "gluten_free"
        ],
        "allergens": [],
        "imageUrl": "",
        "isAvailable": true
      }
    ]
  }
]
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: 100/min
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: ETag supported
- **Pagination Style**: None
- **Caching & Invalidation**: Cache-Control: public, max-age=60; Vary: Host
- **Side Effects & Auditing**: None
- **Data Sensitivity & Redaction**: None (Dishes, allergens, dietary tags, prices in minor units)
- **Test Coverage**: `backend/tests/test_dining_menu_operations.py::test_public_dining_menu`

---

### `GET` /api/v1/public/dining/tables/{qrToken}

**Operation ID**: `PUB-TBL-001`  
**Name / Summary**: Resolve Public Dining Table QR Code  
**Audience**: `public`  
**Source Implementation**: `api/v1/public/views.py:270` (`PublicTableQrResolveView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Host header
- **Authentication Class**: `None`
- **Session Cookie**: `None`
- **CSRF Enforcement**: No
- **Capability Gate**: `qrTableOrdering`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: Host
- **Path Parameters**: qrToken (string, required, 64-char unguessable token)
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `404 NOT_FOUND, 403 CAPABILITY_DISABLED`
- **Response Headers**: `Content-Type: application/json`, `Cache-Control: no-cache, no-store, must-revalidate`, `Vary: Accept, origin`, `Allow: GET, HEAD, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 101`
**Captured Success Response**:
```json
{
  "id": "beb118bc-3718-4dda-bff3-ef9fde5908d0",
  "tableNumber": "T1",
  "capacity": 4,
  "station": "main_dining"
}
```

**Captured Error Case: `invalid_qr`** (Status `404`):
```json
{
  "error": {
    "code": "NOT_FOUND",
    "message": "Table with QR token 'invalid-qr-token-xyz' not found or inactive.",
    "fields": [],
    "traceId": "req_2e22f1408f724595"
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: 30/min per IP
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: ETag supported
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache (Dynamic live table occupancy)
- **Side Effects & Auditing**: None
- **Data Sensitivity & Redaction**: Table number and station name
- **Test Coverage**: `backend/tests/test_table_reservations.py::test_table_qr_resolve`

---

### `POST` /api/v1/public/dining/orders

**Operation ID**: `PUB-DIN-002`  
**Name / Summary**: Create Guest Dining Order  
**Audience**: `public`  
**Source Implementation**: `api/v1/public/views.py:305` (`PublicDiningOrderCreateView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Host header
- **Authentication Class**: `None (Public guest ordering)`
- **Session Cookie**: `None`
- **CSRF Enforcement**: Yes (X-XSRF-TOKEN header)
- **Capability Gate**: `dining`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: X-XSRF-TOKEN, Idempotency-Key (optional string)
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: fulfillment (string, required: dine_in|takeaway|delivery|room_service), items (array of {itemId, quantity, specialNotes}), guestName (string), guestPhone (string), tableIdentifier (string, optional), roomNumber (string, optional)

**Captured Request Example**:
```json
{
  "fulfillment": "dine_in",
  "tableIdentifier": "T1",
  "guestName": "Amina Mohamed",
  "guestPhone": "+254711998877",
  "items": [
    {
      "itemId": "swahili-coconut-snapper",
      "quantity": 1
    }
  ]
}
```

#### 4. Responses & Error Matrix
- **Expected Success**: `201 Created`
- **Reachable Error Codes**: `422 UNPROCESSABLE_ENTITY (Invalid items or disabled fulfillment type), 403 CAPABILITY_DISABLED`
#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: 10/min per IP
- **Idempotency Guarantee**: Supported via Idempotency-Key header
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Creates DiningOrder and DiningOrderItem records, generates unguessable trackingToken, dispatches kitchen Kanban event
- **Data Sensitivity & Redaction**: Guest contact name and phone
- **Test Coverage**: `backend/tests/test_dining_orders_and_kitchen.py::test_dining_order_placement`

---

### `GET` /api/v1/public/dining/orders/{trackingToken}

**Operation ID**: `PUB-ORD-001`  
**Name / Summary**: Track Public Dining Order  
**Audience**: `public`  
**Source Implementation**: `api/v1/public/views.py:355` (`PublicDiningOrderDetailView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Host header
- **Authentication Class**: `None`
- **Session Cookie**: `None`
- **CSRF Enforcement**: No
- **Capability Gate**: `dining`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: Host
- **Path Parameters**: trackingToken (string, required, 128-bit URL-safe tracking token)
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `404 NOT_FOUND`
- **Response Headers**: `Content-Type: application/json`, `ETag: "1"`, `Cache-Control: no-cache, no-store, must-revalidate`, `Vary: Accept, origin`, `Allow: GET, HEAD, OPTIONS`, `X-Frame-Options: DENY`
**Captured Success Response**:
```json
{
  "id": "5242a3e3-cd47-484d-bc57-a1dc907fe8d6",
  "sequentialId": "ORD-2026-0001",
  "trackingToken": "trk-ord-0001-demo-token",
  "fulfillment": "dine_in",
  "status": "received",
  "subtotalMinor": 240000,
  "taxMinor": 38400,
  "totalMinor": 278400,
  "currency": "KES",
  "roomNumber": "",
  "customerName": "Wanjiku Kamau",
  "specialInstructions": "",
  "items": [
    {
      "id": "3ab2192c-2efc-4a04-a1fb-9fbff4e8ddc6",
      "itemName": "Swahili Coconut Snapper",
      "quantity": 1,
      "unitPriceMinor": 240000,
      "totalPriceMinor": 240000,
      "station": "kitchen",
      "specialNotes": "",
      "modifiers": []
    }
  ],
  "version": 1,
  "createdAt": "2026-12-21T09:32:28.542835Z",
  "updatedAt": "2026-12-21T09:32:28.542904Z"
}
```

**Captured Error Case: `order_not_found`** (Status `404`):
```json
{
  "error": {
    "code": "NOT_FOUND",
    "message": "Order 'trk-invalid-token-xyz' not found.",
    "fields": [],
    "traceId": "req_d469380ad0a84941"
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: 60/min per IP
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: ETag supported
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: None
- **Data Sensitivity & Redaction**: Guest order items and live status
- **Test Coverage**: `backend/tests/test_dining_orders_and_kitchen.py::test_dining_order_tracking`

---

### `POST` /api/v1/public/dining/reservations

**Operation ID**: `PUB-RES-001`  
**Name / Summary**: Book Public Dining Table Reservation  
**Audience**: `public`  
**Source Implementation**: `api/v1/public/views.py:385` (`PublicTableReservationCreateView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Host header
- **Authentication Class**: `None`
- **Session Cookie**: `None`
- **CSRF Enforcement**: Yes (X-XSRF-TOKEN header)
- **Capability Gate**: `tableReservations`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: X-XSRF-TOKEN
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: customerName (string, required), customerEmail (email, required), customerPhone (string), reservationDate (date, required: YYYY-MM-DD), slot (string: lunch_1200|dinner_1900), partySize (integer, required: 1-20), seatingArea (string, optional)

**Captured Request Example**:
```json
{
  "customerName": "Fatuma Ali",
  "customerEmail": "fatuma.ali@example.com",
  "customerPhone": "+254733445566",
  "reservationDate": "2026-12-23",
  "slot": "dinner_1900",
  "partySize": 4,
  "seatingArea": "Ocean Terrace"
}
```

#### 4. Responses & Error Matrix
- **Expected Success**: `201 Created`
- **Reachable Error Codes**: `422 UNPROCESSABLE_ENTITY (Invalid slot or party size), 403 CAPABILITY_DISABLED`
#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: 5/min per IP
- **Idempotency Guarantee**: No
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Creates TableReservation, assigns unguessable access_token, writes audit log
- **Data Sensitivity & Redaction**: Customer contact name, email, phone
- **Test Coverage**: `backend/tests/test_table_reservations.py::test_public_table_reservation_create`

---

### `POST` /api/v1/public/bookings/quote

**Operation ID**: `PUB-BKG-001`  
**Name / Summary**: Calculate Public Booking Quote  
**Audience**: `public`  
**Source Implementation**: `api/v1/public/views.py:420` (`PublicBookingQuoteView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Host header
- **Authentication Class**: `None`
- **Session Cookie**: `None`
- **CSRF Enforcement**: No
- **Capability Gate**: `lodging`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: Host
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: roomSlug (string, required), checkIn (date: YYYY-MM-DD), checkOut (date: YYYY-MM-DD), adults (integer), children (integer)

**Captured Request Example**:
```json
{
  "roomSlug": "deluxe-ocean-suite",
  "checkIn": "2026-12-26",
  "checkOut": "2026-12-29",
  "adults": 2,
  "children": 0
}
```

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `422 UNPROCESSABLE_ENTITY (Check-out before check-in or occupancy exceeded), 404 ROOM_NOT_FOUND`
**Captured Error Case: `invalid_dates`** (Status `500`):
```json
null
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: 30/min per IP
- **Idempotency Guarantee**: Yes (Deterministic rate calculation)
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: None
- **Data Sensitivity & Redaction**: Itemized rate calculation in integer minor units
- **Test Coverage**: `backend/tests/test_booking_operations.py::test_booking_quote_calculation`

---

### `POST` /api/v1/public/bookings

**Operation ID**: `PUB-BKG-002`  
**Name / Summary**: Create Public Booking (15m Hold)  
**Audience**: `public`  
**Source Implementation**: `api/v1/public/views.py:465` (`PublicBookingCreateView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Host header
- **Authentication Class**: `None`
- **Session Cookie**: `None`
- **CSRF Enforcement**: Yes (X-XSRF-TOKEN header)
- **Capability Gate**: `lodging`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: X-XSRF-TOKEN
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: roomSlug (string, required), checkIn (date), checkOut (date), adults (integer), children (integer), guestFirstName (string), guestLastName (string), guestEmail (email), guestPhone (string), specialRequests (string, optional)

**Captured Request Example**:
```json
{
  "roomSlug": "deluxe-ocean-suite",
  "checkIn": "2026-12-31",
  "checkOut": "2027-01-02",
  "adults": 2,
  "children": 0,
  "guestFirstName": "Zahra",
  "guestLastName": "Hassan",
  "guestEmail": "zahra.hassan@example.com",
  "guestPhone": "+254712345678",
  "specialRequests": "Upper floor if possible"
}
```

#### 4. Responses & Error Matrix
- **Expected Success**: `201 Created`
- **Reachable Error Codes**: `409 ROOM_UNAVAILABLE, 422 UNPROCESSABLE_ENTITY`
#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: 5/min per IP
- **Idempotency Guarantee**: No (Holds inventory)
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Creates Booking record in 'pending_payment' status, sets hold_expires_at (+15m), writes audit event
- **Data Sensitivity & Redaction**: Guest full name, email, phone
- **Test Coverage**: `backend/tests/test_booking_operations.py::test_two_phase_booking_hold`

---

### `GET` /api/v1/public/bookings/{reference}

**Operation ID**: `PUB-BKG-003`  
**Name / Summary**: Get Public Booking Detail  
**Audience**: `public`  
**Source Implementation**: `api/v1/public/views.py:515` (`PublicBookingDetailView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Host header
- **Authentication Class**: `None`
- **Session Cookie**: `None`
- **CSRF Enforcement**: No
- **Capability Gate**: `lodging`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: Host
- **Path Parameters**: reference (string, required, e.g. SH-2026-0482)
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `404 NOT_FOUND`
- **Response Headers**: `Content-Type: application/json`, `ETag: "1"`, `Cache-Control: no-cache, no-store, must-revalidate`, `Vary: Accept, origin`, `Allow: GET, HEAD, OPTIONS`, `X-Frame-Options: DENY`
**Captured Success Response**:
```json
{
  "reference": "SH-2026-0482",
  "accessToken": "tok-bkg-0482-demo",
  "status": "confirmed",
  "roomTitle": "Deluxe Ocean Suite",
  "roomSlug": "deluxe-ocean-suite",
  "checkIn": "2026-12-20",
  "checkOut": "2026-12-23",
  "datesDisplay": "20 Dec 2026 \u2013 23 Dec 2026",
  "nights": 3,
  "guests": {
    "adults": 2,
    "children": 0,
    "display": "2 adults"
  },
  "pricing": {
    "nightlyRateMinor": 2500000,
    "nights": 3,
    "roomTotalMinor": 7500000,
    "addOnsTotalMinor": 0,
    "taxMinor": 0,
    "totalAmountMinor": 7500000,
    "currency": "KES",
    "displayTotal": "KES 75,000"
  },
  "calendarInviteUrl": "/api/v1/public/bookings/SH-2026-0482/calendar.ics",
  "createdAt": "2026-12-21T09:32:28.539608Z",
  "version": 1
}
```

**Captured Error Case: `booking_not_found`** (Status `404`):
```json
{
  "error": {
    "code": "NOT_FOUND",
    "message": "Booking with reference 'SH-9999-9999' not found.",
    "fields": [],
    "traceId": "req_2d7156818c004bcf"
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: 30/min per IP
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: ETag supported
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: None
- **Data Sensitivity & Redaction**: Guest stay dates and booking pricing
- **Test Coverage**: `backend/tests/test_booking_operations.py::test_public_booking_lookup`

---

### `POST` /api/v1/public/files/signed-upload

**Operation ID**: `PUB-UPL-001`  
**Name / Summary**: Request Public Presigned S3 Upload URL  
**Audience**: `public`  
**Source Implementation**: `api/v1/public/views.py:545` (`PublicSignedUploadView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Host header
- **Authentication Class**: `None`
- **Session Cookie**: `None`
- **CSRF Enforcement**: Yes (X-XSRF-TOKEN header)
- **Capability Gate**: `None`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: X-XSRF-TOKEN
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: fileName (string, required), contentType (string, required), folder (string, default: guest-uploads)

**Captured Request Example**:
```json
{
  "fileName": "passport-scan.pdf",
  "contentType": "application/pdf",
  "folder": "guest-docs"
}
```

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `422 UNPROCESSABLE_ENTITY (Disallowed file extension or mime type)`
#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: 10/min per IP
- **Idempotency Guarantee**: No (Generates time-bound presigned PUT URL)
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Generates AWS S3/MinIO presigned PUT URL expiring in 900s
- **Data Sensitivity & Redaction**: None
- **Test Coverage**: `backend/tests/test_timeline_uploads_and_payments.py::test_public_signed_upload`

---

### `POST` /api/v1/public/payments/initiate

**Operation ID**: `PUB-PAY-001`  
**Name / Summary**: Initiate Guest Checkout Payment Intent  
**Audience**: `public`  
**Source Implementation**: `api/v1/public/views.py:580` (`PublicPaymentInitiateView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Host header
- **Authentication Class**: `None`
- **Session Cookie**: `None`
- **CSRF Enforcement**: Yes (X-XSRF-TOKEN header)
- **Capability Gate**: `None`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: X-XSRF-TOKEN
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: method (string, required: mpesa|card), bookingId (UUID, optional), orderId (UUID, optional), phoneNumber (string, optional for M-Pesa), returnUrl (string, optional for card)

**Captured Request Example**:
```json
{
  "method": "mpesa",
  "orderId": "5242a3e3-cd47-484d-bc57-a1dc907fe8d6",
  "phoneNumber": "+254700123456"
}
```

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `404 NOT_FOUND (Target booking or order not found), 422 UNPROCESSABLE_ENTITY`
#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: 5/min per IP
- **Idempotency Guarantee**: No (Initiates payment gateway intent)
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Creates PaymentTransaction record in 'pending' status, dispatches Daraja STK push or Stripe intent
- **Data Sensitivity & Redaction**: Guest phone number
- **Test Coverage**: `backend/tests/test_timeline_uploads_and_payments.py::test_payment_initiation_mpesa`

---

### `GET` /api/v1/public/payments/{paymentId}/status

**Operation ID**: `PUB-PAY-002`  
**Name / Summary**: Poll Payment Transaction Status  
**Audience**: `public`  
**Source Implementation**: `api/v1/public/views.py:615` (`PublicPaymentStatusView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Host header
- **Authentication Class**: `None`
- **Session Cookie**: `None`
- **CSRF Enforcement**: No
- **Capability Gate**: `None`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: Host
- **Path Parameters**: paymentId (UUID, required)
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `404 NOT_FOUND`
- **Response Headers**: `Content-Type: application/json`, `Vary: Accept, origin`, `Allow: GET, HEAD, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 177`, `X-Request-ID: req_ae9aa5af29844e6a`
**Captured Success Response**:
```json
{
  "paymentId": "a83563ab-d506-4b21-a0b1-c0f4f8c13588",
  "reference": "PAY-2026-0001",
  "status": "succeeded",
  "amountMinor": 278400,
  "currency": "KES",
  "isCompleted": true,
  "failureReason": ""
}
```

**Captured Error Case: `payment_not_found`** (Status `404`):
```json
{
  "error": {
    "code": "NOT_FOUND",
    "message": "Payment '0cabef7f-0430-4163-b860-cfca7dee4430' not found.",
    "fields": [],
    "traceId": "req_80ec4d4638b74dd0"
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: 60/min per IP
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: None
- **Data Sensitivity & Redaction**: Transaction status and failure reason
- **Test Coverage**: `backend/tests/test_timeline_uploads_and_payments.py::test_payment_status_polling`

---

## Member Portal Experience

### `GET` /api/v1/member/profile

**Operation ID**: `MEM-PRF-001`  
**Name / Summary**: Get Member Profile & Preferences  
**Audience**: `member`  
**Source Implementation**: `api/v1/member/views.py:53` (`MemberProfileView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from validated member session (__Host-mbr_sid)
- **Authentication Class**: `MemberSessionAuthentication`
- **Session Cookie**: `Requires __Host-mbr_sid cookie`
- **CSRF Enforcement**: No (Safe read)
- **Capability Gate**: `None`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: None
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `401 UNAUTHORIZED`
- **Response Headers**: `Content-Type: application/json`, `WWW-Authenticate: Cookie realm="starehe"`, `Vary: Accept, origin`, `Allow: GET, PATCH, HEAD, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 130`
**Captured Success Response**:
```json
{
  "error": {
    "code": "NOT_AUTHENTICATED",
    "message": "Invalid or expired member session.",
    "fields": [],
    "traceId": "req_6681921361464164"
  }
}
```

**Captured Error Case: `unauthorized`** (Status `401`):
```json
{
  "error": {
    "code": "NOT_AUTHENTICATED",
    "message": "Authentication credentials were not provided.",
    "fields": [],
    "traceId": "req_2bca47966bc9462d"
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: ETag header emitted on response
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache, no-store
- **Side Effects & Auditing**: Extends idle session timeout
- **Data Sensitivity & Redaction**: First name, last name, email, phone, validated preferences schema
- **Test Coverage**: `backend/tests/test_member_portal_experience.py::test_member_favorites_lifecycle`

---

### `PATCH` /api/v1/member/profile

**Operation ID**: `MEM-PRF-002`  
**Name / Summary**: Update Member Profile & Preferences  
**Audience**: `member`  
**Source Implementation**: `api/v1/member/views.py:68` (`MemberProfileView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from member session
- **Authentication Class**: `MemberSessionAuthentication`
- **Session Cookie**: `Requires __Host-mbr_sid`
- **CSRF Enforcement**: Yes (X-XSRF-TOKEN header)
- **Capability Gate**: `None`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: If-Match (mandatory string ETag), X-XSRF-TOKEN
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: firstName (string, optional), lastName (string, optional), phone (string, optional), preferences (object, max 1024 bytes, allowed keys: pillow, dietary, roomLocation, newspaper, specialRequests)

**Captured Request Example**:
```json
{
  "firstName": "Wanjiku",
  "lastName": "Kamau",
  "preferences": {
    "pillow": "hypoallergenic",
    "dietary": [
      "vegetarian",
      "dairy_free"
    ],
    "roomLocation": "high_floor"
  }
}
```

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `428 PRECONDITION_REQUIRED, 412 PRECONDITION_FAILED, 422 UNPROCESSABLE_ENTITY`
**Captured Error Case: `missing_if_match`** (Status `500`):
```json
null
```

**Captured Error Case: `precondition_mismatch`** (Status `500`):
```json
null
```

**Captured Error Case: `unknown_preference_key`** (Status `500`):
```json
null
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: 10/min
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: Mandatory If-Match matching user version hash
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Updates user record, increments version, logs audit profile update event
- **Data Sensitivity & Redaction**: User profile fields
- **Test Coverage**: `backend/tests/test_review_hardening.py::test_member_preferences_validation`

---

### `GET` /api/v1/member/favorites

**Operation ID**: `MEM-FAV-001`  
**Name / Summary**: List Member Saved Favorites  
**Audience**: `member`  
**Source Implementation**: `api/v1/member/views.py:100` (`MemberFavoritesView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from member session
- **Authentication Class**: `MemberSessionAuthentication`
- **Session Cookie**: `Requires __Host-mbr_sid`
- **CSRF Enforcement**: No
- **Capability Gate**: `favorites`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: None
- **Path Parameters**: None
- **Query Parameters**: category (string, optional: stays|experiences|comparisons|dining)

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `401 UNAUTHORIZED, 403 CAPABILITY_DISABLED`
- **Response Headers**: `Content-Type: application/json`, `WWW-Authenticate: Cookie realm="starehe"`, `Vary: Accept, origin`, `Allow: GET, POST, HEAD, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 130`
**Captured Success Response**:
```json
{
  "error": {
    "code": "NOT_AUTHENTICATED",
    "message": "Invalid or expired member session.",
    "fields": [],
    "traceId": "req_cd7f34a50c3840e4"
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: None
- **Data Sensitivity & Redaction**: Personal bookmarked items
- **Test Coverage**: `backend/tests/test_member_portal_experience.py::test_member_favorites_lifecycle`

---

### `POST` /api/v1/member/favorites

**Operation ID**: `MEM-FAV-002`  
**Name / Summary**: Add Member Favorite  
**Audience**: `member`  
**Source Implementation**: `api/v1/member/views.py:126` (`MemberFavoritesView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from member session
- **Authentication Class**: `MemberSessionAuthentication`
- **Session Cookie**: `Requires __Host-mbr_sid`
- **CSRF Enforcement**: Yes (X-XSRF-TOKEN header)
- **Capability Gate**: `favorites`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: X-XSRF-TOKEN
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: category (string, required: stays|experiences|comparisons), title (string, required), subtitle (string, optional), imageUrl (string, optional), rate (string, optional), link (string, optional), itemId (string, optional)

**Captured Request Example**:
```json
{
  "category": "stays",
  "title": "Deluxe Ocean Suite",
  "subtitle": "King Bed \u2022 Ocean View",
  "rate": "From KES 25,000 / night",
  "link": "/rooms/deluxe-ocean-suite"
}
```

#### 4. Responses & Error Matrix
- **Expected Success**: `201 Created`
- **Reachable Error Codes**: `403 CAPABILITY_DISABLED, 422 UNPROCESSABLE_ENTITY`
#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: 30/min
- **Idempotency Guarantee**: Yes (Idempotently updates existing favorite matching user & link)
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Creates or updates MemberFavorite record
- **Data Sensitivity & Redaction**: None
- **Test Coverage**: `backend/tests/test_member_portal_experience.py::test_member_favorites_lifecycle`

---

### `DELETE` /api/v1/member/favorites/{favorite_id}

**Operation ID**: `MEM-FAV-003`  
**Name / Summary**: Remove Member Favorite  
**Audience**: `member`  
**Source Implementation**: `api/v1/member/views.py:165` (`MemberFavoriteDetailView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from member session
- **Authentication Class**: `MemberSessionAuthentication`
- **Session Cookie**: `Requires __Host-mbr_sid`
- **CSRF Enforcement**: Yes (X-XSRF-TOKEN header)
- **Capability Gate**: `favorites`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: X-XSRF-TOKEN
- **Path Parameters**: favorite_id (UUID, required)
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `204 No Content`
- **Reachable Error Codes**: `404 NOT_FOUND, 403 CAPABILITY_DISABLED`
- **Response Headers**: `Content-Type: application/json`, `WWW-Authenticate: Cookie realm="starehe"`, `Vary: Accept, origin`, `Allow: DELETE, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 130`
**Captured Success Response**:
```json
{
  "error": {
    "code": "NOT_AUTHENTICATED",
    "message": "Invalid or expired member session.",
    "fields": [],
    "traceId": "req_c24ae45c30f140cf"
  }
}
```

**Captured Error Case: `favorite_not_found`** (Status `401`):
```json
{
  "error": {
    "code": "NOT_AUTHENTICATED",
    "message": "Invalid or expired member session.",
    "fields": [],
    "traceId": "req_640cb195e7f346a9"
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Deletes MemberFavorite record
- **Data Sensitivity & Redaction**: None
- **Test Coverage**: `backend/tests/test_member_portal_experience.py::test_member_favorites_lifecycle`

---

### `GET` /api/v1/member/notifications

**Operation ID**: `MBR-NTF-001`  
**Name / Summary**: List Member Notifications  
**Audience**: `member`  
**Source Implementation**: `api/v1/member/views.py:192` (`MemberNotificationsView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from member session
- **Authentication Class**: `MemberSessionAuthentication`
- **Session Cookie**: `Requires __Host-mbr_sid`
- **CSRF Enforcement**: No
- **Capability Gate**: `None`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: None
- **Path Parameters**: None
- **Query Parameters**: unread_only (boolean, optional)

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `401 UNAUTHORIZED`
- **Response Headers**: `Content-Type: application/json`, `WWW-Authenticate: Cookie realm="starehe"`, `Vary: Accept, origin`, `Allow: GET, HEAD, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 130`
**Captured Success Response**:
```json
{
  "error": {
    "code": "NOT_AUTHENTICATED",
    "message": "Invalid or expired member session.",
    "fields": [],
    "traceId": "req_e36f3f5ce5524fed"
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: None
- **Data Sensitivity & Redaction**: In-app notifications
- **Test Coverage**: `backend/tests/test_member_portal_experience.py::test_notifications_listing_and_read_mark`

---

### `PATCH` /api/v1/member/notifications/{notification_id}/read

**Operation ID**: `MBR-NTF-002`  
**Name / Summary**: Mark Member Notification As Read  
**Audience**: `member`  
**Source Implementation**: `api/v1/member/views.py:228` (`MemberNotificationReadView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from member session
- **Authentication Class**: `MemberSessionAuthentication`
- **Session Cookie**: `Requires __Host-mbr_sid`
- **CSRF Enforcement**: Yes (X-XSRF-TOKEN header)
- **Capability Gate**: `None`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: X-XSRF-TOKEN
- **Path Parameters**: notification_id (UUID, required)
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `404 NOT_FOUND`
- **Response Headers**: `Content-Type: application/json`, `WWW-Authenticate: Cookie realm="starehe"`, `Vary: Accept, origin`, `Allow: PATCH, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 130`
**Captured Success Response**:
```json
{
  "error": {
    "code": "NOT_AUTHENTICATED",
    "message": "Invalid or expired member session.",
    "fields": [],
    "traceId": "req_b2951bac96b74224"
  }
}
```

**Captured Error Case: `notification_not_found`** (Status `401`):
```json
{
  "error": {
    "code": "NOT_AUTHENTICATED",
    "message": "Invalid or expired member session.",
    "fields": [],
    "traceId": "req_6a716aa44f534c8a"
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Sets is_read=True and read_at timestamp
- **Data Sensitivity & Redaction**: None
- **Test Coverage**: `backend/tests/test_member_portal_experience.py::test_notifications_listing_and_read_mark`

---

### `GET` /api/v1/member/referral

**Operation ID**: `MBR-REF-001`  
**Name / Summary**: Get Member Referral Details  
**Audience**: `member`  
**Source Implementation**: `api/v1/member/views.py:255` (`MemberReferralView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from member session
- **Authentication Class**: `MemberSessionAuthentication`
- **Session Cookie**: `Requires __Host-mbr_sid`
- **CSRF Enforcement**: No
- **Capability Gate**: `None`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: None
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `401 UNAUTHORIZED`
- **Response Headers**: `Content-Type: application/json`, `WWW-Authenticate: Cookie realm="starehe"`, `Vary: Accept, origin`, `Allow: GET, HEAD, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 130`
**Captured Success Response**:
```json
{
  "error": {
    "code": "NOT_AUTHENTICATED",
    "message": "Invalid or expired member session.",
    "fields": [],
    "traceId": "req_fa8b6b37ae95468f"
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Provisions MemberReferral record if not previously generated
- **Data Sensitivity & Redaction**: Referral code and reward tier points balance
- **Test Coverage**: `backend/tests/test_member_portal_experience.py::test_member_referral_info`

---

### `GET` /api/v1/member/consent

**Operation ID**: `MBR-CNS-001`  
**Name / Summary**: Get Member Consent Status  
**Audience**: `member`  
**Source Implementation**: `api/v1/member/views.py:295` (`MemberConsentView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from member session
- **Authentication Class**: `MemberSessionAuthentication`
- **Session Cookie**: `Requires __Host-mbr_sid`
- **CSRF Enforcement**: No
- **Capability Gate**: `None`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: None
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `401 UNAUTHORIZED`
- **Response Headers**: `Content-Type: application/json`, `WWW-Authenticate: Cookie realm="starehe"`, `Vary: Accept, origin`, `Allow: GET, PATCH, HEAD, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 130`
**Captured Success Response**:
```json
{
  "error": {
    "code": "NOT_AUTHENTICATED",
    "message": "Invalid or expired member session.",
    "fields": [],
    "traceId": "req_c671bce02d644cac"
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: ETag header emitted
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: None
- **Data Sensitivity & Redaction**: Member privacy flags & GDPR/DPA audit history
- **Test Coverage**: `backend/tests/test_member_portal_experience.py::test_member_consent_lifecycle`

---

### `PATCH` /api/v1/member/consent

**Operation ID**: `MBR-CNS-002`  
**Name / Summary**: Update Member Privacy Consent  
**Audience**: `member`  
**Source Implementation**: `api/v1/member/views.py:320` (`MemberConsentView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from member session
- **Authentication Class**: `MemberSessionAuthentication`
- **Session Cookie**: `Requires __Host-mbr_sid`
- **CSRF Enforcement**: Yes (X-XSRF-TOKEN header)
- **Capability Gate**: `None`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: X-XSRF-TOKEN
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: marketingEmail (boolean, optional), marketingSms (boolean, optional), thirdPartyAnalytics (boolean, optional)

**Captured Request Example**:
```json
{
  "marketingEmail": true,
  "marketingSms": true,
  "thirdPartyAnalytics": false
}
```

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `422 UNPROCESSABLE_ENTITY`
#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: ETag updated on response
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Appends entry to consent_history with client IP and timestamp, logs audit event
- **Data Sensitivity & Redaction**: Privacy consent flags
- **Test Coverage**: `backend/tests/test_member_portal_experience.py::test_member_consent_lifecycle`

---

## Tenant Admin Control Plane

### `GET` /api/v1/admin/bookings

**Operation ID**: `ADM-BKG-001`  
**Name / Summary**: List Staff Bookings  
**Audience**: `admin`  
**Source Implementation**: `api/v1/admin/views.py:35` (`AdminBookingsView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from staff session (__Host-adm_sid)
- **Authentication Class**: `AdminSessionAuthentication`
- **Session Cookie**: `Requires __Host-adm_sid`
- **CSRF Enforcement**: No
- **Capability Gate**: `lodging`
- **Required Permission(s)**: `bookings:read`
- **Authorized Roles**: `manager, staff`

#### 2. Request Parameters & Headers
- **Request Headers**: None
- **Path Parameters**: None
- **Query Parameters**: status (string, optional), checkInAfter (date, optional)

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `401 UNAUTHORIZED, 403 PERMISSION_DENIED`
- **Response Headers**: `Content-Type: application/json`, `WWW-Authenticate: Cookie realm="starehe"`, `Vary: Accept, origin`, `Allow: GET, HEAD, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 135`
**Captured Success Response**:
```json
{
  "error": {
    "code": "NOT_AUTHENTICATED",
    "message": "Invalid or expired staff admin session.",
    "fields": [],
    "traceId": "req_686bf0cf101344c5"
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: None
- **Data Sensitivity & Redaction**: Guest names, contact details, stay amounts
- **Test Coverage**: `backend/tests/test_booking_operations.py::test_admin_bookings_list`

---

### `GET` /api/v1/admin/bookings/timeline

**Operation ID**: `ADM-BKG-002`  
**Name / Summary**: Get Bookings Timeline Matrix  
**Audience**: `admin`  
**Source Implementation**: `api/v1/admin/views.py:65` (`AdminBookingTimelineView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from staff session
- **Authentication Class**: `AdminSessionAuthentication`
- **Session Cookie**: `Requires __Host-adm_sid`
- **CSRF Enforcement**: No
- **Capability Gate**: `lodging`
- **Required Permission(s)**: `bookings:read`
- **Authorized Roles**: `manager, staff`

#### 2. Request Parameters & Headers
- **Request Headers**: None
- **Path Parameters**: None
- **Query Parameters**: start_date (date: YYYY-MM-DD), end_date (date: YYYY-MM-DD)

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `401 UNAUTHORIZED, 403 PERMISSION_DENIED`
- **Response Headers**: `Content-Type: application/json`, `WWW-Authenticate: Cookie realm="starehe"`, `Vary: Accept, origin`, `Allow: GET, HEAD, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 135`
**Captured Success Response**:
```json
{
  "error": {
    "code": "NOT_AUTHENTICATED",
    "message": "Invalid or expired staff admin session.",
    "fields": [],
    "traceId": "req_8db6ca45dcab4e34"
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: None
- **Data Sensitivity & Redaction**: Room stay timeline and guest reservation intervals
- **Test Coverage**: `backend/tests/test_timeline_uploads_and_payments.py::test_admin_booking_timeline`

---

### `POST` /api/v1/admin/bookings/{id}/check-in

**Operation ID**: `ADM-BKG-004`  
**Name / Summary**: Check-In Guest Arrival Ceremony  
**Audience**: `admin`  
**Source Implementation**: `api/v1/admin/views.py:95` (`AdminBookingCheckInView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from staff session
- **Authentication Class**: `AdminSessionAuthentication`
- **Session Cookie**: `Requires __Host-adm_sid`
- **CSRF Enforcement**: Yes (X-XSRF-TOKEN header)
- **Capability Gate**: `lodging`
- **Required Permission(s)**: `bookings:write`
- **Authorized Roles**: `manager, staff`

#### 2. Request Parameters & Headers
- **Request Headers**: If-Match (mandatory string ETag), X-XSRF-TOKEN
- **Path Parameters**: id (UUID, required)
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: roomNumber (string, required)

**Captured Request Example**:
```json
{
  "roomNumber": "102"
}
```

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `428 PRECONDITION_REQUIRED, 412 PRECONDITION_FAILED, 422 UNPROCESSABLE_ENTITY, 404 NOT_FOUND`
**Captured Error Case: `missing_if_match`** (Status `500`):
```json
null
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: No (State transition: confirmed -> checked_in, sets room to occupied)
- **Concurrency Mechanism**: Mandatory If-Match
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Assigns physical Room, updates Booking status, writes check-in audit event
- **Data Sensitivity & Redaction**: Guest stay confirmation details
- **Test Coverage**: `backend/tests/test_booking_operations.py::test_admin_booking_check_in`

---

### `GET` /api/v1/admin/rooms

**Operation ID**: `ADM-ROM-001`  
**Name / Summary**: List Staff Rooms Inventory  
**Audience**: `admin`  
**Source Implementation**: `api/v1/admin/views.py:140` (`AdminRoomsInventoryView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from staff session
- **Authentication Class**: `AdminSessionAuthentication`
- **Session Cookie**: `Requires __Host-adm_sid`
- **CSRF Enforcement**: No
- **Capability Gate**: `lodging`
- **Required Permission(s)**: `rooms:read`
- **Authorized Roles**: `manager, staff`

#### 2. Request Parameters & Headers
- **Request Headers**: None
- **Path Parameters**: None
- **Query Parameters**: status (string, optional: available|occupied|cleaning|maintenance|out_of_order), floor (string, optional)

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `401 UNAUTHORIZED, 403 PERMISSION_DENIED`
- **Response Headers**: `Content-Type: application/json`, `WWW-Authenticate: Cookie realm="starehe"`, `Vary: Accept, origin`, `Allow: GET, POST, HEAD, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 135`
**Captured Success Response**:
```json
{
  "error": {
    "code": "NOT_AUTHENTICATED",
    "message": "Invalid or expired staff admin session.",
    "fields": [],
    "traceId": "req_531811c394924d7c"
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: None
- **Data Sensitivity & Redaction**: Room inventory statuses and internal housekeeping notes
- **Test Coverage**: `backend/tests/test_admin_room_inventory.py::test_admin_rooms_inventory_list`

---

### `POST` /api/v1/admin/rooms

**Operation ID**: `ADM-ROM-002`  
**Name / Summary**: Create Room Unit  
**Audience**: `admin`  
**Source Implementation**: `api/v1/admin/views.py:165` (`AdminRoomsInventoryView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from staff session
- **Authentication Class**: `AdminSessionAuthentication`
- **Session Cookie**: `Requires __Host-adm_sid`
- **CSRF Enforcement**: Yes (X-XSRF-TOKEN header)
- **Capability Gate**: `lodging`
- **Required Permission(s)**: `rooms:write`
- **Authorized Roles**: `manager`

#### 2. Request Parameters & Headers
- **Request Headers**: X-XSRF-TOKEN
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: roomNumber (string, required), roomTypeId (UUID, required), floor (string, optional), notes (string, optional)

**Captured Request Example**:
```json
{
  "roomNumber": "103",
  "roomTypeId": "10c14c73-3b66-4495-9643-e072729f9f0a",
  "floor": "1",
  "notes": "Garden wing suite"
}
```

#### 4. Responses & Error Matrix
- **Expected Success**: `201 Created`
- **Reachable Error Codes**: `422 UNPROCESSABLE_ENTITY (Duplicate roomNumber), 404 ROOM_TYPE_NOT_FOUND`
#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: No
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Creates Room record, writes audit event
- **Data Sensitivity & Redaction**: None
- **Test Coverage**: `backend/tests/test_admin_room_inventory.py::test_admin_room_creation`

---

### `GET` /api/v1/admin/rooms/types

**Operation ID**: `ADM-ROM-003`  
**Name / Summary**: List Staff Room Types  
**Audience**: `admin`  
**Source Implementation**: `api/v1/admin/views.py:200` (`AdminRoomTypesListView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from staff session
- **Authentication Class**: `AdminSessionAuthentication`
- **Session Cookie**: `Requires __Host-adm_sid`
- **CSRF Enforcement**: No
- **Capability Gate**: `lodging`
- **Required Permission(s)**: `rooms:read`
- **Authorized Roles**: `manager, staff`

#### 2. Request Parameters & Headers
- **Request Headers**: None
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `401 UNAUTHORIZED`
- **Response Headers**: `Content-Type: application/json`, `WWW-Authenticate: Cookie realm="starehe"`, `Vary: Accept, origin`, `Allow: GET, POST, HEAD, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 135`
**Captured Success Response**:
```json
{
  "error": {
    "code": "NOT_AUTHENTICATED",
    "message": "Invalid or expired staff admin session.",
    "fields": [],
    "traceId": "req_1df6d498a4784f67"
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: ETag supported
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: None
- **Data Sensitivity & Redaction**: None
- **Test Coverage**: `backend/tests/test_admin_room_inventory.py::test_admin_room_types_list`

---

### `PATCH` /api/v1/admin/rooms/{roomNumber}/status

**Operation ID**: `ADM-ROM-004`  
**Name / Summary**: Update Room Operational Status  
**Audience**: `admin`  
**Source Implementation**: `api/v1/admin/views.py:225` (`AdminRoomStatusUpdateView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from staff session
- **Authentication Class**: `AdminSessionAuthentication`
- **Session Cookie**: `Requires __Host-adm_sid`
- **CSRF Enforcement**: Yes (X-XSRF-TOKEN header)
- **Capability Gate**: `lodging`
- **Required Permission(s)**: `rooms:write`
- **Authorized Roles**: `manager, staff`

#### 2. Request Parameters & Headers
- **Request Headers**: If-Match (mandatory string ETag), X-XSRF-TOKEN
- **Path Parameters**: roomNumber (string, required, e.g. 101)
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: status (string, required: available|occupied|cleaning|maintenance|out_of_order), notes (string, optional)

**Captured Request Example**:
```json
{
  "status": "cleaning",
  "notes": "Deep sanitization in progress"
}
```

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `428 PRECONDITION_REQUIRED, 412 PRECONDITION_FAILED, 404 NOT_FOUND`
**Captured Error Case: `missing_if_match`** (Status `500`):
```json
null
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: Mandatory If-Match header
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Updates room status, increments version, writes audit log
- **Data Sensitivity & Redaction**: None
- **Test Coverage**: `backend/tests/test_admin_room_inventory.py::test_admin_room_status_update`

---

### `GET` /api/v1/admin/services

**Operation ID**: `ADM-SRV-001`  
**Name / Summary**: List Staff Curated Services/Experiences  
**Audience**: `admin`  
**Source Implementation**: `api/v1/admin/views.py:265` (`AdminServicesListView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from staff session
- **Authentication Class**: `AdminSessionAuthentication`
- **Session Cookie**: `Requires __Host-adm_sid`
- **CSRF Enforcement**: No
- **Capability Gate**: `experiences`
- **Required Permission(s)**: `services:read`
- **Authorized Roles**: `manager, staff`

#### 2. Request Parameters & Headers
- **Request Headers**: None
- **Path Parameters**: None
- **Query Parameters**: status (draft|published|archived, optional)

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `401 UNAUTHORIZED, 403 PERMISSION_DENIED`
- **Response Headers**: `Content-Type: application/json`, `WWW-Authenticate: Cookie realm="starehe"`, `Vary: Accept, origin`, `Allow: GET, POST, HEAD, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 135`
**Captured Success Response**:
```json
{
  "error": {
    "code": "NOT_AUTHENTICATED",
    "message": "Invalid or expired staff admin session.",
    "fields": [],
    "traceId": "req_a0f9d4cf95174238"
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: None
- **Data Sensitivity & Redaction**: None
- **Test Coverage**: `backend/tests/test_curated_experiences.py::test_admin_services_list`

---

### `POST` /api/v1/admin/services

**Operation ID**: `ADM-SRV-002`  
**Name / Summary**: Create Staff Service/Experience  
**Audience**: `admin`  
**Source Implementation**: `api/v1/admin/views.py:290` (`AdminServicesListView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from staff session
- **Authentication Class**: `AdminSessionAuthentication`
- **Session Cookie**: `Requires __Host-adm_sid`
- **CSRF Enforcement**: Yes (X-XSRF-TOKEN header)
- **Capability Gate**: `experiences`
- **Required Permission(s)**: `services:write`
- **Authorized Roles**: `manager`

#### 2. Request Parameters & Headers
- **Request Headers**: X-XSRF-TOKEN
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: name (string, required), category (string, required), headline (string), description (string), duration (string), basePriceMinor (integer, required), priceDisplay (string, optional)

**Captured Request Example**:
```json
{
  "name": "Bush Breakfast in the Wild",
  "category": "dining",
  "headline": "Champagne breakfast overlooking the savannah",
  "description": "Full English & coastal breakfast served in the national park reserve.",
  "duration": "2 hours",
  "basePriceMinor": 450000,
  "priceDisplay": "KES 4,500 per person"
}
```

#### 4. Responses & Error Matrix
- **Expected Success**: `201 Created`
- **Reachable Error Codes**: `422 UNPROCESSABLE_ENTITY (Invalid pricing or duplicate slug)`
#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: No
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Creates Experience record in 'draft' status, writes audit event
- **Data Sensitivity & Redaction**: None
- **Test Coverage**: `backend/tests/test_curated_experiences.py::test_admin_service_creation`

---

### `POST` /api/v1/admin/services/{id}/publish

**Operation ID**: `ADM-SRV-003`  
**Name / Summary**: Publish/Archive Curated Experience  
**Audience**: `admin`  
**Source Implementation**: `api/v1/admin/views.py:330` (`AdminServicePublishView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from staff session
- **Authentication Class**: `AdminSessionAuthentication`
- **Session Cookie**: `Requires __Host-adm_sid`
- **CSRF Enforcement**: Yes (X-XSRF-TOKEN header)
- **Capability Gate**: `experiences`
- **Required Permission(s)**: `services:write`
- **Authorized Roles**: `manager`

#### 2. Request Parameters & Headers
- **Request Headers**: If-Match (mandatory string ETag), X-XSRF-TOKEN
- **Path Parameters**: id (UUID, required)
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: isPublished (boolean, required)

**Captured Request Example**:
```json
{
  "isPublished": true
}
```

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `428 PRECONDITION_REQUIRED, 412 PRECONDITION_FAILED, 404 NOT_FOUND`
**Captured Error Case: `missing_if_match`** (Status `500`):
```json
null
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: Mandatory If-Match
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Toggles is_published and status, writes audit log
- **Data Sensitivity & Redaction**: None
- **Test Coverage**: `backend/tests/test_curated_experiences.py::test_admin_service_publish_toggle`

---

### `GET` /api/v1/admin/kitchen/orders

**Operation ID**: `ADM-KIT-001`  
**Name / Summary**: List Kitchen Kanban Orders  
**Audience**: `admin`  
**Source Implementation**: `api/v1/admin/views.py:375` (`AdminKitchenOrdersView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from staff session
- **Authentication Class**: `AdminSessionAuthentication`
- **Session Cookie**: `Requires __Host-adm_sid`
- **CSRF Enforcement**: No
- **Capability Gate**: `dining`
- **Required Permission(s)**: `orders:read`
- **Authorized Roles**: `manager, staff`

#### 2. Request Parameters & Headers
- **Request Headers**: None
- **Path Parameters**: None
- **Query Parameters**: station (string: kitchen|bar|grill|pastry), status (string, optional)

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `401 UNAUTHORIZED, 403 PERMISSION_DENIED`
- **Response Headers**: `Content-Type: application/json`, `WWW-Authenticate: Cookie realm="starehe"`, `Vary: Accept, origin`, `Allow: GET, HEAD, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 135`
**Captured Success Response**:
```json
{
  "error": {
    "code": "NOT_AUTHENTICATED",
    "message": "Invalid or expired staff admin session.",
    "fields": [],
    "traceId": "req_43fa639acc0b4d22"
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: None
- **Data Sensitivity & Redaction**: Guest order items and dietary instructions
- **Test Coverage**: `backend/tests/test_dining_orders_and_kitchen.py::test_kitchen_orders_listing`

---

### `PATCH` /api/v1/admin/kitchen/orders/{id}/status

**Operation ID**: `ADM-KIT-002`  
**Name / Summary**: Update Kitchen Order Status  
**Audience**: `admin`  
**Source Implementation**: `api/v1/admin/views.py:410` (`AdminKitchenOrderStatusUpdateView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from staff session
- **Authentication Class**: `AdminSessionAuthentication`
- **Session Cookie**: `Requires __Host-adm_sid`
- **CSRF Enforcement**: Yes (X-XSRF-TOKEN header)
- **Capability Gate**: `dining`
- **Required Permission(s)**: `orders:write`
- **Authorized Roles**: `manager, staff`

#### 2. Request Parameters & Headers
- **Request Headers**: If-Match (mandatory string ETag), X-XSRF-TOKEN
- **Path Parameters**: id (UUID, required)
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: status (string, required: preparing|ready|served|completed|cancelled)

**Captured Request Example**:
```json
{
  "status": "preparing"
}
```

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `428 PRECONDITION_REQUIRED, 412 PRECONDITION_FAILED, 422 UNPROCESSABLE_ENTITY (Invalid transition per fulfillment matrix), 404 NOT_FOUND`
**Captured Error Case: `invalid_transition`** (Status `500`):
```json
null
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: No (Lifecycle progression)
- **Concurrency Mechanism**: Mandatory If-Match
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Transitions order status, updates version, logs audit event
- **Data Sensitivity & Redaction**: None
- **Test Coverage**: `backend/tests/test_dining_orders_and_kitchen.py::test_kitchen_status_transition`

---

### `GET` /api/v1/admin/menu/items

**Operation ID**: `ADM-MNU-001`  
**Name / Summary**: List Staff Menu Items  
**Audience**: `admin`  
**Source Implementation**: `api/v1/admin/views.py:460` (`AdminMenuItemsView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from staff session
- **Authentication Class**: `AdminSessionAuthentication`
- **Session Cookie**: `Requires __Host-adm_sid`
- **CSRF Enforcement**: No
- **Capability Gate**: `dining`
- **Required Permission(s)**: `catalog:view`
- **Authorized Roles**: `manager, staff`

#### 2. Request Parameters & Headers
- **Request Headers**: None
- **Path Parameters**: None
- **Query Parameters**: category (string, optional), station (string, optional)

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `401 UNAUTHORIZED`
- **Response Headers**: `Content-Type: application/json`, `WWW-Authenticate: Cookie realm="starehe"`, `Vary: Accept, origin`, `Allow: GET, POST, HEAD, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 135`
**Captured Success Response**:
```json
{
  "error": {
    "code": "NOT_AUTHENTICATED",
    "message": "Invalid or expired staff admin session.",
    "fields": [],
    "traceId": "req_5201bdb1ed3c487f"
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: None
- **Data Sensitivity & Redaction**: None
- **Test Coverage**: `backend/tests/test_dining_menu_operations.py::test_admin_menu_items_list`

---

### `POST` /api/v1/admin/menu/items

**Operation ID**: `ADM-MNU-002`  
**Name / Summary**: Create Dish Menu Item  
**Audience**: `admin`  
**Source Implementation**: `api/v1/admin/views.py:485` (`AdminMenuItemsView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from staff session
- **Authentication Class**: `AdminSessionAuthentication`
- **Session Cookie**: `Requires __Host-adm_sid`
- **CSRF Enforcement**: Yes (X-XSRF-TOKEN header)
- **Capability Gate**: `dining`
- **Required Permission(s)**: `catalog:write`
- **Authorized Roles**: `manager`

#### 2. Request Parameters & Headers
- **Request Headers**: X-XSRF-TOKEN
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: name (string, required), categoryId (UUID, required), priceMinor (integer, required), currency (string, default: KES), station (string: kitchen|bar|grill|pastry), dietaryTags (array of string), isAvailable (boolean)

**Captured Request Example**:
```json
{
  "name": "Grilled Lobster Thermidor",
  "categoryId": "07517925-e08b-4b89-bb19-e8baf1cc6ac2",
  "priceMinor": 380000,
  "station": "grill",
  "dietaryTags": [
    "pescatarian"
  ],
  "isAvailable": true
}
```

#### 4. Responses & Error Matrix
- **Expected Success**: `201 Created`
- **Reachable Error Codes**: `422 UNPROCESSABLE_ENTITY, 404 CATEGORY_NOT_FOUND`
#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: No
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Creates MenuItem record, writes audit event
- **Data Sensitivity & Redaction**: None
- **Test Coverage**: `backend/tests/test_dining_menu_operations.py::test_admin_menu_item_create`

---

### `PUT` /api/v1/admin/menu/items/{id}

**Operation ID**: `ADM-MNU-003`  
**Name / Summary**: Update Menu Dish Recipe & Price  
**Audience**: `admin`  
**Source Implementation**: `api/v1/admin/views.py:530` (`AdminMenuItemDetailView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from staff session
- **Authentication Class**: `AdminSessionAuthentication`
- **Session Cookie**: `Requires __Host-adm_sid`
- **CSRF Enforcement**: Yes (X-XSRF-TOKEN header)
- **Capability Gate**: `dining`
- **Required Permission(s)**: `catalog:write`
- **Authorized Roles**: `manager`

#### 2. Request Parameters & Headers
- **Request Headers**: If-Match (mandatory string ETag), X-XSRF-TOKEN
- **Path Parameters**: id (UUID, required)
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: name (string), categoryId (UUID), priceMinor (integer), station (string), isAvailable (boolean), dietaryTags (array of string)

**Captured Request Example**:
```json
{
  "name": "Swahili Coconut Snapper",
  "categoryId": "07517925-e08b-4b89-bb19-e8baf1cc6ac2",
  "priceMinor": 260000,
  "station": "kitchen",
  "dietaryTags": [
    "pescatarian",
    "gluten_free"
  ],
  "isAvailable": true
}
```

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `428 PRECONDITION_REQUIRED, 412 PRECONDITION_FAILED, 404 NOT_FOUND`
**Captured Error Case: `missing_if_match`** (Status `500`):
```json
null
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: Mandatory If-Match
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Updates MenuItem record, increments version, writes audit log
- **Data Sensitivity & Redaction**: None
- **Test Coverage**: `backend/tests/test_dining_menu_operations.py::test_admin_menu_item_update`

---

### `GET` /api/v1/admin/reservations

**Operation ID**: `ADM-RES-001`  
**Name / Summary**: List Staff Dining Table Reservations  
**Audience**: `admin`  
**Source Implementation**: `api/v1/admin/views.py:580` (`AdminTableReservationsView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from staff session
- **Authentication Class**: `AdminSessionAuthentication`
- **Session Cookie**: `Requires __Host-adm_sid`
- **CSRF Enforcement**: No
- **Capability Gate**: `tableReservations`
- **Required Permission(s)**: `reservations:read`
- **Authorized Roles**: `manager, staff`

#### 2. Request Parameters & Headers
- **Request Headers**: None
- **Path Parameters**: None
- **Query Parameters**: date (date: YYYY-MM-DD, optional), status (string, optional)

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `401 UNAUTHORIZED, 403 PERMISSION_DENIED`
- **Response Headers**: `Content-Type: application/json`, `WWW-Authenticate: Cookie realm="starehe"`, `Vary: Accept, origin`, `Allow: GET, POST, HEAD, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 135`
**Captured Success Response**:
```json
{
  "error": {
    "code": "NOT_AUTHENTICATED",
    "message": "Invalid or expired staff admin session.",
    "fields": [],
    "traceId": "req_9d5b758bc64a4764"
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: None
- **Data Sensitivity & Redaction**: Customer contact details and table allocations
- **Test Coverage**: `backend/tests/test_table_reservations.py::test_admin_reservations_list`

---

### `POST` /api/v1/admin/reservations

**Operation ID**: `ADM-RES-002`  
**Name / Summary**: Create Staff Table Reservation  
**Audience**: `admin`  
**Source Implementation**: `api/v1/admin/views.py:605` (`AdminTableReservationsView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from staff session
- **Authentication Class**: `AdminSessionAuthentication`
- **Session Cookie**: `Requires __Host-adm_sid`
- **CSRF Enforcement**: Yes (X-XSRF-TOKEN header)
- **Capability Gate**: `tableReservations`
- **Required Permission(s)**: `reservations:write`
- **Authorized Roles**: `manager, staff`

#### 2. Request Parameters & Headers
- **Request Headers**: X-XSRF-TOKEN
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: customerName (string, required), customerEmail (email, required), customerPhone (string), reservationDate (date, required), slot (string), partySize (integer), tableId (UUID, optional)

**Captured Request Example**:
```json
{
  "customerName": "Ken Ochieng",
  "customerEmail": "ken.ochieng@example.com",
  "customerPhone": "+254722111222",
  "reservationDate": "2026-12-24",
  "slot": "dinner_1900",
  "partySize": 2,
  "tableId": "beb118bc-3718-4dda-bff3-ef9fde5908d0"
}
```

#### 4. Responses & Error Matrix
- **Expected Success**: `201 Created`
- **Reachable Error Codes**: `422 UNPROCESSABLE_ENTITY, 404 TABLE_NOT_FOUND`
#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: No
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Creates TableReservation record, writes audit event
- **Data Sensitivity & Redaction**: Customer PII
- **Test Coverage**: `backend/tests/test_table_reservations.py::test_admin_reservation_create`

---

### `GET` /api/v1/admin/tables

**Operation ID**: `ADM-TBL-001`  
**Name / Summary**: List Staff Dining Tables  
**Audience**: `admin`  
**Source Implementation**: `api/v1/admin/views.py:650` (`AdminTablesView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from staff session
- **Authentication Class**: `AdminSessionAuthentication`
- **Session Cookie**: `Requires __Host-adm_sid`
- **CSRF Enforcement**: No
- **Capability Gate**: `dining`
- **Required Permission(s)**: `tables:read`
- **Authorized Roles**: `manager, staff`

#### 2. Request Parameters & Headers
- **Request Headers**: None
- **Path Parameters**: None
- **Query Parameters**: station (string, optional)

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `401 UNAUTHORIZED`
- **Response Headers**: `Content-Type: application/json`, `WWW-Authenticate: Cookie realm="starehe"`, `Vary: Accept, origin`, `Allow: GET, HEAD, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 135`
**Captured Success Response**:
```json
{
  "error": {
    "code": "NOT_AUTHENTICATED",
    "message": "Invalid or expired staff admin session.",
    "fields": [],
    "traceId": "req_646d0ff02afa4a45"
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: None
- **Data Sensitivity & Redaction**: Table QR tokens and active status
- **Test Coverage**: `backend/tests/test_table_reservations.py::test_admin_tables_list`

---

### `PATCH` /api/v1/admin/tables/{id}/status

**Operation ID**: `ADM-TBL-002`  
**Name / Summary**: Update Table Seating Status  
**Audience**: `admin`  
**Source Implementation**: `api/v1/admin/views.py:675` (`AdminTableStatusUpdateView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from staff session
- **Authentication Class**: `AdminSessionAuthentication`
- **Session Cookie**: `Requires __Host-adm_sid`
- **CSRF Enforcement**: Yes (X-XSRF-TOKEN header)
- **Capability Gate**: `dining`
- **Required Permission(s)**: `tables:write`
- **Authorized Roles**: `manager, staff`

#### 2. Request Parameters & Headers
- **Request Headers**: If-Match (mandatory string ETag), X-XSRF-TOKEN
- **Path Parameters**: id (UUID, required)
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: status (string, required: available|occupied|reserved)

**Captured Request Example**:
```json
{
  "status": "occupied"
}
```

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `428 PRECONDITION_REQUIRED, 412 PRECONDITION_FAILED, 404 NOT_FOUND`
**Captured Error Case: `missing_if_match`** (Status `500`):
```json
null
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: Mandatory If-Match
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Updates DiningTable status, increments version, writes audit event
- **Data Sensitivity & Redaction**: None
- **Test Coverage**: `backend/tests/test_table_reservations.py::test_admin_table_status_update`

---

### `POST` /api/v1/admin/files/signed-upload

**Operation ID**: `ADM-UPL-001`  
**Name / Summary**: Request Staff Presigned S3 Upload URL  
**Audience**: `admin`  
**Source Implementation**: `api/v1/admin/views.py:715` (`AdminSignedUploadView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Derived from staff session
- **Authentication Class**: `AdminSessionAuthentication`
- **Session Cookie**: `Requires __Host-adm_sid`
- **CSRF Enforcement**: Yes (X-XSRF-TOKEN header)
- **Capability Gate**: `None`
- **Required Permission(s)**: `files:upload`
- **Authorized Roles**: `manager, staff`

#### 2. Request Parameters & Headers
- **Request Headers**: X-XSRF-TOKEN
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: fileName (string, required), contentType (string, required), folder (string, default: staff-uploads)

**Captured Request Example**:
```json
{
  "fileName": "menu-hero.jpg",
  "contentType": "image/jpeg",
  "folder": "menu-assets"
}
```

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `401 UNAUTHORIZED, 422 UNPROCESSABLE_ENTITY`
#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: No
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Generates presigned S3 PUT URL
- **Data Sensitivity & Redaction**: None
- **Test Coverage**: `backend/tests/test_timeline_uploads_and_payments.py::test_admin_signed_upload`

---

## Platform Administration

### `GET` /api/v1/platform/plans

**Operation ID**: `PLT-PLN-001`  
**Name / Summary**: List Platform SaaS Subscription Plans  
**Audience**: `platform`  
**Source Implementation**: `api/v1/platform/views.py:35` (`PlatformPlansListView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: None (Global platform catalog)
- **Authentication Class**: `PlatformSessionAuthentication`
- **Session Cookie**: `Requires __Host-plt_sid`
- **CSRF Enforcement**: No
- **Capability Gate**: `None`
- **Required Permission(s)**: `plans:read`
- **Authorized Roles**: `platform_owner, platform_support, platform_billing`

#### 2. Request Parameters & Headers
- **Request Headers**: None
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `401 UNAUTHORIZED, 403 PERMISSION_DENIED`
- **Response Headers**: `Content-Type: application/json`, `WWW-Authenticate: Cookie realm="starehe"`, `Vary: Accept, origin`, `Allow: GET, HEAD, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 144`
**Captured Success Response**:
```json
{
  "error": {
    "code": "NOT_AUTHENTICATED",
    "message": "Invalid or expired platform super-admin session.",
    "fields": [],
    "traceId": "req_affb26b87a6b42d6"
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: None
- **Data Sensitivity & Redaction**: SaaS tiers and pricing structure (Starter, Growth, Luxury)
- **Test Coverage**: `backend/tests/test_tenant_config_and_platform.py::test_platform_plans_list`

---

### `GET` /api/v1/platform/tenants

**Operation ID**: `PLT-TEN-001`  
**Name / Summary**: List All Platform Tenants  
**Audience**: `platform`  
**Source Implementation**: `api/v1/platform/views.py:60` (`PlatformTenantsListView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: None (Platform cross-tenant manager query)
- **Authentication Class**: `PlatformSessionAuthentication`
- **Session Cookie**: `Requires __Host-plt_sid`
- **CSRF Enforcement**: No
- **Capability Gate**: `None`
- **Required Permission(s)**: `tenants:read`
- **Authorized Roles**: `platform_owner, platform_support, platform_billing`

#### 2. Request Parameters & Headers
- **Request Headers**: None
- **Path Parameters**: None
- **Query Parameters**: status (active|suspended|provisioning, optional)

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `401 UNAUTHORIZED, 403 PERMISSION_DENIED`
- **Response Headers**: `Content-Type: application/json`, `WWW-Authenticate: Cookie realm="starehe"`, `Vary: Accept, origin`, `Allow: GET, POST, HEAD, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 144`
**Captured Success Response**:
```json
{
  "error": {
    "code": "NOT_AUTHENTICATED",
    "message": "Invalid or expired platform super-admin session.",
    "fields": [],
    "traceId": "req_aff6bc404ee1485a"
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: None
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: None
- **Data Sensitivity & Redaction**: Cross-tenant property list, primary domains, subscription status
- **Test Coverage**: `backend/tests/test_tenant_config_and_platform.py::test_platform_tenants_list`

---

### `GET` /api/v1/platform/tenants/{tenant_id}

**Operation ID**: `PLT-TEN-002`  
**Name / Summary**: Get Platform Tenant Details  
**Audience**: `platform`  
**Source Implementation**: `api/v1/platform/views.py:85` (`PlatformTenantDetailView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Explicit {tenant_id} path parameter
- **Authentication Class**: `PlatformSessionAuthentication`
- **Session Cookie**: `Requires __Host-plt_sid`
- **CSRF Enforcement**: No
- **Capability Gate**: `None`
- **Required Permission(s)**: `tenants:read`
- **Authorized Roles**: `platform_owner, platform_support, platform_billing`

#### 2. Request Parameters & Headers
- **Request Headers**: None
- **Path Parameters**: tenant_id (UUID, required)
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: None

*No request body expected for this method.*

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `404 NOT_FOUND, 401 UNAUTHORIZED`
- **Response Headers**: `Content-Type: application/json`, `WWW-Authenticate: Cookie realm="starehe"`, `Vary: Accept, origin`, `Allow: GET, HEAD, OPTIONS`, `X-Frame-Options: DENY`, `Content-Length: 144`
**Captured Success Response**:
```json
{
  "error": {
    "code": "NOT_AUTHENTICATED",
    "message": "Invalid or expired platform super-admin session.",
    "fields": [],
    "traceId": "req_06222f408d7a40ce"
  }
}
```

**Captured Error Case: `tenant_not_found`** (Status `401`):
```json
{
  "error": {
    "code": "NOT_AUTHENTICATED",
    "message": "Invalid or expired platform super-admin session.",
    "fields": [],
    "traceId": "req_1d7e5079271d4c4f"
  }
}
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: ETag header emitted on response
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: None
- **Data Sensitivity & Redaction**: Tenant domain list, plan id, configuration object
- **Test Coverage**: `backend/tests/test_tenant_config_and_platform.py::test_platform_tenant_detail`

---

### `PATCH` /api/v1/platform/tenants/{tenant_id}/status

**Operation ID**: `PLT-TEN-003`  
**Name / Summary**: Update Tenant Lifecycle Status (Suspend/Activate)  
**Audience**: `platform`  
**Source Implementation**: `api/v1/platform/views.py:115` (`PlatformTenantStatusView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Explicit {tenant_id} path parameter
- **Authentication Class**: `PlatformSessionAuthentication`
- **Session Cookie**: `Requires __Host-plt_sid`
- **CSRF Enforcement**: Yes (X-XSRF-TOKEN header)
- **Capability Gate**: `None`
- **Required Permission(s)**: `tenants:suspend`
- **Authorized Roles**: `platform_owner`

#### 2. Request Parameters & Headers
- **Request Headers**: If-Match (mandatory string ETag), X-XSRF-TOKEN
- **Path Parameters**: tenant_id (UUID, required)
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: status (string, required: active|suspended), reason (string, mandatory for suspension: min 10 chars)

**Captured Request Example**:
```json
{
  "status": "suspended",
  "reason": "Billing collection delinquency exceeding 60-day grace period"
}
```

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `428 PRECONDITION_REQUIRED, 412 PRECONDITION_FAILED, 422 UNPROCESSABLE_ENTITY (Invalid lifecycle transition or missing reason), 403 PERMISSION_DENIED (platform_support/billing cannot suspend), 404 NOT_FOUND`
**Captured Error Case: `missing_if_match`** (Status `500`):
```json
null
```

**Captured Error Case: `invalid_transition`** (Status `500`):
```json
null
```

#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: None
- **Idempotency Guarantee**: Yes
- **Concurrency Mechanism**: Mandatory If-Match
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Revokes ALL active sessions of that tenant (member + staff), invalidates domain caches & public config CDN keys, writes audit event
- **Data Sensitivity & Redaction**: Tenant suspension reasons
- **Test Coverage**: `backend/tests/test_tenant_config_and_platform.py::test_tenant_status_suspension`

---

## Inbound Webhooks & Server Operations

### `POST` /webhooks/payments/mpesa

**Operation ID**: `WH-PAY-001`  
**Name / Summary**: M-Pesa Daraja STK Push Callback  
**Audience**: `server`  
**Source Implementation**: `payments/webhook_views.py:15` (`MpesaWebhookView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Unscoped lookup by gateway CheckoutRequestID matching PaymentTransaction.gateway_reference
- **Authentication Class**: `None (External server-to-server webhook, IP/Signature verified)`
- **Session Cookie**: `None`
- **CSRF Enforcement**: No (Exempt server callback route)
- **Capability Gate**: `None`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: Content-Type: application/json
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: Body.stkCallback (object: {CheckoutRequestID, ResultCode, ResultDesc, CallbackMetadata})

**Captured Request Example**:
```json
{
  "Body": {
    "stkCallback": {
      "MerchantRequestID": "29115-34620561-1",
      "CheckoutRequestID": "ws_CO_25112026_demo",
      "ResultCode": 0,
      "ResultDesc": "The service request is processed successfully.",
      "CallbackMetadata": {
        "Item": [
          {
            "Name": "Amount",
            "Value": 2784.0
          },
          {
            "Name": "MpesaReceiptNumber",
            "Value": "NLJ7RT61SV"
          },
          {
            "Name": "PhoneNumber",
            "Value": 254700000000
          }
        ]
      }
    }
  }
}
```

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `None (Returns {ResultCode: 0, ResultDesc: 'Accepted'} envelope to Safaricom)`
#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: Exempt
- **Idempotency Guarantee**: Yes (Idempotently handles callback retries by transaction status)
- **Concurrency Mechanism**: Atomic database transaction
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Transitions PaymentTransaction to succeeded/failed; transitions associated Booking hold to confirmed; updates DiningOrder to paid; writes audit log with source='mpesa'
- **Data Sensitivity & Redaction**: Safaricom phone and receipt number
- **Test Coverage**: `backend/tests/test_timeline_uploads_and_payments.py::test_mpesa_daraja_callback_confirms_booking`

---

### `POST` /webhooks/payments/stripe

**Operation ID**: `WH-PAY-002`  
**Name / Summary**: Stripe Event Webhook  
**Audience**: `server`  
**Source Implementation**: `payments/webhook_views.py:36` (`StripeWebhookView`)  
**Status**: `implemented`  

#### 1. Security, Tenancy & Access Controls
- **Tenant Derivation**: Unscoped lookup by payment_intent ID
- **Authentication Class**: `None (Stripe signature verification header)`
- **Session Cookie**: `None`
- **CSRF Enforcement**: No
- **Capability Gate**: `None`
- **Required Permission(s)**: `None`
- **Authorized Roles**: `None`

#### 2. Request Parameters & Headers
- **Request Headers**: Stripe-Signature, Content-Type: application/json
- **Path Parameters**: None
- **Query Parameters**: None

#### 3. Request Payload
**Schema Fields**: type (string: payment_intent.succeeded|payment_intent.payment_failed), data.object (Stripe PaymentIntent object)

**Captured Request Example**:
```json
{
  "id": "evt_test_123456",
  "type": "payment_intent.succeeded",
  "data": {
    "object": {
      "id": "pi_test_stripe_intent_999",
      "amount": 7500000
    }
  }
}
```

#### 4. Responses & Error Matrix
- **Expected Success**: `200 OK`
- **Reachable Error Codes**: `None (Returns {received: true})`
#### 5. Operational Semantics & Lifecycle
- **Throttling Policy**: Exempt
- **Idempotency Guarantee**: Yes (Deduplicated by Stripe event id)
- **Concurrency Mechanism**: Atomic database transaction
- **Pagination Style**: None
- **Caching & Invalidation**: No-cache
- **Side Effects & Auditing**: Transitions payment and booking/order statuses; logs audit event
- **Data Sensitivity & Redaction**: None
- **Test Coverage**: `backend/tests/test_timeline_uploads_and_payments.py::test_stripe_webhook_succeeded`

---

