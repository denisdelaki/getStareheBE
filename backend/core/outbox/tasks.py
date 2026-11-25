"""Celery tasks for asynchronous transactional outbox message dispatching."""

import logging
from datetime import UTC, datetime

from celery import shared_task
from django.db import transaction

from core.outbox.models import OutboxMessage
from core.outbox.services import get_handlers_for_event

logger = logging.getLogger("starehe.outbox")
MAX_RETRIES = 5


@shared_task(name="core.outbox.publish_pending_messages")
def publish_pending_outbox_messages(batch_size: int = 50) -> int:
    """
    Polls pending outbox messages, invokes registered event handlers,
    and transitions messages to published or failed status.
    """
    pending_messages = list(
        OutboxMessage.objects.filter(status="pending").order_by("created_at")[:batch_size]
    )

    published_count = 0
    for message in pending_messages:
        handlers = get_handlers_for_event(message.event_type)
        tenant_str = str(message.tenant_id) if message.tenant_id else None

        try:
            with transaction.atomic():
                for handler in handlers:
                    handler(message.event_type, message.payload, tenant_str)

                message.status = "published"
                message.published_at = datetime.now(UTC)
                message.save(update_fields=["status", "published_at"])
                published_count += 1
        except Exception as exc:
            logger.error("Failed to publish outbox message %s: %s", message.id, exc, exc_info=True)
            message.retry_count += 1
            message.error_message = str(exc)
            if message.retry_count >= MAX_RETRIES:
                message.status = "failed"
            message.save(update_fields=["retry_count", "error_message", "status"])

    return published_count
