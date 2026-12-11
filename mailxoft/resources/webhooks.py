from __future__ import annotations

from typing import Any, Iterator, Mapping, Optional

from .._http import HttpClient
from .._webhooks import DEFAULT_TOLERANCE, RawBody, verify_webhook
from ..types import (
    CreatedWebhookEndpoint,
    Deleted,
    RetriedWebhookDelivery,
    RotatedWebhookSecret,
    WebhookDeliveryDetail,
    WebhookDeliveryPage,
    WebhookEndpoint,
    WebhookEndpointPage,
    WebhookEvent,
    WebhookTestResult,
)
from ._base import delete, item_path, merge, paginate

Params = Optional[Mapping[str, Any]]


class Webhooks:
    """/v1/webhooks: the endpoints that get events (needs a full access key), and
    verify for the events they get."""

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(self, params: Params = None, **fields: Any) -> WebhookEndpointPage:
        return self._http.request("GET", "/webhooks", query=merge(params, fields))

    def list_all(self, params: Params = None, **fields: Any) -> Iterator[WebhookEndpoint]:
        return paginate(self.list, merge(params, fields))

    def create(self, params: Params = None, **fields: Any) -> CreatedWebhookEndpoint:
        """Fields: url, events, and optionally description. Answers with the signing
        secret, shown only this once."""
        return self._http.request("POST", "/webhooks", body=merge(params, fields))

    def get(self, endpoint_id: str) -> WebhookEndpoint:
        return self._http.request("GET", item_path("webhooks", endpoint_id))

    def update(self, endpoint_id: str, params: Params = None, **fields: Any) -> WebhookEndpoint:
        """Fields: url, events, enabled, description."""
        return self._http.request("PATCH", item_path("webhooks", endpoint_id), body=merge(params, fields))

    def delete(self, endpoint_id: str) -> Deleted:
        return delete(self._http, item_path("webhooks", endpoint_id), endpoint_id)

    def rotate_secret(self, endpoint_id: str) -> RotatedWebhookSecret:
        """The old secret stops working at once."""
        return self._http.request("POST", item_path("webhooks", endpoint_id, "/rotate-secret"))

    def test(self, endpoint_id: str) -> WebhookTestResult:
        """Sends one test event now and reports how it went."""
        return self._http.request("POST", item_path("webhooks", endpoint_id, "/test"))

    def deliveries(self, endpoint_id: str, params: Params = None, **fields: Any) -> WebhookDeliveryPage:
        """One page of the endpoint's deliveries, newest first. Filters: limit, cursor, status."""
        return self._http.request("GET", item_path("webhooks", endpoint_id, "/deliveries"), query=merge(params, fields))

    def delivery(self, endpoint_id: str, delivery_id: str) -> WebhookDeliveryDetail:
        """With the payload and the start of the endpoint's answer."""
        return self._http.request("GET", item_path("webhooks", endpoint_id, item_path("deliveries", delivery_id)))

    def retry_delivery(self, endpoint_id: str, delivery_id: str) -> RetriedWebhookDelivery:
        """Queues the same payload again (same event ID)."""
        path = item_path("webhooks", endpoint_id, item_path("deliveries", delivery_id, "/retry"))
        return self._http.request("POST", path)

    @staticmethod
    def verify(raw_body: RawBody, headers: Any, secret: str, *, tolerance: int = DEFAULT_TOLERANCE) -> WebhookEvent:
        """Same as mailxoft.verify_webhook."""
        return verify_webhook(raw_body, headers, secret, tolerance=tolerance)
