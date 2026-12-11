"""Analytics, one-time codes and magic links."""

from __future__ import annotations

from typing import Any, Mapping, Optional

from .._http import HttpClient, new_idempotency_key
from ..types import (
    AnalyticsResponse,
    MagicLinkSendResponse,
    MagicLinkVerifyResponse,
    OtpSendResponse,
    OtpVerifyResponse,
)
from ._base import merge

Params = Optional[Mapping[str, Any]]


class Analytics:
    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def get(self, params: Params = None, **fields: Any) -> AnalyticsResponse:
        """GET /v1/analytics: sent, delivered, bounced and complained recipients, and opens
        and clicks (unique and total) with rates, for a range of UTC days (at most 90).

        Filters: from_ (first day, e.g. "2026-12-01"), to, tag ("name:value"),
        group_by="day" (adds "days").
        """
        return self._http.request("GET", "/analytics", query=merge(params, fields))


# A send always carries an idempotency key, so a retry never emails a second code or link.
# A verify is never retried: a retry could use up a code that already worked.


class Otp:
    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def send(self, params: Params = None, *, idempotency_key: Optional[str] = None, **fields: Any) -> OtpSendResponse:
        """POST /v1/otp/send: emails a one-time code.

        Fields: email, purpose, from_, and optionally length, expires_in, template, app_name.
        With a test key (mx_test_...) the answer has test_code.
        """
        return self._http.request(
            "POST",
            "/otp/send",
            body=merge(params, fields),
            idempotency_key=idempotency_key or new_idempotency_key(),
        )

    def verify(self, params: Params = None, **fields: Any) -> OtpVerifyResponse:
        """POST /v1/otp/verify with email, purpose and code. A code works once;
        "reason" says why one did not."""
        return self._http.request("POST", "/otp/verify", body=merge(params, fields))

    def is_valid(self, params: Params = None, **fields: Any) -> bool:
        """Shortcut for otp.verify(...)["valid"]."""
        return bool(self.verify(params, **fields)["valid"])


class MagicLinks:
    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def send(
        self, params: Params = None, *, idempotency_key: Optional[str] = None, **fields: Any
    ) -> MagicLinkSendResponse:
        """POST /v1/magic-links/send: emails a link to redirect_url?token=<token>.

        Fields: email, purpose, redirect_url, from_, and optionally expires_in, app_name.
        With a test key (mx_test_...) the answer has test_token.
        """
        return self._http.request(
            "POST",
            "/magic-links/send",
            body=merge(params, fields),
            idempotency_key=idempotency_key or new_idempotency_key(),
        )

    def verify(self, params: Params = None, **fields: Any) -> MagicLinkVerifyResponse:
        """POST /v1/magic-links/verify with token (and optionally purpose). A token works
        once; on success the answer has the email."""
        return self._http.request("POST", "/magic-links/verify", body=merge(params, fields))
