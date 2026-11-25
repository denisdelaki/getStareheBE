"""Transactional outbox model for reliable domain event publishing across process boundaries."""

import uuid

from django.db import models


class OutboxMessage(models.Model):
    """
    Guarantees at-least-once domain event publishing via Transactional Outbox pattern:
    - Inserted in the same database transaction as business domain mutations.
    - Polled or triggered asynchronously by Celery workers to dispatch to broker/webhooks.
    """

    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("published", "Published"),
        ("failed", "Failed"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant_id = models.UUIDField(null=True, blank=True, db_index=True)
    event_type = models.CharField(max_length=128, db_index=True)
    payload = models.JSONField(default=dict)
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default="pending", db_index=True
    )
    retry_count = models.PositiveIntegerField(default=0)
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "core_outbox_messages"
        indexes = [
            models.Index(fields=["status", "created_at"]),
            models.Index(fields=["tenant_id", "status"]),
        ]
        ordering = ["created_at"]

    def __str__(self) -> str:
        return f"OutboxMessage {self.id} [{self.event_type}] ({self.status})"
