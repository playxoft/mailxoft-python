"""One call per API operation: every operation of /v1/openapi.json, with its method, path, query and body."""

from datetime import datetime, timezone
from urllib.parse import parse_qs, urlsplit

from .helpers import EMAIL, MailxoftTestCase, answer

# The 70 operations of https://mail.playxoft.com/v1/openapi.json.
OPENAPI_OPERATIONS = {
    "POST /v1/emails", "GET /v1/emails", "POST /v1/emails/batch", "GET /v1/emails/{id}",
    "DELETE /v1/emails/{id}", "PATCH /v1/emails/{id}", "GET /v1/emails/{id}/opens", "GET /v1/emails/{id}/clicks",
    "POST /v1/otp/send", "POST /v1/otp/verify", "POST /v1/magic-links/send", "POST /v1/magic-links/verify",
    "POST /v1/validate", "GET /v1/analytics",
    "GET /v1/domains", "POST /v1/domains", "GET /v1/domains/{id}", "DELETE /v1/domains/{id}",
    "POST /v1/domains/{id}/verify", "POST /v1/domains/{id}/auto-dns",
    "GET /v1/templates", "POST /v1/templates", "GET /v1/templates/{id}", "PATCH /v1/templates/{id}",
    "DELETE /v1/templates/{id}", "POST /v1/templates/{id}/render",
    "GET /v1/audiences", "POST /v1/audiences", "GET /v1/audiences/{id}", "PATCH /v1/audiences/{id}",
    "DELETE /v1/audiences/{id}", "POST /v1/audiences/{id}/contacts", "DELETE /v1/audiences/{id}/contacts/{contact_id}",
    "GET /v1/contacts", "POST /v1/contacts", "POST /v1/contacts/bulk", "GET /v1/contacts/{id}",
    "PATCH /v1/contacts/{id}", "DELETE /v1/contacts/{id}", "POST /v1/contacts/{id}/unsubscribe",
    "POST /v1/contacts/{id}/resubscribe",
    "GET /v1/broadcasts", "POST /v1/broadcasts", "GET /v1/broadcasts/{id}", "PATCH /v1/broadcasts/{id}",
    "DELETE /v1/broadcasts/{id}", "POST /v1/broadcasts/{id}/send", "POST /v1/broadcasts/{id}/cancel",
    "GET /v1/webhooks", "POST /v1/webhooks", "GET /v1/webhooks/{id}", "PATCH /v1/webhooks/{id}",
    "DELETE /v1/webhooks/{id}", "POST /v1/webhooks/{id}/rotate-secret", "POST /v1/webhooks/{id}/test",
    "GET /v1/webhooks/{id}/deliveries", "GET /v1/webhooks/{id}/deliveries/{delivery_id}",
    "POST /v1/webhooks/{id}/deliveries/{delivery_id}/retry",
    "GET /v1/suppressions", "POST /v1/suppressions", "GET /v1/suppressions/{id}", "DELETE /v1/suppressions/{id}",
    "GET /v1/inbound/addresses", "POST /v1/inbound/addresses", "GET /v1/inbound/addresses/{id}",
    "PATCH /v1/inbound/addresses/{id}", "DELETE /v1/inbound/addresses/{id}",
    "GET /v1/inbound/emails", "GET /v1/inbound/emails/{id}", "POST /v1/inbound/emails/{id}/read",
}

FROM = "Acme <no-reply@example.com>"
CHRISTMAS = datetime(2026, 12, 24, 9, 0, tzinfo=timezone.utc)

# (operation, call, path, query, body). A body of None means no body is sent.
CASES = [
    # Emails
    ("POST /v1/emails", lambda c: c.emails.send(EMAIL), "/v1/emails", {}, EMAIL),
    ("GET /v1/emails", lambda c: c.emails.list(status="sent"), "/v1/emails", {"status": "sent"}, None),
    ("POST /v1/emails/batch", lambda c: c.emails.batch([EMAIL, EMAIL]), "/v1/emails/batch", {}, [EMAIL, EMAIL]),
    ("GET /v1/emails/{id}", lambda c: c.emails.get("em_1"), "/v1/emails/em_1", {}, None),
    ("DELETE /v1/emails/{id}", lambda c: c.emails.cancel("em_1"), "/v1/emails/em_1", {}, None),
    ("PATCH /v1/emails/{id}", lambda c: c.emails.reschedule("em_1", CHRISTMAS), "/v1/emails/em_1", {},
     {"scheduled_at": "2026-12-24T09:00:00+00:00"}),
    ("GET /v1/emails/{id}/opens", lambda c: c.emails.opens("em_1", limit=10), "/v1/emails/em_1/opens", {"limit": "10"}, None),
    ("GET /v1/emails/{id}/clicks", lambda c: c.emails.clicks("em_1"), "/v1/emails/em_1/clicks", {}, None),
    # OTP, magic links, validation, analytics
    ("POST /v1/otp/send", lambda c: c.otp.send(email="you@example.com", purpose="login", from_=FROM), "/v1/otp/send", {},
     {"email": "you@example.com", "purpose": "login", "from": FROM}),
    ("POST /v1/otp/verify", lambda c: c.otp.verify(email="you@example.com", purpose="login", code="482913"),
     "/v1/otp/verify", {}, {"email": "you@example.com", "purpose": "login", "code": "482913"}),
    ("POST /v1/magic-links/send",
     lambda c: c.magic_links.send(email="you@example.com", purpose="login", redirect_url="https://example.com/cb", from_=FROM),
     "/v1/magic-links/send", {},
     {"email": "you@example.com", "purpose": "login", "redirect_url": "https://example.com/cb", "from": FROM}),
    ("POST /v1/magic-links/verify", lambda c: c.magic_links.verify(token="tok", purpose="login"), "/v1/magic-links/verify",
     {}, {"token": "tok", "purpose": "login"}),
    ("POST /v1/validate", lambda c: c.validate("you@example.com"), "/v1/validate", {}, {"email": "you@example.com"}),
    ("GET /v1/analytics", lambda c: c.analytics.get(from_="2026-12-01", to="2026-12-07", group_by="day"), "/v1/analytics",
     {"from": "2026-12-01", "to": "2026-12-07", "group_by": "day"}, None),
    # Domains
    ("GET /v1/domains", lambda c: c.domains.list(), "/v1/domains", {}, None),
    ("POST /v1/domains", lambda c: c.domains.create(name="example.com"), "/v1/domains", {}, {"name": "example.com"}),
    ("GET /v1/domains/{id}", lambda c: c.domains.get("dom_1"), "/v1/domains/dom_1", {}, None),
    ("DELETE /v1/domains/{id}", lambda c: c.domains.delete("dom_1"), "/v1/domains/dom_1", {}, None),
    ("POST /v1/domains/{id}/verify", lambda c: c.domains.verify("dom_1"), "/v1/domains/dom_1/verify", {}, None),
    ("POST /v1/domains/{id}/auto-dns", lambda c: c.domains.auto_dns("dom_1"), "/v1/domains/dom_1/auto-dns", {}, None),
    # Templates
    ("GET /v1/templates", lambda c: c.templates.list(limit=5), "/v1/templates", {"limit": "5"}, None),
    ("POST /v1/templates", lambda c: c.templates.create(name="Welcome", subject="Hi {{name}}", html="<p>Hi</p>"),
     "/v1/templates", {}, {"name": "Welcome", "subject": "Hi {{name}}", "html": "<p>Hi</p>"}),
    ("GET /v1/templates/{id}", lambda c: c.templates.get("welcome"), "/v1/templates/welcome", {}, None),
    ("PATCH /v1/templates/{id}", lambda c: c.templates.update("welcome", subject="Hello", base_version=2),
     "/v1/templates/welcome", {}, {"subject": "Hello", "base_version": 2}),
    ("DELETE /v1/templates/{id}", lambda c: c.templates.delete("welcome"), "/v1/templates/welcome", {}, None),
    ("POST /v1/templates/{id}/render", lambda c: c.templates.render("welcome", variables={"name": "Ada"}),
     "/v1/templates/welcome/render", {}, {"variables": {"name": "Ada"}}),
    # Audiences
    ("GET /v1/audiences", lambda c: c.audiences.list(), "/v1/audiences", {}, None),
    ("POST /v1/audiences", lambda c: c.audiences.create(name="Newsletter"), "/v1/audiences", {}, {"name": "Newsletter"}),
    ("GET /v1/audiences/{id}", lambda c: c.audiences.get("aud_1"), "/v1/audiences/aud_1", {}, None),
    ("PATCH /v1/audiences/{id}", lambda c: c.audiences.update("aud_1", name="News"), "/v1/audiences/aud_1", {},
     {"name": "News"}),
    ("DELETE /v1/audiences/{id}", lambda c: c.audiences.delete("aud_1"), "/v1/audiences/aud_1", {}, None),
    ("POST /v1/audiences/{id}/contacts", lambda c: c.audiences.add_contacts("aud_1", emails=["you@example.com"]),
     "/v1/audiences/aud_1/contacts", {}, {"emails": ["you@example.com"]}),
    ("DELETE /v1/audiences/{id}/contacts/{contact_id}", lambda c: c.audiences.remove_contact("aud_1", "you@example.com"),
     "/v1/audiences/aud_1/contacts/you%40example.com", {}, None),
    # Contacts
    ("GET /v1/contacts", lambda c: c.contacts.list(status="subscribed", q="ada"), "/v1/contacts",
     {"status": "subscribed", "q": "ada"}, None),
    ("POST /v1/contacts", lambda c: c.contacts.create(email="you@example.com", first_name="Ada"), "/v1/contacts", {},
     {"email": "you@example.com", "first_name": "Ada"}),
    ("POST /v1/contacts/bulk", lambda c: c.contacts.bulk(contacts=[{"email": "you@example.com"}], on_duplicate="skip"),
     "/v1/contacts/bulk", {}, {"contacts": [{"email": "you@example.com"}], "on_duplicate": "skip"}),
    ("GET /v1/contacts/{id}", lambda c: c.contacts.get("con_1"), "/v1/contacts/con_1", {}, None),
    ("PATCH /v1/contacts/{id}", lambda c: c.contacts.update("con_1", fields={"plan": "pro"}), "/v1/contacts/con_1", {},
     {"fields": {"plan": "pro"}}),
    ("DELETE /v1/contacts/{id}", lambda c: c.contacts.delete("con_1"), "/v1/contacts/con_1", {}, None),
    ("POST /v1/contacts/{id}/unsubscribe", lambda c: c.contacts.unsubscribe("con_1", audience_id="aud_1"),
     "/v1/contacts/con_1/unsubscribe", {}, {"audience_id": "aud_1"}),
    ("POST /v1/contacts/{id}/resubscribe", lambda c: c.contacts.resubscribe("con_1"), "/v1/contacts/con_1/resubscribe",
     {}, {}),
    # Broadcasts
    ("GET /v1/broadcasts", lambda c: c.broadcasts.list(), "/v1/broadcasts", {}, None),
    ("POST /v1/broadcasts", lambda c: c.broadcasts.create(name="December news", from_=FROM), "/v1/broadcasts", {},
     {"name": "December news", "from": FROM}),
    ("GET /v1/broadcasts/{id}", lambda c: c.broadcasts.get("bc_1"), "/v1/broadcasts/bc_1", {}, None),
    ("PATCH /v1/broadcasts/{id}", lambda c: c.broadcasts.update("bc_1", template_id=None), "/v1/broadcasts/bc_1", {},
     {"template_id": None}),
    ("DELETE /v1/broadcasts/{id}", lambda c: c.broadcasts.delete("bc_1"), "/v1/broadcasts/bc_1", {}, None),
    ("POST /v1/broadcasts/{id}/send", lambda c: c.broadcasts.schedule("bc_1", CHRISTMAS), "/v1/broadcasts/bc_1/send", {},
     {"scheduled_at": "2026-12-24T09:00:00+00:00"}),
    ("POST /v1/broadcasts/{id}/cancel", lambda c: c.broadcasts.cancel("bc_1"), "/v1/broadcasts/bc_1/cancel", {}, None),
    # Webhook endpoints
    ("GET /v1/webhooks", lambda c: c.webhooks.list(), "/v1/webhooks", {}, None),
    ("POST /v1/webhooks", lambda c: c.webhooks.create(url="https://example.com/hook", events=["email.bounced"]),
     "/v1/webhooks", {}, {"url": "https://example.com/hook", "events": ["email.bounced"]}),
    ("GET /v1/webhooks/{id}", lambda c: c.webhooks.get("whe_1"), "/v1/webhooks/whe_1", {}, None),
    ("PATCH /v1/webhooks/{id}", lambda c: c.webhooks.update("whe_1", enabled=False), "/v1/webhooks/whe_1", {},
     {"enabled": False}),
    ("DELETE /v1/webhooks/{id}", lambda c: c.webhooks.delete("whe_1"), "/v1/webhooks/whe_1", {}, None),
    ("POST /v1/webhooks/{id}/rotate-secret", lambda c: c.webhooks.rotate_secret("whe_1"),
     "/v1/webhooks/whe_1/rotate-secret", {}, None),
    ("POST /v1/webhooks/{id}/test", lambda c: c.webhooks.test("whe_1"), "/v1/webhooks/whe_1/test", {}, None),
    ("GET /v1/webhooks/{id}/deliveries", lambda c: c.webhooks.deliveries("whe_1", status="failed"),
     "/v1/webhooks/whe_1/deliveries", {"status": "failed"}, None),
    ("GET /v1/webhooks/{id}/deliveries/{delivery_id}", lambda c: c.webhooks.delivery("whe_1", "whd_1"),
     "/v1/webhooks/whe_1/deliveries/whd_1", {}, None),
    ("POST /v1/webhooks/{id}/deliveries/{delivery_id}/retry", lambda c: c.webhooks.retry_delivery("whe_1", "whd_1"),
     "/v1/webhooks/whe_1/deliveries/whd_1/retry", {}, None),
    # Suppressions
    ("GET /v1/suppressions", lambda c: c.suppressions.list(reason="manual"), "/v1/suppressions", {"reason": "manual"}, None),
    ("POST /v1/suppressions", lambda c: c.suppressions.add(emails=["you@example.com"], note="Asked by phone"),
     "/v1/suppressions", {}, {"emails": ["you@example.com"], "note": "Asked by phone"}),
    ("GET /v1/suppressions/{id}", lambda c: c.suppressions.get("you@example.com"), "/v1/suppressions/you%40example.com",
     {}, None),
    ("DELETE /v1/suppressions/{id}", lambda c: c.suppressions.remove("sup_1"), "/v1/suppressions/sup_1", {}, None),
    # Inbound
    ("GET /v1/inbound/addresses", lambda c: c.inbound.addresses.list(), "/v1/inbound/addresses", {}, None),
    ("POST /v1/inbound/addresses", lambda c: c.inbound.addresses.create(address="support@inbound.example.com"),
     "/v1/inbound/addresses", {}, {"address": "support@inbound.example.com"}),
    ("GET /v1/inbound/addresses/{id}", lambda c: c.inbound.addresses.get("ina_1"), "/v1/inbound/addresses/ina_1", {}, None),
    ("PATCH /v1/inbound/addresses/{id}", lambda c: c.inbound.addresses.update("ina_1", forward_to=None),
     "/v1/inbound/addresses/ina_1", {}, {"forward_to": None}),
    ("DELETE /v1/inbound/addresses/{id}", lambda c: c.inbound.addresses.delete("ina_1"), "/v1/inbound/addresses/ina_1",
     {}, None),
    ("GET /v1/inbound/emails", lambda c: c.inbound.emails.list(unread=True), "/v1/inbound/emails", {"unread": "true"}, None),
    ("GET /v1/inbound/emails/{id}", lambda c: c.inbound.emails.get("inm_1"), "/v1/inbound/emails/inm_1", {}, None),
    ("POST /v1/inbound/emails/{id}/read", lambda c: c.inbound.emails.mark_read("inm_1"), "/v1/inbound/emails/inm_1/read",
     {}, None),
]

# The calls that always carry an Idempotency-Key header.
KEYED = {"POST /v1/emails", "POST /v1/emails/batch", "POST /v1/otp/send", "POST /v1/magic-links/send"}


class ResourceTest(MailxoftTestCase):
    def test_every_openapi_operation_has_a_call(self):
        self.assertEqual(len(OPENAPI_OPERATIONS), 70)
        self.assertEqual({case[0] for case in CASES}, OPENAPI_OPERATIONS)

    def test_each_call_sends_the_right_request(self):
        for operation, call, path, query, body in CASES:
            with self.subTest(operation=operation):
                self.api.calls.clear()
                self.api.responders[:] = [answer(200, {"ok": True})]
                self.assertEqual(call(self.client()), {"ok": True})

                sent = self.api.calls[0]
                url = urlsplit(sent.url)
                self.assertEqual(sent.method, operation.split(" ")[0])
                self.assertEqual(url.path, path)
                self.assertEqual({name: values[0] for name, values in parse_qs(url.query).items()}, query)
                self.assertEqual(sent.body, body)
                self.assertEqual("idempotency-key" in sent.headers, operation in KEYED)

    def test_otp_is_valid_returns_a_bool(self):
        self.answers(answer(200, {"valid": False, "reason": "expired"}))
        self.assertIs(self.client().otp.is_valid(email="you@example.com", purpose="login", code="1"), False)

    def test_webhooks_verify_is_on_the_client_too(self):
        from mailxoft import MailxoftWebhookError

        with self.assertRaises(MailxoftWebhookError) as caught:
            self.client().webhooks.verify("{}", {}, "whsec_test")
        self.assertEqual(caught.exception.code, "missing_signature")
