"""The real urllib path, against a small HTTP server on 127.0.0.1 (no outside network)."""

import json
import os
import socket
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock

from mailxoft import Mailxoft, MailxoftError

from .helpers import TEST_KEY


def recorded_locals(error):
    """The local variables an error tracker (Sentry, for example) records for an error:
    those of every frame of its traceback, and of the errors it is chained to."""
    values = []
    while error is not None:
        traceback = error.__traceback__
        while traceback is not None:
            values.extend(traceback.tb_frame.f_locals.values())
            traceback = traceback.tb_next
        error = error.__cause__ if error.__suppress_context__ else error.__context__
    return values


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):  # noqa: N802 (the name http.server expects)
        length = int(self.headers.get("Content-Length") or 0)
        self.server.seen.append((self.command, self.path, dict(self.headers), self.rfile.read(length)))
        if self.path == "/v1/emails":
            self.reply(200, {"id": "em_1", "status": "queued"})
        elif self.path == "/v1/domains/dom_1/verify":
            self.reply(200, {"id": "dom_1", "status": "verified"})
        else:
            self.reply(422, {"error": {"code": "validation_error", "message": "Bad.", "docs": "/docs/errors"}})

    def do_GET(self):  # noqa: N802
        self.server.seen.append((self.command, self.path, dict(self.headers), b""))
        # A redirect to another host must never be followed: it would get the API key.
        self.send_response(302)
        self.send_header("Location", "http://attacker.example.com/steal")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def reply(self, status, body):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


class TransportTest(unittest.TestCase):
    def setUp(self):
        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.server.seen = []
        thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        # Keep any proxy settings of the machine out of the way.
        env = mock.patch.dict(os.environ, {"NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"})
        env.start()
        self.addCleanup(env.stop)
        host, port = self.server.server_address
        self.client = Mailxoft(TEST_KEY, base_url=f"http://{host}:{port}", max_retries=0)

    def test_sends_headers_and_a_json_body_over_the_wire(self):
        result = self.client.emails.send(from_="Acme <no-reply@example.com>", to="you@example.com", subject="Hi", text="Hi")
        self.assertEqual(result, {"id": "em_1", "status": "queued"})
        method, path, headers, body = self.server.seen[0]
        headers = {name.lower(): value for name, value in headers.items()}
        self.assertEqual((method, path), ("POST", "/v1/emails"))
        self.assertEqual(headers["authorization"], f"Bearer {TEST_KEY}")
        self.assertEqual(headers["content-type"], "application/json")
        self.assertTrue(headers["idempotency-key"])
        self.assertEqual(json.loads(body)["from"], "Acme <no-reply@example.com>")

    def test_sends_a_post_without_a_body_and_without_a_content_type(self):
        self.assertEqual(self.client.domains.verify("dom_1")["status"], "verified")
        method, path, headers, body = self.server.seen[0]
        headers = {name.lower(): value for name, value in headers.items()}
        self.assertEqual((method, path), ("POST", "/v1/domains/dom_1/verify"))
        self.assertEqual((headers.get("content-length"), body), ("0", b""))
        self.assertNotIn("content-type", headers)

    def test_maps_an_error_answer(self):
        with self.assertRaises(MailxoftError) as caught:
            self.client.templates.create(name="x")
        self.assertEqual((caught.exception.status, caught.exception.code), (422, "validation_error"))

    def assert_no_key_in_locals(self, call):
        # Caught by hand: assertRaises drops the traceback, which is what this checks.
        try:
            call()
        except MailxoftError as error:
            values = recorded_locals(error)
        else:
            self.fail("Expected MailxoftError")
        self.assertTrue(values)
        for value in values:
            self.assertNotIn(TEST_KEY, repr(value))

    def test_keeps_the_key_out_of_the_local_variables_of_an_error_answer(self):
        self.assert_no_key_in_locals(lambda: self.client.templates.create(name="x"))

    def test_keeps_the_key_out_of_the_local_variables_of_a_network_error(self):
        # A port that nothing listens on: the connection is refused.
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        client = Mailxoft(TEST_KEY, base_url=f"http://127.0.0.1:{port}", max_retries=0)
        self.assert_no_key_in_locals(lambda: client.emails.get("em_1"))

    def test_does_not_follow_redirects(self):
        with self.assertRaises(MailxoftError) as caught:
            self.client.emails.get("em_1")
        self.assertEqual((caught.exception.status, caught.exception.code), (302, "unexpected_response"))
        self.assertEqual(len(self.server.seen), 1)
