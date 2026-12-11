"""Sends API calls with urllib, and retries them when that is safe."""

import json
import math
import random
import socket
import time
import uuid
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
from http.client import HTTPException
from typing import Any, Callable, Dict, Mapping, Optional, Union
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

from ._errors import MailxoftError
from ._version import __version__

DEFAULT_TIMEOUT = 30.0
DEFAULT_MAX_RETRIES = 2
# A Retry-After longer than this (for example a daily quota) is not waited for.
MAX_RETRY_AFTER_SECONDS = 60
BASE_DELAY = 0.5
MAX_DELAY = 8.0
# How many times a keyed request is tried again while the server says the same key
# is "still running" (about a minute of waiting in all). See HttpClient.request.
MAX_STILL_RUNNING_RETRIES = 10


class _NoRedirects(HTTPRedirectHandler):
    """The API never redirects. Following one could send the API key to another host."""

    def redirect_request(
        self, req: Request, fp: Any, code: int, msg: str, headers: Any, newurl: str
    ) -> Optional[Request]:
        return None


# Module level names, so tests can replace them.
_open = build_opener(_NoRedirects).open
_sleep = time.sleep
_random = random.random


def new_idempotency_key() -> str:
    """A random key, so the SDK's own retries of a send never send twice."""
    return str(uuid.uuid4())


def iso_time(value: Union[datetime, date]) -> str:
    """A datetime as ISO 8601 with its offset. A naive datetime is refused: its time zone is unknown."""
    if isinstance(value, datetime):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError(
                "Mailxoft: use a datetime with a time zone, for example datetime.now(timezone.utc)."
            )
        return value.isoformat()
    return value.isoformat()


def _json_default(value: Any) -> Any:
    if isinstance(value, (datetime, date)):
        return iso_time(value)
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def _query_value(value: Any) -> str:
    """Query values as the API takes them: booleans as "true" or "false"."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (datetime, date)):
        return iso_time(value)
    return str(value)


AfterLostAnswer = Callable[[MailxoftError], Any]


class HttpClient:
    """`api_key` and `base_url` are already checked and normalized (see _config.py)."""

    def __init__(self, api_key: str, base_url: str, timeout: float, max_retries: int) -> None:
        self._api_key = api_key
        self._base_url = base_url
        self._timeout = timeout
        self._max_retries = max_retries

    def request(
        self,
        method: str,
        path: str,
        *,
        query: Optional[Mapping[str, Any]] = None,
        body: Any = None,
        idempotency_key: Optional[str] = None,
        safe_to_retry: bool = False,
        after_lost_answer: Optional[AfterLostAnswer] = None,
    ) -> Any:
        """Sends one API call and retries it when that is safe (see _retry_delay).

        `safe_to_retry` marks a POST that changes nothing on the server.

        `after_lost_answer` is called when the call is about to fail after an earlier try
        got no answer (timeout or network error), so that try may have done the work. It
        returns the result to use instead of the error, or None to raise it.

        A keyed request whose answer was lost may still be running on the server, which
        then answers a retry with 409 idempotency_conflict ("still running"). That retry
        is tried again with backoff, up to MAX_STILL_RUNNING_RETRIES times on top of
        max_retries, until the server returns the stored answer of the first try.
        """
        url = self._url(path, query)
        # No Authorization here: _attempt adds it to the request itself (see there).
        headers = {
            "Accept": "application/json",
            "User-Agent": f"mailxoft-python/{__version__}",
        }
        data = None
        if body is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(body, separators=(",", ":"), default=_json_default).encode("utf-8")
        if idempotency_key is not None:
            headers["Idempotency-Key"] = idempotency_key

        # A POST without an idempotency key might run twice, so it is only sent once.
        retries_allowed = method != "POST" or idempotency_key is not None or safe_to_retry
        retries = 0
        still_running_retries = 0
        # True once a try got no answer: the server may have done the work anyway.
        lost_answer = False

        while True:
            try:
                return self._attempt(method, url, headers, data)
            except MailxoftError as err:
                if err.status == 0:
                    lost_answer = True

                delay = None
                if lost_answer and idempotency_key is not None and _is_still_running(err):
                    if still_running_retries < MAX_STILL_RUNNING_RETRIES:
                        delay = _backoff_delay(still_running_retries)
                        still_running_retries += 1
                elif retries_allowed and retries < self._max_retries:
                    delay = _retry_delay(err, retries)
                    retries += 1
                if delay is not None:
                    _sleep(delay)
                    continue

                if lost_answer and after_lost_answer is not None:
                    recovered = after_lost_answer(err)
                    if recovered is not None:
                        return recovered
                raise

    def _url(self, path: str, query: Optional[Mapping[str, Any]]) -> str:
        pairs = [(name, _query_value(value)) for name, value in (query or {}).items() if value is not None]
        search = urlencode(pairs)
        return f"{self._base_url}/v1{path}" + (f"?{search}" if search else "")

    def _attempt(self, method: str, url: str, headers: Dict[str, str], data: Optional[bytes]) -> Any:
        """One HTTP call. Returns the parsed JSON or raises a MailxoftError."""
        request = Request(url, data=data, headers=headers, method=method)
        # Set on the request, never kept in a dict or a variable: error trackers record the
        # local variables of each frame, and the key must not end up there.
        request.add_unredirected_header("Authorization", f"Bearer {self._api_key}")
        try:
            with _open(request, timeout=self._timeout) as response:
                status, response_headers, raw = response.status, response.headers, response.read()
        except HTTPError as err:
            status, response_headers, raw = err.code, err.headers, _read_error_body(err)
        # "from None": the urllib error's own frames hold a dict of the request headers,
        # key included, so it is not chained to the error the caller sees.
        except (socket.timeout, TimeoutError):
            raise self._timeout_error() from None
        except URLError as err:
            if isinstance(err.reason, (socket.timeout, TimeoutError)):
                raise self._timeout_error() from None
            raise _network_error(err.reason) from None
        except (OSError, HTTPException) as err:
            raise _network_error(err) from None

        text = raw.decode("utf-8", errors="replace")
        parsed = _parse_json(text)
        if 200 <= status < 300:
            if text == "":
                return None
            if parsed is _NOT_JSON:
                raise _unexpected(status, response_headers)
            return parsed
        raise _error_from_response(status, response_headers, parsed)

    def _timeout_error(self) -> MailxoftError:
        return MailxoftError(
            f"No answer from Mailxoft within {self._timeout:g} seconds.", status=0, code="timeout"
        )


def _network_error(reason: Any) -> MailxoftError:
    return MailxoftError(f"Could not reach Mailxoft: {reason}", status=0, code="network_error")


def _read_error_body(err: HTTPError) -> bytes:
    try:
        return err.read() or b""
    except Exception:  # The status is enough when the body cannot be read.
        return b""


_NOT_JSON = object()


def _parse_json(text: str) -> Any:
    if text == "":
        return _NOT_JSON
    try:
        return json.loads(text)
    except ValueError:
        return _NOT_JSON


def _header(headers: Any, name: str) -> Optional[str]:
    if headers is None:
        return None
    value = headers.get(name)
    return value if isinstance(value, str) else None


def _request_id(headers: Any) -> Optional[str]:
    return _header(headers, "x-request-id") or _header(headers, "cf-ray")


def parse_retry_after(value: Optional[str]) -> Optional[Union[int, float]]:
    """Retry-After in seconds: a number of seconds or an HTTP date."""
    if value is None or value.strip() == "":
        return None
    try:
        seconds = float(value)
    except ValueError:
        seconds = None
    if seconds is not None:
        if not math.isfinite(seconds) or seconds < 0:
            return None
        return int(seconds) if seconds.is_integer() else seconds
    try:
        when = parsedate_to_datetime(value)
    except (TypeError, ValueError, IndexError, OverflowError):
        return None
    if when is None:
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return max(0, math.ceil(when.timestamp() - time.time()))


def _unexpected(status: int, headers: Any) -> MailxoftError:
    return MailxoftError(
        f"Unexpected answer from Mailxoft (HTTP {status}).",
        status=status,
        code="unexpected_response",
        request_id=_request_id(headers),
        retry_after=parse_retry_after(_header(headers, "retry-after")),
    )


def _is_error_body(value: Any) -> bool:
    if not isinstance(value, dict) or not isinstance(value.get("error"), dict):
        return False
    error = value["error"]
    return isinstance(error.get("code"), str) and isinstance(error.get("message"), str)


def _error_from_response(status: int, headers: Any, parsed: Any) -> MailxoftError:
    if not _is_error_body(parsed):
        return _unexpected(status, headers)
    error = parsed["error"]
    docs = error.get("docs")
    # A newer server may send a code this SDK version does not list yet; it is passed through as is.
    return MailxoftError(
        error["message"],
        status=status,
        code=error["code"],
        docs=docs if isinstance(docs, str) else "",
        details=error.get("details"),
        request_id=_request_id(headers),
        retry_after=parse_retry_after(_header(headers, "retry-after")),
    )


def _is_still_running(err: MailxoftError) -> bool:
    """The server's answer to a repeat of a keyed request that has not finished yet."""
    return (
        err.code == "idempotency_conflict"
        and isinstance(err.details, dict)
        and err.details.get("reason") == "in_progress"
    )


def _retry_delay(err: MailxoftError, attempt: int) -> Optional[float]:
    """Seconds to wait before the next try, or None when the error should not be retried.

    Retries 429, 5xx, network errors and timeouts.
    """
    retryable = err.status == 0 or err.status == 429 or err.status >= 500
    if not retryable:
        return None
    if err.retry_after is not None:
        if err.retry_after > MAX_RETRY_AFTER_SECONDS:
            return None
        # A little jitter so many clients told to wait the same time do not all come back at once.
        return err.retry_after + _random() * 0.25
    return _backoff_delay(attempt)


def _backoff_delay(attempt: int) -> float:
    """Exponential backoff (0.5 s, 1 s, 2 s, ... up to 8 s), with jitter between half and the full wait."""
    backoff = min(MAX_DELAY, BASE_DELAY * 2**attempt)
    return backoff / 2 + _random() * (backoff / 2)
