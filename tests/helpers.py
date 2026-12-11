"""A fake HTTP layer: stands in for urllib, records every request and answers in order."""

import io
import json
import os
import socket
import unittest
from email.message import Message
from typing import Any, Callable, Dict, List, Optional
from unittest import mock
from urllib.error import HTTPError, URLError
from urllib.request import Request

from mailxoft import Mailxoft

TEST_KEY = "mx_test_abc123"
LIVE_KEY = "mx_live_0123456789abcdefghijABCDEFGHIJ"

EMAIL = {
    "from": "Acme <no-reply@example.com>",
    "to": "you@example.com",
    "subject": "Hello",
    "text": "Hi there",
}
SENT = {"id": "em_1", "status": "queued"}


class Call:
    """One request the SDK made."""

    def __init__(self, request: Request, timeout: Optional[float]) -> None:
        self.method = request.get_method()
        self.url = request.full_url
        self.headers = {name.lower(): value for name, value in request.header_items()}
        self.raw_body = request.data
        self.body = json.loads(request.data) if request.data else None
        self.timeout = timeout


class FakeResponse:
    def __init__(self, status: int, body: bytes, headers: Message) -> None:
        self.status = status
        self.headers = headers
        self._body = body

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *exc: Any) -> bool:
        return False


Responder = Callable[[Request], FakeResponse]


def _message(headers: Optional[Dict[str, str]]) -> Message:
    message = Message()
    for name, value in (headers or {}).items():
        message[name] = value
    return message


def raw(status: int, body: str, headers: Optional[Dict[str, str]] = None) -> Responder:
    """An answer with this status and body. Like urllib, a non 2xx status raises HTTPError."""

    def respond(request: Request) -> FakeResponse:
        data = body.encode("utf-8")
        if 200 <= status < 300:
            return FakeResponse(status, data, _message(headers))
        raise HTTPError(request.full_url, status, "HTTP error", _message(headers), io.BytesIO(data))

    return respond


def answer(status: int, body: Any, headers: Optional[Dict[str, str]] = None) -> Responder:
    return raw(status, json.dumps(body), {"Content-Type": "application/json", **(headers or {})})


def api_error(status: int, code: str, headers: Optional[Dict[str, str]] = None, details: Any = None) -> Responder:
    error: Dict[str, Any] = {"code": code, "message": f"Error {code}", "docs": f"/docs/errors#{code}"}
    if details is not None:
        error["details"] = details
    return answer(status, {"error": error}, headers)


def network_error() -> Responder:
    def respond(request: Request) -> FakeResponse:
        raise URLError(ConnectionRefusedError(61, "Connection refused"))

    return respond


def timeout_error() -> Responder:
    def respond(request: Request) -> FakeResponse:
        raise socket.timeout("timed out")

    return respond


class FakeApi:
    def __init__(self) -> None:
        self.calls: List[Call] = []
        self.responders: List[Responder] = []

    def __call__(self, request: Request, timeout: Optional[float] = None) -> FakeResponse:
        self.calls.append(Call(request, timeout))
        if len(self.calls) > len(self.responders):
            raise AssertionError(f"Unexpected request #{len(self.calls)} to {request.full_url}")
        return self.responders[len(self.calls) - 1](request)


class MailxoftTestCase(unittest.TestCase):
    """Replaces urllib, sleeping and jitter, and clears the MAILXOFT_* environment."""

    def setUp(self) -> None:
        env = mock.patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("MAILXOFT_API_KEY", None)
        os.environ.pop("MAILXOFT_API_URL", None)

        self.api = FakeApi()
        # Waits are recorded instead of slept, and there is no jitter, so they are exact.
        self.delays: List[float] = []
        for target, value in (
            ("mailxoft._http._open", self.api),
            ("mailxoft._http._sleep", self.delays.append),
            ("mailxoft._http._random", lambda: 0.0),
        ):
            patcher = mock.patch(target, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def answers(self, *responders: Responder) -> FakeApi:
        self.api.responders.extend(responders)
        return self.api

    def client(self, **options: Any) -> Mailxoft:
        options.setdefault("api_key", TEST_KEY)
        options.setdefault("base_url", "https://mail.example.com")
        return Mailxoft(**options)
