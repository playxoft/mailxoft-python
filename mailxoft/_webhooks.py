"""Checks that a webhook request really came from Mailxoft.

Mailxoft signs every webhook with
    Mailxoft-Signature: t=<unix seconds>,v1=<hex HMAC-SHA256 of "<t>.<raw body>">
keyed with the endpoint secret (whsec_...) as UTF-8 text.
"""

import hashlib
import hmac
import json
import re
import time
from typing import Any, Optional, Union

from ._errors import MailxoftWebhookError
from .types import WebhookEvent

WEBHOOK_SIGNATURE_HEADER = "Mailxoft-Signature"
DEFAULT_TOLERANCE = 300

# At most 15 digits: a longer value is no real timestamp, and int() refuses very long ones.
_DIGITS = re.compile(r"[0-9]{1,15}")
_HEX64 = re.compile(r"[0-9a-fA-F]{64}")

RawBody = Union[str, bytes, bytearray, memoryview]


def _header_name(name: Any) -> str:
    """A header name in one form, so "Mailxoft-Signature", "mailxoft-signature" and the
    WSGI style "HTTP_MAILXOFT_SIGNATURE" all match."""
    if isinstance(name, bytes):
        name = name.decode("latin-1")
    name = str(name).lower().replace("_", "-")
    return name[len("http-"):] if name.startswith("http-") else name


def _header_text(value: Any) -> str:
    if isinstance(value, bytes):
        return value.decode("latin-1")
    if isinstance(value, (list, tuple)):
        return ",".join(_header_text(item) for item in value)
    return str(value)


def _read_header(headers: Any, name: str) -> Optional[str]:
    """`headers` is any mapping (a dict, Flask, Django or Starlette headers, a WSGI environ)
    or a list of (name, value) pairs. Names are matched in any case."""
    if headers is None:
        return None
    wanted = _header_name(name)
    pairs = headers.items() if hasattr(headers, "items") else headers
    for key, value in pairs:
        if value is not None and _header_name(key) == wanted:
            return _header_text(value)
    return None


def _is_event(value: Any) -> bool:
    return (
        isinstance(value, dict)
        and isinstance(value.get("id"), str)
        and isinstance(value.get("type"), str)
        and isinstance(value.get("created_at"), str)
        and isinstance(value.get("data"), dict)
    )


def verify_webhook(
    raw_body: RawBody,
    headers: Any,
    secret: str,
    *,
    tolerance: int = DEFAULT_TOLERANCE,
) -> WebhookEvent:
    """Checks the Mailxoft-Signature header against the raw body and returns the parsed event.

    Pass the body exactly as received, before any JSON parsing. `tolerance` is how many
    seconds the signature's timestamp may be away from now (default 300).

    Raises MailxoftWebhookError when the request is not from Mailxoft or is too old.
    """
    if not secret:
        raise ValueError("Mailxoft: the webhook signing secret is required.")

    header = _read_header(headers, WEBHOOK_SIGNATURE_HEADER)
    if not header:
        raise MailxoftWebhookError("The Mailxoft-Signature header is missing.", "missing_signature")

    timestamp = None
    signatures = []
    for part in header.split(","):
        name, _, value = part.strip().partition("=")
        if name == "t" and _DIGITS.fullmatch(value):
            timestamp = int(value)
        if name == "v1" and _HEX64.fullmatch(value):
            signatures.append(value.lower())
    if timestamp is None or not signatures:
        raise MailxoftWebhookError("The Mailxoft-Signature header is malformed.", "invalid_signature")

    if abs(int(time.time()) - timestamp) > tolerance:
        raise MailxoftWebhookError(
            f"The signature timestamp is more than {tolerance} seconds away from now.",
            "timestamp_out_of_range",
        )

    body = raw_body.encode("utf-8") if isinstance(raw_body, str) else bytes(raw_body)
    expected = hmac.new(
        secret.encode("utf-8"), str(timestamp).encode("ascii") + b"." + body, hashlib.sha256
    ).hexdigest()
    # compare_digest takes the same time whatever the input. Several v1 values are allowed.
    if not any(hmac.compare_digest(expected, signature) for signature in signatures):
        raise MailxoftWebhookError("The signature does not match the body.", "invalid_signature")

    try:
        event = json.loads(body.decode("utf-8"))
    except ValueError:  # Also covers UnicodeDecodeError.
        raise MailxoftWebhookError("The body is not valid JSON.", "invalid_payload") from None
    if not _is_event(event):
        raise MailxoftWebhookError("The body is not a Mailxoft webhook event.", "invalid_payload")
    return event
