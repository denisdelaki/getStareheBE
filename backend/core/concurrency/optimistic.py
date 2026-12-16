"""Optimistic concurrency control with ETag / If-Match and body version checks."""

import logging
from typing import Any

from django.db import models
from django.http import HttpRequest, HttpResponse
from rest_framework.request import Request

from core.errors.catalog import PreconditionFailedError, PreconditionRequiredError

logger = logging.getLogger("starehe.concurrency")


class ConcurrentUpdateMixin(models.Model):
    """
    Abstract model mixin adding monotonic optimistic concurrency control:
    - Incremented atomically on every modification.
    - Used to generate ETags and validate If-Match preconditions.
    """

    version = models.PositiveIntegerField(default=1, db_index=True)

    class Meta:
        abstract = True

    def get_etag(self) -> str:
        """Returns RFC 9110 compliant entity tag."""
        return f'"{self.version}"'


def check_optimistic_concurrency(
    instance: ConcurrentUpdateMixin,
    request: HttpRequest | Request,
) -> None:
    """
    Standardized optimistic concurrency validation via RFC 9110 If-Match and ETag:
    1. If-Match header is mandatory on mutating conditional updates (RFC 6585).
       Missing If-Match -> 428 PRECONDITION_REQUIRED.
    2. If-Match mismatch against instance.version -> 412 PRECONDITION_FAILED.
    """
    check_if_match(instance, request.META.get("HTTP_IF_MATCH"), allow_wildcard=True)


def check_if_match(
    instance: ConcurrentUpdateMixin, if_match: str | None, *, allow_wildcard: bool = False
) -> None:
    if not if_match:
        raise PreconditionRequiredError(
            detail="If-Match request header with entity tag is required for conditional update."
        )

    cleaned_etag = if_match.strip().lstrip("W/").strip('"')
    if not (allow_wildcard and cleaned_etag == "*") and cleaned_etag != str(instance.version):
        raise PreconditionFailedError(
            detail=(
                f"Precondition failed: Resource has been modified "
                f"(current version: {instance.version}, provided ETag: {cleaned_etag})."
            )
        )


def add_etag_header(response: HttpResponse | Any, instance: ConcurrentUpdateMixin) -> None:
    """Attaches RFC 9110 ETag header to outgoing HTTP response."""
    response["ETag"] = instance.get_etag()
