"""The Python SDK for the Mailxoft email API.

    from mailxoft import Mailxoft

    client = Mailxoft()  # reads MAILXOFT_API_KEY
    client.emails.send(from_="Acme <hello@example.com>", to=["you@example.com"], subject="Hi", text="Hello")
"""

from ._client import Mailxoft
from ._config import API_KEY_ENV, API_URL_ENV, DEFAULT_BASE_URL
from ._errors import MailxoftError, MailxoftWebhookError
from ._version import __version__
from ._webhooks import WEBHOOK_SIGNATURE_HEADER, verify_webhook

__all__ = [
    "API_KEY_ENV",
    "API_URL_ENV",
    "DEFAULT_BASE_URL",
    "WEBHOOK_SIGNATURE_HEADER",
    "Mailxoft",
    "MailxoftError",
    "MailxoftWebhookError",
    "__version__",
    "verify_webhook",
]
