"""Platform administration control plane views (PLT-TEN-001..003, PLT-PLN-001)."""

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.v1.platform.serializers import (
    PlatformPlanSerializer,
    PlatformTenantDetailSerializer,
    PlatformTenantItemSerializer,
    PlatformTenantStatusUpdateRequestSerializer,
    PlatformTenantStatusUpdateResponseSerializer,
)
from core.concurrency.optimistic import check_optimistic_concurrency
from core.errors.catalog import NotFoundError
from core.pagination.cursor import Base64CursorPagination
from core.permissions.classes import HasPermission, IsAudience
from core.security.step_up import verify_step_up_authorization
from identity.authentication import PlatformSessionAuthentication
from identity.services import revoke_all_tenant_sessions
from tenants.selectors import (
    get_platform_tenant_by_id,
    list_platform_plans_queryset,
    list_platform_tenants_queryset,
)
from tenants.services import update_tenant_status


class PlatformTenantsListView(APIView):
    """PLT-TEN-001: List managed tenants with filtering and cursor pagination."""

    authentication_classes = [PlatformSessionAuthentication]
    permission_classes = [IsAuthenticated, IsAudience("platform"), HasPermission("tenants:read")]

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
