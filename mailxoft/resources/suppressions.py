from __future__ import annotations

from typing import Any, Iterator, Mapping, Optional

from .._http import HttpClient
from ..types import AddSuppressionsResponse, Deleted, Suppression, SuppressionPage
from ._base import delete, item_path, merge, paginate

Params = Optional[Mapping[str, Any]]


class Suppressions:
    """/v1/suppressions: addresses the workspace never sends to. Needs a full access key."""

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(self, params: Params = None, **fields: Any) -> SuppressionPage:
        """Filters: limit, cursor, reason, q."""
        return self._http.request("GET", "/suppressions", query=merge(params, fields))

    def list_all(self, params: Params = None, **fields: Any) -> Iterator[Suppression]:
        return paginate(self.list, merge(params, fields))

    def add(self, params: Params = None, **fields: Any) -> AddSuppressionsResponse:
        """Up to 500 emails, reason "manual". Adding one twice changes nothing, so it is safe to retry."""
        return self._http.request("POST", "/suppressions", body=merge(params, fields), safe_to_retry=True)

    def get(self, id_or_email: str) -> Suppression:
        """By ID or email. not_found means the address is not suppressed."""
        return self._http.request("GET", item_path("suppressions", id_or_email))

    def remove(self, id_or_email: str) -> Deleted:
        """By ID or email: emails can go to it again."""
        return delete(self._http, item_path("suppressions", id_or_email), id_or_email)
