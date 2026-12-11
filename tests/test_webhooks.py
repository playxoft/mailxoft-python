import hashlib
import hmac
import json
import time
import unittest

from mailxoft import MailxoftWebhookError, verify_webhook

SECRET = "whsec_test_secret"
EVENT = {
    "id": "evt_01",
    "type": "email.delivered",
    "created_at": "2026-12-08T10:15:30.000Z",
    "data": {"email_id": "em_01", "from": "Acme <no-reply@example.com>", "to": ["you@example.com"], "subject": "Hi", "tags": {}},
}
BODY = json.dumps(EVENT)


def now():
    return int(time.time())


def sign(payload, timestamp=None, key=SECRET):
    """Builds a Mailxoft-Signature header the way the server does."""
    timestamp = now() if timestamp is None else timestamp
    mac = hmac.new(key.encode(), f"{timestamp}.{payload}".encode(), hashlib.sha256).hexdigest()
    return f"t={timestamp},v1={mac}"


class VerifyWebhookTest(unittest.TestCase):
    def failure(self, *args, **kwargs):
        with self.assertRaises(MailxoftWebhookError) as caught:
            verify_webhook(*args, **kwargs)
        return caught.exception

    def test_returns_the_parsed_event_for_a_valid_signature(self):
        self.assertEqual(verify_webhook(BODY, {"Mailxoft-Signature": sign(BODY)}, SECRET), EVENT)

    def test_reads_the_header_in_any_case_and_style(self):
        signature = sign(BODY)
        for name in ("mailxoft-signature", "MAILXOFT-SIGNATURE", "Mailxoft-Signature", "HTTP_MAILXOFT_SIGNATURE"):
            with self.subTest(name=name):
                self.assertEqual(verify_webhook(BODY, {name: signature}, SECRET), EVENT)
        # A header given as a list, and raw (name, value) byte pairs as in ASGI.
        self.assertEqual(verify_webhook(BODY, {"mailxoft-signature": [signature]}, SECRET), EVENT)
        self.assertEqual(verify_webhook(BODY, [(b"mailxoft-signature", signature.encode())], SECRET), EVENT)

    def test_accepts_the_body_as_bytes(self):
        headers = {"mailxoft-signature": sign(BODY)}
        self.assertEqual(verify_webhook(BODY.encode(), headers, SECRET), EVENT)
        self.assertEqual(verify_webhook(bytearray(BODY.encode()), headers, SECRET), EVENT)

    def test_accepts_any_matching_v1_value(self):
        good = sign(BODY)
        other = sign(BODY, key="whsec_old_secret")
        header = f"{other},v1={good.split('v1=')[1]}"
        self.assertEqual(verify_webhook(BODY, {"mailxoft-signature": header}, SECRET), EVENT)

    def test_refuses_a_bad_signature(self):
        headers = {"mailxoft-signature": sign(BODY, key="whsec_wrong")}
        self.assertEqual(self.failure(BODY, headers, SECRET).code, "invalid_signature")

    def test_refuses_a_changed_body(self):
        headers = {"mailxoft-signature": sign(BODY)}
        self.assertEqual(self.failure(BODY.replace("em_01", "em_02"), headers, SECRET).code, "invalid_signature")

    def test_refuses_an_old_timestamp_even_with_a_valid_signature(self):
        headers = {"mailxoft-signature": sign(BODY, now() - 301)}
        self.assertEqual(self.failure(BODY, headers, SECRET).code, "timestamp_out_of_range")
        # A wider tolerance lets it through.
        self.assertEqual(verify_webhook(BODY, headers, SECRET, tolerance=600), EVENT)

    def test_refuses_a_missing_header(self):
        self.assertEqual(self.failure(BODY, {}, SECRET).code, "missing_signature")
        self.assertEqual(self.failure(BODY, {"content-type": "application/json"}, SECRET).code, "missing_signature")

    def test_refuses_a_malformed_header(self):
        for header in ("garbage", f"t={now()}", "v1=abc", f"t={now()},v1=not-hex"):
            with self.subTest(header=header):
                self.assertEqual(self.failure(BODY, {"mailxoft-signature": header}, SECRET).code, "invalid_signature")

    def test_refuses_a_timestamp_with_too_many_digits(self):
        for timestamp in ("1" * 16, "9" * 5000):
            with self.subTest(digits=len(timestamp)):
                header = f"t={timestamp},v1={'a' * 64}"
                self.assertEqual(self.failure(BODY, {"mailxoft-signature": header}, SECRET).code, "invalid_signature")

    def test_refuses_a_signed_body_that_is_not_an_event(self):
        for payload in ("hello", json.dumps({"hello": "world"})):
            with self.subTest(payload=payload):
                headers = {"mailxoft-signature": sign(payload)}
                self.assertEqual(self.failure(payload, headers, SECRET).code, "invalid_payload")

    def test_raises_a_value_error_when_the_secret_is_missing(self):
        with self.assertRaisesRegex(ValueError, "secret is required"):
            verify_webhook(BODY, {}, "")
