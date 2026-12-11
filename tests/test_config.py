import os

from mailxoft import DEFAULT_BASE_URL, Mailxoft

from .helpers import LIVE_KEY, SENT, TEST_KEY, MailxoftTestCase, answer


class ConfigTest(MailxoftTestCase):
    def first_call(self, *args, **options):
        api = self.answers(answer(200, SENT))
        Mailxoft(*args, **options).emails.send(from_="hello@example.com", to="you@example.com", subject="Hi", text="Hi")
        return api.calls[0]

    def test_default_base_url_is_the_hosted_mailxoft(self):
        self.assertEqual(DEFAULT_BASE_URL, "https://mail.playxoft.com")

    def test_reads_the_key_from_the_environment_and_uses_the_hosted_mailxoft(self):
        os.environ["MAILXOFT_API_KEY"] = TEST_KEY
        call = self.first_call()
        self.assertEqual(call.url, "https://mail.playxoft.com/v1/emails")
        self.assertEqual(call.headers["authorization"], f"Bearer {TEST_KEY}")

    def test_reads_a_self_hosted_url_from_the_environment(self):
        os.environ["MAILXOFT_API_KEY"] = TEST_KEY
        os.environ["MAILXOFT_API_URL"] = "https://mail.example.com/v1/"
        self.assertEqual(self.first_call().url, "https://mail.example.com/v1/emails")

    def test_prefers_the_arguments_over_the_environment(self):
        os.environ["MAILXOFT_API_KEY"] = TEST_KEY
        os.environ["MAILXOFT_API_URL"] = "https://env.example.com"
        call = self.first_call(api_key=LIVE_KEY, base_url="https://mail.example.com")
        self.assertEqual(call.url, "https://mail.example.com/v1/emails")
        self.assertEqual(call.headers["authorization"], f"Bearer {LIVE_KEY}")

    def test_takes_the_key_as_the_first_argument(self):
        self.assertEqual(self.first_call(LIVE_KEY).headers["authorization"], f"Bearer {LIVE_KEY}")

    def test_treats_empty_arguments_and_variables_as_not_set(self):
        os.environ["MAILXOFT_API_KEY"] = f"  {TEST_KEY}\n"
        os.environ["MAILXOFT_API_URL"] = ""
        call = self.first_call(api_key="", base_url=None)
        self.assertEqual(call.url, "https://mail.playxoft.com/v1/emails")
        self.assertEqual(call.headers["authorization"], f"Bearer {TEST_KEY}")

    def test_normalizes_the_base_url(self):
        for given in ("https://mail.example.com", "https://mail.example.com/", "https://mail.example.com/v1",
                      "https://mail.example.com/v1/", " https://mail.example.com// "):
            with self.subTest(given=given):
                self.assertEqual(Mailxoft(TEST_KEY, base_url=given)._http._base_url, "https://mail.example.com")

    def test_refuses_a_base_url_that_is_not_a_full_url_without_repeating_it(self):
        for given in ("acme.test", "ftp://acme.test", "https://:443", "http://[::1"):
            with self.subTest(given=given):
                with self.assertRaisesRegex(ValueError, "is not a full URL") as caught:
                    Mailxoft(TEST_KEY, base_url=given)
                self.assertNotIn(given, str(caught.exception))

    def test_says_when_the_key_and_url_variables_look_swapped(self):
        os.environ["MAILXOFT_API_URL"] = LIVE_KEY
        with self.assertRaisesRegex(ValueError, "not swapped") as caught:
            Mailxoft(TEST_KEY)
        self.assertNotIn(LIVE_KEY, str(caught.exception))

    def test_allows_plain_http_only_for_localhost(self):
        for given in ("http://localhost:8787", "http://LOCALHOST", "http://127.0.0.1:8787", "http://[::1]:8787"):
            with self.subTest(given=given):
                self.assertEqual(Mailxoft(TEST_KEY, base_url=given)._http._base_url, given)
        for given in ("http://mail.example.com", "http://localhost.example.com", "http://10.0.0.1"):
            with self.subTest(given=given):
                with self.assertRaisesRegex(ValueError, "must start with https://") as caught:
                    Mailxoft(TEST_KEY, base_url=given)
                self.assertNotIn(given, str(caught.exception))

    def test_explains_a_missing_key(self):
        with self.assertRaisesRegex(ValueError, r"^Mailxoft: no API key\. Set the MAILXOFT_API_KEY environment variable"):
            Mailxoft()

    def test_explains_a_key_that_does_not_look_right(self):
        cases = [
            ("sk_live_123", r"Keys start with mx_live_ or mx_test_\.$"),
            (f"Bearer {LIVE_KEY}", 'Leave out "Bearer "'),
            ("whsec_abc123", "webhook signing secret"),
            (f'"{LIVE_KEY}"', "Remove the quotes"),
        ]
        for key, message in cases:
            with self.subTest(key=key[:8]):
                with self.assertRaisesRegex(ValueError, message):
                    Mailxoft(key)

    def test_never_puts_the_key_in_the_message(self):
        secret = "sk_live_super_secret_value"
        with self.assertRaises(ValueError) as caught:
            Mailxoft(secret)
        self.assertIn("does not look right", str(caught.exception))
        self.assertNotIn(secret, str(caught.exception))

    def test_never_shows_the_key_in_repr(self):
        client = Mailxoft(LIVE_KEY)
        self.assertNotIn(LIVE_KEY, repr(client))
        self.assertNotIn(LIVE_KEY, repr(client.emails))
