from __future__ import annotations

from typing import Any, Iterator, Mapping, Optional

from .._http import HttpClient
from ..types import (
    AddAudienceContactsResponse,
    Audience,
    AudiencePage,
    Deleted,
    RemoveAudienceContactResponse,
)
from ._base import delete, item_path, merge, paginate

Params = Optional[Mapping[str, Any]]


class Audiences:
    """/v1/audiences. List an audience's contacts with contacts.list(audience_id=...).
    Needs a full access key."""

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(self, params: Params = None, **fields: Any) -> AudiencePage:
        return self._http.request("GET", "/audiences", query=merge(params, fields))

    def list_all(self, params: Params = None, **fields: Any) -> Iterator[Audience]:
        return paginate(self.list, merge(params, fields))

    def create(self, params: Params = None, **fields: Any) -> Audience:
        """Fields: name, and optionally description."""
        return self._http.request("POST", "/audiences", body=merge(params, fields))

    def get(self, audience_id: str) -> Audience:
        return self._http.request("GET", item_path("audiences", audience_id))

    def update(self, audience_id: str, params: Params = None, **fields: Any) -> Audience:
        return self._http.request("PATCH", item_path("audiences", audience_id), body=merge(params, fields))

    def delete(self, audience_id: str) -> Deleted:
        """The contacts stay."""
        return delete(self._http, item_path("audiences", audience_id), audience_id)

    def add_contacts(self, audience_id: str, params: Params = None, **fields: Any) -> AddAudienceContactsResponse:
        """Up to 500 contact_ids and emails in all. Emails that are not contacts yet become
        contacts. Adding a contact twice changes nothing, so this is safe to retry."""
        return self._http.request(
            "POST", item_path("audiences", audience_id, "/contacts"), body=merge(params, fields), safe_to_retry=True
        )

    def remove_contact(self, audience_id: str, contact_id_or_email: str) -> RemoveAudienceContactResponse:
        """By contact ID or email. The contact itself stays."""
        return self._http.request("DELETE", item_path("audiences", audience_id, item_path("contacts", contact_id_or_email)))
