import pickle
from datetime import date, datetime, timedelta, timezone

from mailxoft import MailxoftError, __version__

from .helpers import (
    EMAIL,
    SENT,
    TEST_KEY,
    MailxoftTestCase,
    answer,
    api_error,
    network_error,
    raw,
    timeout_error,
)


class RequestTest(MailxoftTestCase):
    def test_sends_the_key_as_a_bearer_token_with_json_headers(self):
        api = self.answers(answer(200, SENT))
        self.client().emails.send(EMAIL)
        call = api.calls[0]
        self.assertEqual(call.method, "POST")
        self.assertEqual(call.url, "https://mail.example.com/v1/emails")
        self.assertEqual(call.headers["authorization"], f"Bearer {TEST_KEY}")
        self.assertEqual(call.headers["accept"], "application/json")
        self.assertEqual(call.headers["content-type"], "application/json")
        self.assertEqual(call.headers["user-agent"], f"mailxoft-python/{__version__}")
        self.assertEqual(call.timeout, 30.0)

    def test_sends_no_body_and_no_content_type_on_a_get(self):
        api = self.answers(answer(200, {"id": "em_1"}))
        self.client().emails.get("em_1")
        self.assertIsNone(api.calls[0].raw_body)
        self.assertNotIn("content-type", api.calls[0].headers)

    def test_encodes_the_body_as_json(self):
        api = self.answers(answer(200, SENT))
        when = datetime(2026, 12, 10, 9, 0, tzinfo=timezone(timedelta(hours=5, minutes=30)))
        self.client().emails.send(
            from_="Acme <no-reply@example.com>",
            to=["you@example.com"],
            subject="Café",
            html="<p>Hi</p>",
            tags={"type": "welcome"},
            scheduled_at=when,
        )
        self.assertEqual(
            api.calls[0].body,
            {
                "from": "Acme <no-reply@example.com>",
                "to": ["you@example.com"],
                "subject": "Café",
                "html": "<p>Hi</p>",
                "tags": {"type": "welcome"},
                "scheduled_at": "2026-12-10T09:00:00+05:30",
            },
        )

    def test_accepts_a_dict_and_keyword_arguments_together(self):
        api = self.answers(answer(200, SENT))
        self.client().emails.send({"from": "Acme <no-reply@example.com>", "to": "you@example.com"}, subject="Hi", text="Hi")
        self.assertEqual(
            api.calls[0].body,
            {"from": "Acme <no-reply@example.com>", "to": "you@example.com", "subject": "Hi", "text": "Hi"},
        )

    def test_keeps_none_in_a_body_so_it_can_clear_a_field(self):
        api = self.answers(answer(200, {"id": "aud_1"}))
        self.client().audiences.update("aud_1", description=None)
        self.assertEqual(api.calls[0].body, {"description": None})

    def test_refuses_a_datetime_without_a_time_zone(self):
        with self.assertRaisesRegex(ValueError, "datetime with a time zone"):
            self.client().emails.reschedule("em_1", datetime(2026, 12, 10, 9, 0))

    def test_encodes_query_values(self):
        api = self.answers(answer(200, {"data": [], "next_cursor": None}))
        self.client().emails.list(status="bounced", tag="type:auth", from_date=date(2026, 12, 1), opened=True,
                                  clicked=False, limit=20, cursor=None)
        self.assertEqual(
            api.calls[0].url,
            "https://mail.example.com/v1/emails?status=bounced&tag=type%3Aauth&from_date=2026-12-01"
            "&opened=true&clicked=false&limit=20",
        )

    def test_encodes_ids_in_the_path(self):
        api = self.answers(answer(200, {"id": "con_1"}))
        self.client().contacts.get("ada+news@example.com")
        self.assertEqual(api.calls[0].url, "https://mail.example.com/v1/contacts/ada%2Bnews%40example.com")

    def test_refuses_an_empty_id_before_calling_the_api(self):
        client = self.client()
        for call in (
            lambda: client.emails.get(""),
            lambda: client.contacts.get("  "),
            lambda: client.templates.delete(None),
            lambda: client.audiences.remove_contact("aud_1", ""),
            lambda: client.webhooks.delivery("whe_1", ""),
        ):
            with self.assertRaisesRegex(ValueError, "the ID is empty"):
                call()
        self.assertEqual(self.api.calls, [])

    def test_returns_none_for_an_empty_success_body(self):
        self.answers(raw(204, ""))
        self.assertIsNone(self.client().emails.get("em_1"))


class ErrorTest(MailxoftTestCase):
    def catch(self, call):
        with self.assertRaises(MailxoftError) as caught:
            call()
        return caught.exception

    def test_maps_the_error_body_and_headers(self):
        details = [{"index": 1, "path": "to", "message": "Use you@example.com."}]
        self.answers(api_error(422, "validation_error", {"x-request-id": "req_123"}, details))
        err = self.catch(lambda: self.client().emails.send(EMAIL))
        self.assertEqual(err.status, 422)
        self.assertEqual(err.code, "validation_error")
        self.assertEqual(err.message, "Error validation_error")
        self.assertEqual(str(err), "Error validation_error")
        self.assertEqual(err.docs, "/docs/errors#validation_error")
        self.assertEqual(err.details, details)
        self.assertEqual(err.request_id, "req_123")
        self.assertIsNone(err.retry_after)

    def test_falls_back_to_cf_ray_for_the_request_id_and_reads_retry_after(self):
        self.answers(api_error(429, "quota_exceeded_daily", {"cf-ray": "abc-LHR", "Retry-After": "3600"}))
        err = self.catch(lambda: self.client().emails.send(EMAIL))
        self.assertEqual((err.code, err.request_id, err.retry_after), ("quota_exceeded_daily", "abc-LHR", 3600))

    def test_passes_unknown_codes_through(self):
        self.answers(api_error(400, "some_new_code"))
        self.assertEqual(self.catch(lambda: self.client().emails.get("em_1")).code, "some_new_code")

    def test_reports_an_html_error_page_as_unexpected_response(self):
        self.answers(raw(404, "<html>Not here</html>", {"Content-Type": "text/html"}))
        err = self.catch(lambda: self.client().emails.get("em_1"))
        self.assertEqual((err.status, err.code, err.docs), (404, "unexpected_response", ""))

    def test_reports_a_success_that_is_not_json_as_unexpected_response(self):
        self.answers(raw(200, "OK"))
        err = self.catch(lambda: self.client().emails.get("em_1"))
        self.assertEqual((err.status, err.code), (200, "unexpected_response"))

    def test_reports_a_network_error_with_status_0(self):
        self.answers(network_error())
        err = self.catch(lambda: self.client(max_retries=0).emails.get("em_1"))
        self.assertEqual((err.status, err.code), (0, "network_error"))
        self.assertIn("Could not reach Mailxoft", err.message)

    def test_reports_a_timeout_with_status_0(self):
        self.answers(timeout_error())
        err = self.catch(lambda: self.client(max_retries=0, timeout=5).emails.get("em_1"))
        self.assertEqual((err.status, err.code), (0, "timeout"))
        self.assertEqual(err.message, "No answer from Mailxoft within 5 seconds.")

    def test_can_be_pickled(self):
        self.answers(api_error(409, "conflict", {"x-request-id": "req_1"}))
        err = self.catch(lambda: self.client().templates.update("welcome", name="Hi"))
        copy = pickle.loads(pickle.dumps(err))
        self.assertEqual((copy.status, copy.code, copy.message, copy.request_id), (409, "conflict", "Error conflict", "req_1"))
