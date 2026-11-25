"""Structured JSON logging formatter with context awareness."""

import json
import logging
from datetime import UTC, datetime

from core.tenancy.context import get_active_tenant_id, get_active_trace_id, get_active_user_context

SENSITIVE_KEYS = {
    "password",
    "secret",
    "token",
    "authorization",
    "credit_card",
    "pan",
    "cvv",
    "api_key",
    "cookie",
    "set-cookie",
    "passkey",
}


class StructuredJsonFormatter(logging.Formatter):
    """Formats log records as structured single-line JSON without PII."""

    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "trace_id": get_active_trace_id() or getattr(record, "trace_id", None),
            "tenant_id": get_active_tenant_id() or getattr(record, "tenant_id", None),
        }

        user_ctx = get_active_user_context()
        if user_ctx:
            log_entry["user_id"] = user_ctx.get("user_id")
            log_entry["audience"] = user_ctx.get("audience")

        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)

        # Sanitize any extra fields
        if hasattr(record, "extra") and isinstance(record.extra, dict):
            for k, v in record.extra.items():
                if k.lower() not in SENSITIVE_KEYS:
                    log_entry[k] = v

        return json.dumps(log_entry, default=str)
