from __future__ import annotations

from typing import Any, Iterator, Mapping, Optional

from .._http import HttpClient
from ..types import Deleted, RenderedTemplate, Template, TemplatePage, TemplateSummary
from ._base import delete, item_path, merge, paginate

Params = Optional[Mapping[str, Any]]


class Templates:
    """/v1/templates. Templates can be found by ID or slug. Needs a full access key."""

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(self, params: Params = None, **fields: Any) -> TemplatePage:
        return self._http.request("GET", "/templates", query=merge(params, fields))

    def list_all(self, params: Params = None, **fields: Any) -> Iterator[TemplateSummary]:
        return paginate(self.list, merge(params, fields))

    def create(self, params: Params = None, **fields: Any) -> Template:
        """Fields: name, subject, html, and optionally slug, description, text, use_layout, samples."""
        return self._http.request("POST", "/templates", body=merge(params, fields))

    def get(self, id_or_slug: str) -> Template:
        """By ID (tpl_...) or slug."""
        return self._http.request("GET", item_path("templates", id_or_slug))

    def update(self, id_or_slug: str, params: Params = None, **fields: Any) -> Template:
        """A change to the subject, HTML, text or samples saves a new version."""
        return self._http.request("PATCH", item_path("templates", id_or_slug), body=merge(params, fields))

    def delete(self, id_or_slug: str) -> Deleted:
        return delete(self._http, item_path("templates", id_or_slug), id_or_slug)

    def render(self, id_or_slug: str, params: Params = None, **fields: Any) -> RenderedTemplate:
        """Renders the current version with `variables` like a send would, without sending.
        Safe to retry."""
        return self._http.request(
            "POST", item_path("templates", id_or_slug, "/render"), body=merge(params, fields), safe_to_retry=True
        )
