"""Tenants, Domains, Configurations, Plans, and Subscriptions models."""

import uuid
from typing import Any

from django.db import models

from core.concurrency.optimistic import ConcurrentUpdateMixin
from tenants.validators import validate_tenant_config_payload


class Tenant(ConcurrentUpdateMixin):
    """Core tenant organization model (Hotel or Dining-only property)."""

    BUSINESS_TYPE_CHOICES = [
        ("hotel", "Hotel / Resort / Safari Lodge"),
        ("dining_only", "Restaurant / Bar / Cafe / Fine Dining"),
    ]

    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("provisioning", "Provisioning"),
        ("onboarding", "Onboarding"),
        ("active", "Active"),
        ("suspended", "Suspended"),
        ("past_due", "Past Due"),
        ("cancelled", "Cancelled"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    slug = models.SlugField(max_length=63, unique=True, editable=False, db_index=True)
    name = models.CharField(max_length=255)
    business_type = models.CharField(max_length=32, choices=BUSINESS_TYPE_CHOICES)
    status = models.CharField(
        max_length=32, choices=STATUS_CHOICES, default="active", db_index=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "tenants_tenant"
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.slug}) [{self.status}]"

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.pk and not self._state.adding:
            original = Tenant.objects.filter(pk=self.pk).values("slug").first()
            if original and original["slug"] != self.slug:
                raise ValueError("Tenant slug is immutable and cannot be modified.")
        super().save(*args, **kwargs)


class Domain(models.Model):
    """Domain registry mapping incoming Host headers to tenant organizations."""

    KIND_CHOICES = [
        ("platform_subdomain", "Platform Subdomain (*.getstarehe.com)"),
        ("custom", "Custom Custom Domain"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="domains")
    host = models.CharField(max_length=255, unique=True, db_index=True)
    kind = models.CharField(max_length=32, choices=KIND_CHOICES, default="platform_subdomain")
    is_verified = models.BooleanField(default=True)
    is_primary = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "tenants_domain"
        ordering = ["-is_primary", "host"]

    def __str__(self) -> str:
        return f"{self.host} -> {self.tenant.slug}"


class TenantConfig(models.Model):
    """Tenant JSON configuration containing branding, capabilities, and fulfillment."""

    tenant = models.OneToOneField(
        Tenant, on_delete=models.CASCADE, related_name="config", primary_key=True
    )
    config = models.JSONField(default=dict)
    version = models.PositiveIntegerField(default=1)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "tenants_tenant_config"

    def clean(self) -> None:
        super().clean()
        validate_tenant_config_payload(self.tenant.business_type, self.config)

    def save(self, *args: Any, **kwargs: Any) -> None:
        self.clean()
        # Record history snapshot
        super().save(*args, **kwargs)
        TenantConfigHistory.objects.create(
            tenant=self.tenant,
            config=self.config,
            version=self.version,
        )


class TenantConfigHistory(models.Model):
    """Immutable audit history of tenant configuration updates."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="config_history")
    config = models.JSONField()
    version = models.PositiveIntegerField()
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "tenants_tenant_config_history"
        ordering = ["-recorded_at"]


class Plan(models.Model):
    """Platform subscription tiers catalog."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=64)
    slug = models.SlugField(max_length=64, unique=True)
    monthly_price_minor = models.PositiveIntegerField()
    currency = models.CharField(max_length=3, default="KES")
    max_rooms = models.IntegerField(null=True, blank=True)
    features = models.JSONField(default=list)

    class Meta:
        db_table = "tenants_plan"

    def __str__(self) -> str:
        return f"{self.name} ({self.currency} {self.monthly_price_minor / 100:,.0f}/mo)"


class Subscription(models.Model):
    """Tenant subscription contract."""

    STATUS_CHOICES = [
        ("active", "Active"),
        ("trial", "Trial"),
        ("past_due", "Past Due"),
        ("cancelled", "Cancelled"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.OneToOneField(Tenant, on_delete=models.CASCADE, related_name="subscription")
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name="subscriptions")
    status = models.CharField(max_length=32, choices=STATUS_CHOICES, default="active")
    current_period_end = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "tenants_subscription"
