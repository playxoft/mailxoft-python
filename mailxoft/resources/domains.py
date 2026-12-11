from __future__ import annotations

from typing import Any, Iterator, Mapping, Optional

from .._http import HttpClient
from ..types import AutoDnsResult, DeleteDomainResponse, Domain, DomainPage, DomainSummary
from ._base import delete, item_path, merge, paginate

Params = Optional[Mapping[str, Any]]


class Domains:
    """/v1/domains. Needs a full access key."""

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(self, params: Params = None, **fields: Any) -> DomainPage:
        """One page, newest first."""
        return self._http.request("GET", "/domains", query=merge(params, fields))

    def list_all(self, params: Params = None, **fields: Any) -> Iterator[DomainSummary]:
        """Every domain, fetching pages as you go."""
        return paginate(self.list, merge(params, fields))

    def create(self, params: Params = None, **fields: Any) -> Domain:
        """Adds a domain (name, and optionally purpose) and answers with the DNS records to add."""
        return self._http.request("POST", "/domains", body=merge(params, fields))

    def get(self, domain_id: str) -> Domain:
        return self._http.request("GET", item_path("domains", domain_id))

    def verify(self, domain_id: str) -> Domain:
        """Checks the domain now (Amazon SES and DNS). Safe to retry."""
        return self._http.request("POST", item_path("domains", domain_id, "/verify"), safe_to_retry=True)

    def auto_dns(self, domain_id: str) -> AutoDnsResult:
        """Adds the DNS records to the domain's Cloudflare zone, when the instance manages it."""
        return self._http.request("POST", item_path("domains", domain_id, "/auto-dns"))

    def delete(self, domain_id: str) -> DeleteDomainResponse:
        return delete(self._http, item_path("domains", domain_id), domain_id)
