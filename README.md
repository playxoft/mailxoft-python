# Mailxoft Python SDK

The Python library for the [Mailxoft](https://mail.playxoft.com) email API. It uses the standard library only (no dependencies), is fully typed, and runs on Python 3.10 and newer.

## Install

Install from GitHub:

```bash
pip install git+https://github.com/playxoft/mailxoft-python
```

A package on PyPI is coming soon.

## Quick start

Create an API key in the Mailxoft dashboard (**API keys**) and set it as `MAILXOFT_API_KEY`. Then:

```python
from mailxoft import Mailxoft

client = Mailxoft()

email = client.emails.send(
    from_="Acme <hello@example.com>",
    to=["you@example.com"],
    subject="Hello from Acme",
    html="<p>It works.</p>",
)
print(email["id"])
```

`from` is a reserved word in Python, so pass it as `from_` and the SDK sends it as `from`. You can also pass a dict that uses the API's field names:

```python
client.emails.send({"from": "Acme <hello@example.com>", "to": "you@example.com", "subject": "Hi", "text": "Hi"})
```

Every call works both ways, and answers are plain dicts with the same keys as the API's JSON. The `mailxoft.types` module has a `TypedDict` for each of them.

A test key (`mx_test_...`) runs every check and logs the email, but never sends it. It also accepts a `from` address on a domain you have not verified yet, and lists what a live key would refuse in `email["warnings"]`.

## Examples

### Domains

```python
domain = client.domains.create(name="example.com")
for record in domain["records"]:
    print(record["type"], record["name"], record["value"])

# Once the records are in your DNS:
domain = client.domains.verify(domain["id"])
print(domain["status"])  # "verified"
```

### Templates with data

```python
template = client.templates.create(
    name="Welcome",
    subject="Welcome, {{first_name}}",
    html="<p>Hi {{first_name}}, thanks for joining Acme.</p>",
)

preview = client.templates.render(template["slug"], variables={"first_name": "Ada"})

client.emails.send(
    from_="Acme <hello@example.com>",
    to="ada@example.com",
    template=template["slug"],
    variables={"first_name": "Ada"},
)
```

### Contacts and broadcasts

```python
from datetime import datetime, timezone

audience = client.audiences.create(name="Newsletter")
client.contacts.create(email="ada@example.com", first_name="Ada", audience_ids=[audience["id"]])

draft = client.broadcasts.create(
    name="December news",
    from_="Acme <news@example.com>",
    subject="December at Acme",
    html="<p>Hi {{first_name}}, here is what is new.</p>",
    audience_id=audience["id"],
)
client.broadcasts.schedule(draft["id"], datetime(2026, 12, 24, 9, 0, tzinfo=timezone.utc))
```

### Inbound email

```python
client.inbound.addresses.create(address="support@inbound.example.com", forward_to="team@example.com")

for message in client.inbound.emails.list_all(unread=True):
    full = client.inbound.emails.get(message["id"])
    print(full["from"], full["subject"], full["text"])
    client.inbound.emails.mark_read(message["id"])
```

### Webhooks

Create an endpoint and keep its secret (it is shown only once):

```python
endpoint = client.webhooks.create(url="https://example.com/webhooks/mailxoft", events=["email.bounced", "email.received"])
secret = endpoint["secret"]  # whsec_...
```

Check every request with `verify_webhook`. Pass the raw body, before any JSON parsing. It works with any headers object (Flask, Django, FastAPI or a plain dict) and needs no API key. With Flask:

```python
import os
from flask import Flask, request
from mailxoft import MailxoftWebhookError, verify_webhook

app = Flask(__name__)

@app.post("/webhooks/mailxoft")
def mailxoft_webhook():
    try:
        event = verify_webhook(request.get_data(), request.headers, os.environ["MAILXOFT_WEBHOOK_SECRET"])
    except MailxoftWebhookError:
        return "Invalid signature", 400

    if event["type"] == "email.bounced":
        print("Bounced:", event["data"]["to"])
    return "", 204
```

It refuses signatures more than 5 minutes old (`tolerance=300`). The event `id` stays the same on retries, so use it to drop duplicates.

## Pagination

`list` returns one page, `{"data": [...], "next_cursor": ...}`. `list_all` walks every page for you and fetches the next one only when the loop needs it:

```python
page = client.emails.list(status="bounced", limit=50)

for contact in client.contacts.list_all(audience_id="aud_...", status="subscribed"):
    print(contact["email"])
```

## Idempotency and retries

`emails.send`, `emails.batch`, `otp.send` and `magic_links.send` always send an `Idempotency-Key` header, so a retry never sends twice. Pass your own key to make your code safe to run twice too:

```python
client.emails.send(email, idempotency_key=f"receipt-{order_id}")
```

The SDK retries 429 and 5xx answers, network errors and timeouts up to `max_retries` times with backoff, and waits for `Retry-After` when the API sends it. It only retries a POST when that cannot do the work twice.

## Errors

Every failed call raises `MailxoftError`:

```python
from mailxoft import MailxoftError

try:
    client.emails.send(from_="Acme <hello@example.com>", to="you@example.com", subject="Hi", text="Hi")
except MailxoftError as err:
    print(err.status, err.code, err.message, err.docs)
    if err.code == "domain_not_verified":
        print("Verify example.com in the dashboard first.")
```

| Attribute | |
|---|---|
| `status` | The HTTP status, or `0` when no answer arrived. |
| `code` | The API error code, e.g. `validation_error`, `rate_limited`. The SDK adds `network_error`, `timeout` and `unexpected_response`. |
| `message` | A readable explanation. |
| `docs` | Where the docs explain this code. |
| `details` | Extra information, e.g. each validation problem. |
| `request_id` | Include it when you contact support. |
| `retry_after` | Seconds to wait, from the `Retry-After` header. |

## Configuration

```python
client = Mailxoft(
    api_key="mx_live_...",               # Default: MAILXOFT_API_KEY
    base_url="https://mail.example.com",  # Default: MAILXOFT_API_URL, else https://mail.playxoft.com
    timeout=30,                           # Seconds per attempt
    max_retries=2,                        # 0 turns retries off
)
```

Running your own Mailxoft? Pass its address as `base_url` or set `MAILXOFT_API_URL`. It must use `https://`; plain `http://` only works for `localhost`, `127.0.0.1` and `[::1]`. Keep your API key on the server: anyone who has it can send email as you.

## Everything else

| | Methods |
|---|---|
| `client.emails` | `send`, `batch`, `get`, `list`, `list_all`, `opens`, `clicks`, `update`, `reschedule`, `cancel` |
| `client.otp` | `send`, `verify`, `is_valid` |
| `client.magic_links` | `send`, `verify` |
| `client.validate(email)` | Syntax, MX records, disposable and role addresses, suppression list |
| `client.analytics` | `get` (use `from_=` for the first day) |
| `client.domains` | `list`, `list_all`, `create`, `get`, `verify`, `auto_dns`, `delete` |
| `client.templates` | `list`, `list_all`, `create`, `get`, `update`, `delete`, `render` |
| `client.audiences` | `list`, `list_all`, `create`, `get`, `update`, `delete`, `add_contacts`, `remove_contact` |
| `client.contacts` | `list`, `list_all`, `create`, `bulk`, `get`, `update`, `delete`, `unsubscribe`, `resubscribe` |
| `client.broadcasts` | `list`, `list_all`, `create`, `get`, `update`, `delete`, `send`, `schedule`, `cancel` |
| `client.webhooks` | `list`, `list_all`, `create`, `get`, `update`, `delete`, `rotate_secret`, `test`, `deliveries`, `delivery`, `retry_delivery`, `verify` |
| `client.suppressions` | `list`, `list_all`, `add`, `get`, `remove` |
| `client.inbound.addresses` | `list`, `list_all`, `create`, `get`, `update`, `delete` |
| `client.inbound.emails` | `list`, `list_all`, `get`, `mark_read` |

Field names match the API, so the [API docs](https://mail.playxoft.com/docs) apply as written.

## Docs

Full docs: [mail.playxoft.com/docs](https://mail.playxoft.com/docs).

## License

MIT
