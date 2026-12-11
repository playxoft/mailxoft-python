from __future__ import annotations

from typing import Any, Iterator, Mapping, Optional

from .._http import HttpClient
from ..types import BulkContactsResponse, Contact, ContactDetail, ContactPage, Deleted
from ._base import delete, item_path, merge, paginate

Params = Optional[Mapping[str, Any]]


class Contacts:
    """/v1/contacts. Contacts can be found by ID or email. Needs a full access key."""

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(self, params: Params = None, **fields: Any) -> ContactPage:
        """Filters: limit, cursor, audience_id, status ("all", "subscribed", "unsubscribed"), q."""
        return self._http.request("GET", "/contacts", query=merge(params, fields))

    def list_all(self, params: Params = None, **fields: Any) -> Iterator[Contact]:
        return paginate(self.list, merge(params, fields))

    def create(self, params: Params = None, **fields: Any) -> ContactDetail:
        """Creates the contact, or updates the one with the same email (names sent are filled
        in, fields are merged). The same call twice gives the same contact, so it is safe to retry."""
        return self._http.request("POST", "/contacts", body=merge(params, fields), safe_to_retry=True)

    def bulk(self, params: Params = None, **fields: Any) -> BulkContactsResponse:
        """Like create for up to 500 contacts: contacts, and optionally audience_id and on_duplicate."""
        return self._http.request("POST", "/contacts/bulk", body=merge(params, fields))

    def get(self, id_or_email: str) -> ContactDetail:
        """By ID (con_...) or email."""
        return self._http.request("GET", item_path("contacts", id_or_email))

    def update(self, id_or_email: str, params: Params = None, **fields: Any) -> ContactDetail:
        return self._http.request("PATCH", item_path("contacts", id_or_email), body=merge(params, fields))

    def delete(self, id_or_email: str) -> Deleted:
        return delete(self._http, item_path("contacts", id_or_email), id_or_email)

    def unsubscribe(self, id_or_email: str, params: Params = None, **fields: Any) -> ContactDetail:
        """From the workspace, or one audience with audience_id. Safe to retry."""
        return self._http.request(
            "POST", item_path("contacts", id_or_email, "/unsubscribe"), body=merge(params, fields), safe_to_retry=True
        )

    def resubscribe(self, id_or_email: str, params: Params = None, **fields: Any) -> ContactDetail:
        """Undoes an unsubscribe. Only when the person asked for it. Safe to retry."""
        return self._http.request(
            "POST", item_path("contacts", id_or_email, "/resubscribe"), body=merge(params, fields), safe_to_retry=True
        )
