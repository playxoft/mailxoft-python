from mailxoft import MailxoftError

from .helpers import EMAIL, SENT, MailxoftTestCase, answer, api_error, network_error, timeout_error

STILL_RUNNING = answer(
    409, {"error": {"code": "idempotency_conflict", "message": "Still running.", "details": {"reason": "in_progress"}}}
)


class RetryTest(MailxoftTestCase):
    def catch(self, call):
        with self.assertRaises(MailxoftError) as caught:
            call()
        return caught.exception

    def test_waits_for_retry_after_on_429_then_retries_with_the_same_idempotency_key(self):
        api = self.answers(api_error(429, "rate_limited", {"Retry-After": "2"}), answer(200, SENT))
        self.assertEqual(self.client().emails.send(EMAIL), SENT)
        self.assertEqual(self.delays, [2])
        first, second = api.calls
        self.assertTrue(first.headers["idempotency-key"])
        self.assertEqual(second.headers["idempotency-key"], first.headers["idempotency-key"])

    def test_does_not_wait_for_a_retry_after_over_60_seconds(self):
        api = self.answers(api_error(429, "quota_exceeded_daily", {"Retry-After": "3600"}))
        err = self.catch(lambda: self.client().emails.send(EMAIL))
        self.assertEqual((err.code, err.retry_after), ("quota_exceeded_daily", 3600))
        self.assertEqual(len(api.calls), 1)

    def test_retries_5xx_with_exponential_backoff(self):
        api = self.answers(api_error(500, "internal_error"), api_error(502, "ses_error"), answer(200, {"id": "em_1"}))
        self.assertEqual(self.client().emails.get("em_1"), {"id": "em_1"})
        # Half the backoff with no jitter: 0.25 s, then 0.5 s.
        self.assertEqual(self.delays, [0.25, 0.5])
        self.assertEqual(len(api.calls), 3)

    def test_gives_up_after_max_retries_and_raises_the_last_error(self):
        api = self.answers(api_error(503, "internal_error"), api_error(503, "internal_error"))
        err = self.catch(lambda: self.client(max_retries=1).emails.get("em_1"))
        self.assertEqual((err.status, err.code), (503, "internal_error"))
        self.assertEqual(len(api.calls), 2)

    def test_does_not_retry_4xx_errors(self):
        api = self.answers(api_error(422, "validation_error"))
        self.assertEqual(self.catch(lambda: self.client().emails.send(EMAIL)).code, "validation_error")
        self.assertEqual(len(api.calls), 1)

    def test_does_not_retry_a_post_without_an_idempotency_key(self):
        api = self.answers(api_error(500, "internal_error"))
        err = self.catch(lambda: self.client().otp.verify(email="you@example.com", purpose="login", code="123456"))
        self.assertEqual(err.status, 500)
        self.assertEqual(len(api.calls), 1)

    def test_retries_an_otp_send_with_the_same_idempotency_key(self):
        otp = {"id": "otp_1", "expires_at": "2026-12-08T10:10:00.000Z"}
        api = self.answers(api_error(500, "internal_error"), answer(200, otp))
        result = self.client().otp.send(email="you@example.com", purpose="login", from_="Acme <no-reply@example.com>")
        self.assertEqual(result, otp)
        first, second = api.calls
        self.assertEqual(second.headers["idempotency-key"], first.headers["idempotency-key"])

    def test_uses_the_given_idempotency_key(self):
        api = self.answers(answer(200, SENT))
        self.client().emails.send(EMAIL, idempotency_key="order-1234-receipt")
        self.assertEqual(api.calls[0].headers["idempotency-key"], "order-1234-receipt")
        self.assertNotIn("idempotency_key", api.calls[0].body)

    def test_makes_a_new_key_for_each_call(self):
        api = self.answers(answer(200, SENT), answer(200, SENT))
        client = self.client()
        client.emails.send(EMAIL)
        client.emails.send(EMAIL)
        self.assertNotEqual(api.calls[0].headers["idempotency-key"], api.calls[1].headers["idempotency-key"])

    def test_retries_validate_which_changes_nothing(self):
        api = self.answers(api_error(500, "internal_error"), answer(200, {"email": "you@example.com", "valid": True}))
        self.assertTrue(self.client().validate("you@example.com")["valid"])
        self.assertEqual(len(api.calls), 2)

    def test_retries_network_errors_and_timeouts(self):
        api = self.answers(network_error(), timeout_error(), answer(200, SENT))
        self.assertEqual(self.client().emails.send(EMAIL), SENT)
        self.assertEqual(len(api.calls), 3)

    def test_max_retries_0_turns_retries_off(self):
        api = self.answers(api_error(500, "internal_error"))
        self.catch(lambda: self.client(max_retries=0).emails.get("em_1"))
        self.assertEqual(len(api.calls), 1)


class LostAnswerTest(MailxoftTestCase):
    def catch(self, call):
        with self.assertRaises(MailxoftError) as caught:
            call()
        return caught.exception

    def test_waits_while_the_first_try_is_still_running_then_gets_its_answer(self):
        api = self.answers(network_error(), STILL_RUNNING, STILL_RUNNING, answer(200, SENT))
        self.assertEqual(self.client(max_retries=1).emails.send(EMAIL), SENT)
        # 0.25 s after the network error, then the still-running backoff: 0.25 s, then 0.5 s.
        self.assertEqual(self.delays, [0.25, 0.25, 0.5])
        self.assertEqual(len({call.headers["idempotency-key"] for call in api.calls}), 1)

    def test_stops_waiting_after_a_bounded_number_of_tries(self):
        api = self.answers(network_error(), *[STILL_RUNNING] * 11)
        err = self.catch(lambda: self.client(max_retries=1).emails.send(EMAIL))
        self.assertEqual((err.status, err.code), (409, "idempotency_conflict"))
        # The first try, one normal retry, then 10 more while it was still running.
        self.assertEqual(len(api.calls), 12)

    def test_does_not_wait_on_a_still_running_409_when_no_answer_was_lost(self):
        api = self.answers(STILL_RUNNING)
        self.catch(lambda: self.client().emails.send(EMAIL, idempotency_key="order-1"))
        self.assertEqual(len(api.calls), 1)

    def test_does_not_retry_other_idempotency_conflicts(self):
        api = self.answers(network_error(), api_error(409, "idempotency_conflict"))
        self.assertEqual(self.catch(lambda: self.client().emails.send(EMAIL)).code, "idempotency_conflict")
        self.assertEqual(len(api.calls), 2)

    def test_cancel_succeeds_when_the_email_turns_out_to_be_canceled(self):
        api = self.answers(
            network_error(), api_error(409, "email_not_cancelable"), answer(200, {"id": "em_1", "status": "canceled"})
        )
        self.assertEqual(self.client().emails.cancel("em_1"), {"id": "em_1", "status": "canceled"})
        self.assertEqual([call.method for call in api.calls], ["DELETE", "DELETE", "GET"])

    def test_cancel_raises_when_the_email_was_not_canceled(self):
        api = self.answers(
            network_error(), api_error(409, "email_not_cancelable"), answer(200, {"id": "em_1", "status": "sent"})
        )
        self.assertEqual(self.catch(lambda: self.client().emails.cancel("em_1")).code, "email_not_cancelable")
        self.assertEqual(len(api.calls), 3)

    def test_cancel_does_not_look_up_the_email_when_no_answer_was_lost(self):
        api = self.answers(api_error(409, "email_not_cancelable"))
        self.catch(lambda: self.client().emails.cancel("em_1"))
        self.assertEqual(len(api.calls), 1)

    def test_delete_counts_not_found_as_done_after_a_lost_answer(self):
        api = self.answers(timeout_error(), api_error(404, "not_found"))
        self.assertEqual(self.client().contacts.delete("con_1"), {"id": "con_1", "deleted": True})
        self.assertEqual(len(api.calls), 2)

    def test_delete_raises_not_found_when_no_answer_was_lost(self):
        self.answers(api_error(404, "not_found"))
        self.assertEqual(self.catch(lambda: self.client().contacts.delete("con_1")).code, "not_found")
