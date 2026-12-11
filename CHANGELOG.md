# Changelog

All notable changes to the `mailxoft` Python package. The version follows [semantic versioning](https://semver.org).

## 0.1.0 (not published yet)

The first release.

- `Mailxoft()` reads the API key from `MAILXOFT_API_KEY` and the host from `MAILXOFT_API_URL`, else uses the hosted Mailxoft at `https://mail.playxoft.com`. Clear errors when the key is missing or does not start with `mx_live_` or `mx_test_`; the key is never put in a message.
- The base URL must use `https://`. Plain `http://` only works for `localhost`, `127.0.0.1` and `[::1]`, so a typo never sends the key unencrypted.
- Every API operation: emails (send, batch, schedule, list, get, reschedule, cancel, opens and clicks), OTP codes, magic links, address validation, analytics, domains, templates, audiences, contacts, broadcasts, webhook endpoints, suppressions and inbound email.
- Pass fields as keyword arguments (`from_=` for `from`) or as a dict.
- `list_all` on every list walks every page.
- `verify_webhook` checks the `Mailxoft-Signature` header of a webhook and returns the event.
- `MailxoftError` with `status`, `code`, `message`, `docs`, `details`, `request_id` and `retry_after`.
- Retries with backoff for 429, 5xx, network errors and timeouts, and an `Idempotency-Key` on every send so retries never send twice.
- Standard library only, typed (`py.typed`), Python 3.10 and newer.
