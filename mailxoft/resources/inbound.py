from __future__ import annotations

from typing import Any, Iterator, Mapping, Optional

from .._http import HttpClient
from ..types import (
    Deleted,
    InboundAddress,
    InboundAddressPage,
    InboundEmail,
    InboundEmailPage,
    InboundEmailSummary,
    MarkedInboundEmailRead,
)
from ._base import delete, item_path, merge, paginate

Params = Optional[Mapping[str, Any]]


class InboundAddresses:
    """/v1/inbound/addresses"""

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(self, params: Params = None, **fields: Any) -> InboundAddressPage:
        return self._http.request("GET", "/inbound/addresses", query=merge(params, fields))

    def list_all(self, params: Params = None, **fields: Any) -> Iterator[InboundAddress]:
        return paginate(self.list, merge(params, fields))

    def create(self, params: Params = None, **fields: Any) -> InboundAddress:
        """Fields: address, and optionally description, forward_to, enabled."""
        return self._http.request("POST", "/inbound/addresses", body=merge(params, fields))

    def get(self, address_id: str) -> InboundAddress:
        return self._http.request("GET", item_path("inbound/addresses", address_id))

    def update(self, address_id: str, params: Params = None, **fields: Any) -> InboundAddress:
        """forward_to=None turns forwarding off."""
        return self._http.request("PATCH", item_path("inbound/addresses", address_id), body=merge(params, fields))

    def delete(self, address_id: str) -> Deleted:
        return delete(self._http, item_path("inbound/addresses", address_id), address_id)


class InboundEmails:
    """/v1/inbound/emails"""

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(self, params: Params = None, **fields: Any) -> InboundEmailPage:
        """Filters: limit, cursor, address_id, unread (True: only unread), q."""
        return self._http.request("GET", "/inbound/emails", query=merge(params, fields))

    def list_all(self, params: Params = None, **fields: Any) -> Iterator[InboundEmailSummary]:
        return paginate(self.list, merge(params, fields))

    def get(self, email_id: str) -> InboundEmail:
        """With signed download links (valid for one hour). Does not mark it read."""
        return self._http.request("GET", item_path("inbound/emails", email_id))

    def mark_read(self, email_id: str) -> MarkedInboundEmailRead:
        return self._http.request("POST", item_path("inbound/emails", email_id, "/read"), safe_to_retry=True)


class Inbound:
    """Receiving email. Needs a full access key."""

    def __init__(self, http: HttpClient) -> None:
        self.addresses = InboundAddresses(http)
        self.emails = InboundEmails(http)
