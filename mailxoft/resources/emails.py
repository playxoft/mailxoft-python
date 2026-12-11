from __future__ import annotations

from datetime import datetime
from typing import Any, Iterator, Mapping, Optional, Sequence, Union

from .._errors import MailxoftError
from .._http import HttpClient, new_idempotency_key
from ..types import (
    BatchSendResponse,
    CancelEmailResponse,
    EmailClickPage,
    EmailDetail,
    EmailOpenPage,
    EmailPage,
    EmailSummary,
    SendEmailResponse,
    UpdateEmailResponse,
)
from ._base import item_path, merge, paginate

Params = Optional[Mapping[str, Any]]


class Emails:
    """Send, schedule, list, get, reschedule and cancel emails: /v1/emails."""

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def send(self, params: Params = None, *, idempotency_key: Optional[str] = None, **fields: Any) -> SendEmailResponse:
        """POST /v1/emails. Answers right away with status "queued" (or "scheduled").

        Pass the fields as keyword arguments (from_= for "from") or as a dict.

        Always sends an Idempotency-Key header. When you leave it out, the SDK makes one
        per call, so its own retries never send twice. Pass your own (for example an
        order ID) so that your code running twice never sends twice either.
        """
        return self._http.request(
            "POST",
            "/emails",
            body=merge(params, fields),
            idempotency_key=idempotency_key or new_idempotency_key(),
        )

    def batch(
        self, emails: Sequence[Mapping[str, Any]], *, idempotency_key: Optional[str] = None
    ) -> BatchSendResponse:
        """POST /v1/emails/batch. Up to 100 emails; if one is refused, none are sent.

        The batch counts as one request toward the workspace's requests per second limit.
        """
        return self._http.request(
            "POST",
            "/emails/batch",
            body=[dict(email) for email in emails],
            idempotency_key=idempotency_key or new_idempotency_key(),
        )

    def get(self, email_id: str) -> EmailDetail:
        """GET /v1/emails/{id}, with body, recipients and event timeline."""
        return self._http.request("GET", item_path("emails", email_id))

    def list(self, params: Params = None, **fields: Any) -> EmailPage:
        """GET /v1/emails: one page, newest first.

        Filters: limit, cursor, status, tag ("name:value"), from_date, opened, clicked.
        Use list_all to walk every page.
        """
        return self._http.request("GET", "/emails", query=merge(params, fields))

    def list_all(self, params: Params = None, **fields: Any) -> Iterator[EmailSummary]:
        """Every email that matches the filters, newest first, fetching pages as you go.
        `limit` sets the page size."""
        return paginate(self.list, merge(params, fields))

    def opens(self, email_id: str, params: Params = None, **fields: Any) -> EmailOpenPage:
        """GET /v1/emails/{id}/opens: one page of the email's opens, newest first."""
        return self._http.request("GET", item_path("emails", email_id, "/opens"), query=merge(params, fields))

    def clicks(self, email_id: str, params: Params = None, **fields: Any) -> EmailClickPage:
        """GET /v1/emails/{id}/clicks: one page of the email's link clicks, newest first."""
        return self._http.request("GET", item_path("emails", email_id, "/clicks"), query=merge(params, fields))

    def update(self, email_id: str, params: Params = None, **fields: Any) -> UpdateEmailResponse:
        """PATCH /v1/emails/{id}: moves an email that is still "scheduled" to a new
        scheduled_at (in the future, at most 30 days ahead)."""
        return self._http.request("PATCH", item_path("emails", email_id), body=merge(params, fields))

    def reschedule(self, email_id: str, scheduled_at: Union[str, datetime]) -> UpdateEmailResponse:
        """Same as update(email_id, scheduled_at=...). Takes a datetime with a time zone too."""
        return self.update(email_id, scheduled_at=scheduled_at)

    def cancel(self, email_id: str) -> CancelEmailResponse:
        """DELETE /v1/emails/{id}: cancels an email that is still "scheduled".

        If a try got no answer, it may have canceled the email anyway, and the retry then
        fails with email_not_cancelable. In that case the email is fetched, and the call
        succeeds when it is "canceled".
        """

        def after_lost_answer(err: MailxoftError) -> Any:
            if err.code != "email_not_cancelable":
                return None
            try:
                email = self.get(email_id)
            except MailxoftError:
                # The original error is the clearer one to raise.
                return None
            if email.get("status") == "canceled":
                return {"id": email["id"], "status": "canceled"}
            return None

        return self._http.request("DELETE", item_path("emails", email_id), after_lost_answer=after_lost_answer)
