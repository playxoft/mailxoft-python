"""The two exceptions the SDK raises for API and webhook problems."""

from typing import Any, Optional, Union


class MailxoftError(Exception):
    """Raised for every failed API call, after retries.

    Attributes:
        status: The HTTP status, or 0 when no answer arrived (network error or timeout).
        code: The API error code, e.g. "domain_not_verified", or one of the SDK's own:
            "network_error", "timeout" or "unexpected_response".
        message: A readable explanation.
        docs: Link to the docs for this code. Empty for the SDK's own codes.
        details: Extra information when the API sends it, e.g. each validation problem.
        request_id: The x-request-id (or Cloudflare cf-ray) header, handy for support.
        retry_after: Seconds to wait before trying again, from the Retry-After header.
    """

    def __init__(
        self,
        message: str,
        *,
        status: int = 0,
        code: str = "",
        docs: str = "",
        details: Any = None,
        request_id: Optional[str] = None,
        retry_after: Optional[Union[int, float]] = None,
    ) -> None:
        # The message is the only positional argument, so the error can be pickled
        # (for example by a task queue) and unpickled again.
        super().__init__(message)
        self.message = message
        self.status = status
        self.code = code
        self.docs = docs
        self.details = details
        self.request_id = request_id
        self.retry_after = retry_after

    def __repr__(self) -> str:
        return f"MailxoftError(status={self.status!r}, code={self.code!r}, message={self.message!r})"


class MailxoftWebhookError(Exception):
    """Raised by verify_webhook when a request did not come from Mailxoft, or is too old.

    `code` is "missing_signature", "invalid_signature", "timestamp_out_of_range" or "invalid_payload".
    """

    def __init__(self, message: str, code: str = "invalid_signature") -> None:
        super().__init__(message)
        self.message = message
        self.code = code

    def __repr__(self) -> str:
        return f"MailxoftWebhookError(code={self.code!r}, message={self.message!r})"
