"""Base64-encoded cursor pagination without exposing sequential database identifiers."""

from typing import Any

from rest_framework.pagination import CursorPagination
from rest_framework.response import Response


class Base64CursorPagination(CursorPagination):
    """
    Opaque cursor pagination aligned with getStarehe API inventory:
    - Default page size: 20, Max page size: 100.
    - Cursor parameter: 'cursor', Limit parameter: 'limit'.
    - Default ordering: '-created_at'.
    - Output format: { "items": [...], "nextCursor": "...", "hasMore": bool }
    """

    page_size = 20
    page_size_query_param = "limit"
    max_page_size = 100
    cursor_query_param = "cursor"
    ordering = "-created_at"

    def get_paginated_response(self, data: Any) -> Response:
        next_cursor = None
        if getattr(self, "has_next", False):
            next_link = self.get_next_link()
            if next_link:
                from urllib.parse import parse_qs, urlparse

                parsed = urlparse(next_link)
                cursor_param = parse_qs(parsed.query).get(self.cursor_query_param)
                if cursor_param:
                    next_cursor = cursor_param[0]

        return Response(
            {
                "items": data,
                "nextCursor": next_cursor,
                "hasMore": next_cursor is not None,
            }
        )
