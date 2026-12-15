"""Platform administration control plane views (PLT-TEN-001..003, PLT-PLN-001)."""

from django.db import transaction
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.v1.platform.serializers import (
    PlatformAdminPasswordResetRequestSerializer,
    PlatformPlanSerializer,
    PlatformTenantCapabilitiesResponseSerializer,
    PlatformTenantCapabilitiesSerializer,
    PlatformTenantCreateRequestSerializer,
    PlatformTenantDetailSerializer,
    PlatformTenantItemSerializer,
    PlatformTenantStatusUpdateRequestSerializer,
    PlatformTenantStatusUpdateResponseSerializer,
    TemporaryCredentialsSerializer,
)
from core.concurrency.optimistic import check_optimistic_concurrency
from core.errors.catalog import NotFoundError
from core.pagination.cursor import Base64CursorPagination
from core.permissions.classes import HasPermission, IsAudience
from core.security.step_up import verify_step_up_authorization
from identity.authentication import PlatformSessionAuthentication
from identity.services import (
    provision_tenant_admin,
    reset_tenant_admin_password,
    revoke_all_tenant_sessions,
)
from tenants.selectors import (
    get_platform_tenant_by_id,
    list_platform_plans_queryset,
    list_platform_tenants_queryset,
)
from tenants.services import create_tenant, update_tenant_capabilities, update_tenant_status


class PlatformTenantsListView(APIView):
    """PLT-TEN-001 / PLT-TEN-006: List managed tenants or provision a new tenant."""

    authentication_classes = [PlatformSessionAuthentication]
    permission_classes = [IsAuthenticated, IsAudience("platform"), HasPermission("tenants:read")]

    def get_permissions(self) -> list[BasePermission]:
        if self.request.method == "POST":
            return [
                IsAuthenticated(),
                IsAudience("platform")(),
                HasPermission("tenants:write")(),
            ]
        return [
            IsAuthenticated(),
            IsAudience("platform")(),
            HasPermission("tenants:read")(),
        ]

    @extend_schema(
        summary="List Platform Tenants",
        responses={200: PlatformTenantItemSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        query = request.query_params.get("q") or request.query_params.get("query")
        status_filter = request.query_params.get("status")

        qs = list_platform_tenants_queryset(query=query, status_filter=status_filter)
        paginator = Base64CursorPagination()
        page = paginator.paginate_queryset(qs, request, view=self)

        if page is None:
            serializer = PlatformTenantItemSerializer(qs, many=True)
            return Response({"items": serializer.data, "nextCursor": None, "hasMore": False})

        serializer = PlatformTenantItemSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    @extend_schema(
        summary="Create Platform Tenant",
        request=PlatformTenantCreateRequestSerializer,
        responses={201: PlatformTenantItemSerializer, 400: dict, 409: dict},
    )
    def post(self, request: Request) -> Response:
        serializer = PlatformTenantCreateRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        user_id = str(request.user.id) if request.user else None
        owner_email = data.get("ownerEmail") or data.get("owner_email")

        with transaction.atomic():
            tenant, _audit_id = create_tenant(
                name=data["resolved_name"],
                subdomain=data.get("subdomain") or data.get("slug"),
                business_type=data.get("businessType") or data.get("business_type"),
                property_type=data.get("propertyType"),
                is_dining_only=data.get("isDiningOnly")
                if "isDiningOnly" in data
                else data.get("is_dining_only"),
                country=data.get("country", "KE"),
                rooms_count=data.get("roomsCount")
                if "roomsCount" in data
                else data.get("numberOfRooms", 0),
                plan_slug=data.get("planSlug") or data.get("plan"),
                features=data.get("capabilities") or data.get("features"),
                fulfillment=data.get("fulfillment"),
                owner_email=owner_email,
                branding=data.get("branding"),
                contact=data.get("contact"),
                tenant_status=data.get("status", "active"),
                user_id=user_id,
            )

            admin_user, temp_password, expires_at = provision_tenant_admin(
                tenant=tenant,
                email=owner_email,
                actor_user_id=user_id,
            )

        # Reload with related config, domains, and subscription for response serialization
        hydrated = get_platform_tenant_by_id(str(tenant.id)) or tenant
        out_serializer = PlatformTenantItemSerializer(hydrated)
        payload = dict(out_serializer.data)
        payload["adminCredentials"] = TemporaryCredentialsSerializer(
            {
                "userId": admin_user.id,
                "email": admin_user.email,
                "temporaryPassword": temp_password,
                "expiresAt": expires_at,
                "mustChangePassword": True,
            }
        ).data

        res = Response(payload, status=status.HTTP_201_CREATED)
        res["Location"] = f"/api/v1/platform/tenants/{tenant.id}"
        res["ETag"] = tenant.get_etag()
        return res


class PlatformTenantDetailView(APIView):
    """PLT-TEN-002: Fetch single tenant contract, domains, and status."""

    authentication_classes = [PlatformSessionAuthentication]
    permission_classes = [IsAuthenticated, IsAudience("platform"), HasPermission("tenants:read")]

    @extend_schema(
        summary="Get Platform Tenant Details",
        responses={200: PlatformTenantDetailSerializer, 404: dict},
    )
    def get(self, request: Request, tenant_id: str) -> Response:
        tenant = get_platform_tenant_by_id(tenant_id)
        if not tenant:
            raise NotFoundError(f"Tenant '{tenant_id}' not found.")

        serializer = PlatformTenantDetailSerializer(tenant)
        return Response(serializer.data, status=status.HTTP_200_OK)


class PlatformTenantCapabilitiesView(APIView):
    """Update a tenant's canonical capabilities with an audit reason."""

    authentication_classes = [PlatformSessionAuthentication]
    permission_classes = [IsAuthenticated, IsAudience("platform"), HasPermission("tenants:write")]

    @extend_schema(
        summary="Update tenant capabilities",
        request=PlatformTenantCapabilitiesSerializer,
        responses={200: PlatformTenantCapabilitiesResponseSerializer},
    )
    def patch(self, request: Request, tenant_id: str) -> Response:
        serializer = PlatformTenantCapabilitiesSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        capabilities = update_tenant_capabilities(
            tenant_id=str(tenant_id),
            capabilities=data["capabilities"],
            expected_capabilities=data["expectedCapabilities"],
            reason=data["reason"],
            user_id=str(request.user.id),
        )
        return Response({"capabilities": capabilities})


class PlatformTenantStatusView(APIView):
    """PLT-TEN-003: Update tenant lifecycle status (active, suspended) with audit reason."""

    authentication_classes = [PlatformSessionAuthentication]
    permission_classes = [IsAuthenticated, IsAudience("platform"), HasPermission("tenants:suspend")]

    @extend_schema(
        summary="Update Tenant Status",
        request=PlatformTenantStatusUpdateRequestSerializer,
        responses={200: PlatformTenantStatusUpdateResponseSerializer, 400: dict, 404: dict},
    )
    def patch(self, request: Request, tenant_id: str) -> Response:
        tenant = get_platform_tenant_by_id(tenant_id)
        if not tenant:
            raise NotFoundError(f"Tenant '{tenant_id}' not found.")

        # Concurrency verification: requires If-Match ETag
        check_optimistic_concurrency(tenant, request)

        # Step-up authorization hook
        verify_step_up_authorization(request, action="tenants:suspend")

        serializer = PlatformTenantStatusUpdateRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        new_status = serializer.validated_data["status"]
        reason = serializer.validated_data["reason"]
        user_id = str(request.user.id) if request.user else None

        updated_tenant, audit_event_id = update_tenant_status(
            tenant_id=tenant_id,
            new_status=new_status,
            reason=reason,
            user_id=user_id,
        )

        # Revoke all sessions of that tenant (member + admin)
        if new_status in ["suspended", "cancelled"]:
            revoke_all_tenant_sessions(updated_tenant.id)

        response_data = {
            "id": updated_tenant.id,
            "name": updated_tenant.name,
            "status": updated_tenant.status,
            "updated_at": updated_tenant.updated_at,
            "auditEventId": audit_event_id,
        }
        res_serializer = PlatformTenantStatusUpdateResponseSerializer(response_data)
        res = Response(res_serializer.data, status=status.HTTP_200_OK)
        res["ETag"] = updated_tenant.get_etag()
        return res


class PlatformTenantAdminResetPasswordView(APIView):
    """PLT-TEN-007: Platform superadmin resets a tenant's primary admin password."""

    authentication_classes = [PlatformSessionAuthentication]
    permission_classes = [IsAuthenticated, IsAudience("platform"), HasPermission("tenants:write")]

    @extend_schema(
        summary="Reset Tenant Admin Password",
        request=PlatformAdminPasswordResetRequestSerializer,
        responses={200: TemporaryCredentialsSerializer, 404: dict},
    )
    def post(self, request: Request, tenant_id: str) -> Response:
        tenant = get_platform_tenant_by_id(tenant_id)
        if not tenant:
            raise NotFoundError(f"Tenant '{tenant_id}' not found.")

        req_serializer = PlatformAdminPasswordResetRequestSerializer(data=request.data or {})
        req_serializer.is_valid(raise_exception=True)
        reason = req_serializer.validated_data.get("reason", "")

        user_id = str(request.user.id) if request.user else None
        admin_user, temp_password, expires_at = reset_tenant_admin_password(
            tenant=tenant,
            actor_user_id=user_id,
            reason=reason,
        )

        creds = TemporaryCredentialsSerializer(
            {
                "userId": admin_user.id,
                "email": admin_user.email,
                "temporaryPassword": temp_password,
                "expiresAt": expires_at,
                "mustChangePassword": True,
            }
        ).data
        return Response(
            {
                "tenantId": str(tenant.id),
                "tenantName": tenant.name,
                "adminCredentials": creds,
            },
            status=status.HTTP_200_OK,
        )


class PlatformPlansListView(APIView):
    """PLT-PLN-001: List platform subscription pricing plans catalog."""

    authentication_classes = [PlatformSessionAuthentication]
    permission_classes = [IsAuthenticated, IsAudience("platform"), HasPermission("plans:read")]

    @extend_schema(
        summary="List Platform Plans",
        responses={200: PlatformPlanSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        plans = list_platform_plans_queryset()
        serializer = PlatformPlanSerializer(plans, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
