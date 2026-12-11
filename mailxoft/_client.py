from typing import Optional

from ._config import resolve_api_key, resolve_base_url
from ._http import DEFAULT_MAX_RETRIES, DEFAULT_TIMEOUT, HttpClient
from .resources import (
    Analytics,
    Audiences,
    Broadcasts,
    Contacts,
    Domains,
    Emails,
    Inbound,
    MagicLinks,
    Otp,
    Suppressions,
    Templates,
    Webhooks,
)
from .types import ValidateEmailResponse


class Mailxoft:
    """A client for the Mailxoft API.

    Mailxoft() reads the API key from MAILXOFT_API_KEY and the host from MAILXOFT_API_URL,
    else it uses the hosted Mailxoft (https://mail.playxoft.com).

    Args:
        api_key: A workspace API key, mx_live_... or mx_test_.... Keep it on the server.
        base_url: The Mailxoft host, e.g. https://mail.example.com for a self-hosted instance.
        timeout: Seconds to wait for each attempt. Default 30.
        max_retries: Extra tries after a 429, a 5xx, a network error or a timeout. Default 2.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: Optional[str] = None,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
    ) -> None:
        self._http = HttpClient(resolve_api_key(api_key), resolve_base_url(base_url), timeout, max_retries)
        self.emails = Emails(self._http)
        self.analytics = Analytics(self._http)
        self.otp = Otp(self._http)
        self.magic_links = MagicLinks(self._http)
        # Webhook endpoints, and verify for the events they get.
        self.webhooks = Webhooks(self._http)
        # Managing the workspace. These need a full access key; a test key can only read.
        self.domains = Domains(self._http)
        self.templates = Templates(self._http)
        self.audiences = Audiences(self._http)
        self.contacts = Contacts(self._http)
        self.broadcasts = Broadcasts(self._http)
        self.suppressions = Suppressions(self._http)
        self.inbound = Inbound(self._http)

    def validate(self, email: str) -> ValidateEmailResponse:
        """POST /v1/validate: syntax, MX records, disposable and role addresses, suppression list."""
        # Validation changes nothing on the server, so it is safe to retry.
        return self._http.request("POST", "/validate", body={"email": email}, safe_to_retry=True)
