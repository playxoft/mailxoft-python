"""Where the client gets its API key and base URL: the arguments, then the environment, then defaults."""

import os
import re
from typing import Optional
from urllib.parse import urlsplit

# The hosted Mailxoft. Self-hosters pass base_url or set MAILXOFT_API_URL.
# If the product domain changes, this is the one line to update.
DEFAULT_BASE_URL = "https://mail.playxoft.com"

API_KEY_ENV = "MAILXOFT_API_KEY"
API_URL_ENV = "MAILXOFT_API_URL"

_KEY_PREFIXES = ("mx_live_", "mx_test_")

# The only hosts a base URL may reach over plain http (local development).
_LOCAL_HOSTS = ("localhost", "127.0.0.1", "::1")

_MISSING_KEY = (
    "Mailxoft: no API key. Set the MAILXOFT_API_KEY environment variable, or pass it: "
    'Mailxoft(api_key="mx_live_..."). Create a key in the Mailxoft dashboard, under API keys.'
)


def _read_env(name: str) -> Optional[str]:
    """An environment variable, or None when it is missing or empty."""
    value = os.environ.get(name, "").strip()
    return value or None


def _key_problem(key: str) -> Optional[str]:
    """Why `key` cannot be a Mailxoft API key, or None when it looks fine. Never includes the key."""
    if key.startswith(_KEY_PREFIXES):
        return None
    if re.match(r"bearer\s", key, re.IGNORECASE):
        hint = ' Leave out "Bearer ": pass only the key.'
    elif key.startswith("whsec_"):
        hint = " This looks like a webhook signing secret, not an API key."
    elif key[:1] in ('"', "'"):
        hint = " Remove the quotes around it."
    else:
        hint = ""
    return "Mailxoft: the API key does not look right. Keys start with mx_live_ or mx_test_." + hint


def resolve_api_key(given: Optional[str]) -> str:
    """The given key, else MAILXOFT_API_KEY. Raises ValueError when it is missing or looks wrong."""
    key = (given or "").strip() or _read_env(API_KEY_ENV)
    if not key:
        raise ValueError(_MISSING_KEY)
    problem = _key_problem(key)
    if problem:
        raise ValueError(problem)
    return key


def _bad_url(value: str) -> str:
    """Why the base URL is refused. Never includes the value: it could be a key put in the wrong variable."""
    hint = ""
    if value.startswith(_KEY_PREFIXES):
        hint = " It looks like an API key: check that MAILXOFT_API_KEY and MAILXOFT_API_URL are not swapped."
    return (
        "Mailxoft: the base URL (base_url or MAILXOFT_API_URL) is not a full URL. "
        "Use one like https://mail.example.com." + hint
    )


def resolve_base_url(given: Optional[str]) -> str:
    """The given URL, else MAILXOFT_API_URL, else the hosted Mailxoft.

    Accepts "https://host", "https://host/" and "https://host/v1"; returns "https://host".
    Plain http is only accepted for localhost, so a typo never sends the key unencrypted.
    """
    value = (given or "").strip() or _read_env(API_URL_ENV) or DEFAULT_BASE_URL
    try:
        parts = urlsplit(value)
        hostname = (parts.hostname or "").lower()
    except ValueError:  # For example a broken IPv6 address.
        raise ValueError(_bad_url(value)) from None
    if parts.scheme not in ("http", "https") or not hostname:
        raise ValueError(_bad_url(value))
    if parts.scheme == "http" and hostname not in _LOCAL_HOSTS:
        raise ValueError(
            "Mailxoft: the base URL must start with https://, so your API key is never sent unencrypted. "
            "Plain http:// is only allowed for localhost, 127.0.0.1 and [::1]."
        )
    value = value.rstrip("/")
    if value.endswith("/v1"):
        value = value[: -len("/v1")]
    return value
