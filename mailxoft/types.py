"""Request and response shapes of the Mailxoft API, as TypedDicts.

Every answer is a plain dict with the same keys as the JSON on the wire (snake_case), so
these types and the API docs read the same. Timestamps are ISO 8601 strings in UTC.

Shapes with a "from" key use the functional TypedDict form, because `from` is a
reserved word in Python.
"""

from typing import Any, Dict, List, Literal, Optional, TypedDict, Union

# ---------- Errors ----------

ApiErrorCode = Literal[
    "bad_request",
    "unauthorized",
    "invalid_api_key",
    "api_key_revoked",
    "forbidden",
    "restricted_api_key",
    "domain_not_verified",
    "domain_not_allowed",
    "workspace_paused",
    "plan_feature_unavailable",
    "plan_limit_reached",
    "storage_limit_reached",
    "not_found",
    "template_not_found",
    "conflict",
    "idempotency_conflict",
    "email_not_cancelable",
    "email_not_reschedulable",
    "broadcast_not_sendable",
    "broadcast_not_cancelable",
    "payload_too_large",
    "validation_error",
    "template_render_error",
    "recipient_suppressed",
    "rate_limited",
    "quota_exceeded_daily",
    "quota_exceeded_monthly",
    "internal_error",
    "ses_error",
    "cloudflare_error",
]
"""Error codes the API answers with."""

ClientErrorCode = Literal["network_error", "timeout", "unexpected_response"]
"""Codes the SDK sets itself when there is no usable API answer."""

WebhookErrorCode = Literal["missing_signature", "invalid_signature", "timestamp_out_of_range", "invalid_payload"]

# ---------- Lists and deletes ----------


class Deleted(TypedDict):
    """The answer of every delete."""

    id: str
    deleted: bool


# ---------- Emails ----------

EmailStatus = Literal[
    "queued",
    "scheduled",
    "sending",
    "sent",
    "delivered",
    "bounced",
    "complained",
    "rejected",
    "failed",
    "canceled",
    "delivery_delayed",
    "suppressed",
]

EmailEventType = Literal[
    "queued",
    "scheduled",
    "canceled",
    "sent",
    "delivered",
    "delivery_delayed",
    "bounced",
    "complained",
    "rejected",
    "opened",
    "clicked",
    "rendering_failed",
    "failed",
    "suppressed",
    "unsubscribed",
]


class _AttachmentBase(TypedDict):
    filename: str
    content: str
    """The file, base64 encoded."""


class Attachment(_AttachmentBase, total=False):
    content_type: str


class TrackingSettings(TypedDict, total=False):
    """Open and click tracking. A flag left out uses the workspace setting."""

    opens: bool
    clicks: bool


Addresses = Union[str, List[str]]

SendEmailParams = TypedDict(
    "SendEmailParams",
    {
        "from": str,
        "to": Addresses,
        "cc": Addresses,
        "bcc": Addresses,
        "reply_to": Addresses,
        "subject": str,
        "html": str,
        "text": str,
        "template": str,
        "variables": Dict[str, Any],
        "attachments": List[Attachment],
        "headers": Dict[str, str],
        "tags": Dict[str, str],
        "scheduled_at": str,
        "tracking": TrackingSettings,
    },
    total=False,
)
"""Body of POST /v1/emails. Send html and/or text, or a template with variables."""


class _SendEmailResponseBase(TypedDict):
    id: str
    status: EmailStatus


class SendEmailResponse(_SendEmailResponseBase, total=False):
    suppressed: List[str]
    """Addresses dropped because they are on the workspace suppression list."""
    warnings: List[str]
    """Only with a test key: what a live key would refuse the email for."""


class BatchSendResponse(TypedDict):
    """Answers are in the same order as the emails in the request."""

    data: List[SendEmailResponse]


class EngagementTotals(TypedDict):
    enabled: bool
    count: int
    machine_count: int
    first_at: Optional[str]
    last_at: Optional[str]


class EmailTracking(TypedDict):
    opens: EngagementTotals
    clicks: EngagementTotals


class EmailError(TypedDict):
    code: Optional[str]
    message: Optional[str]


EmailSummary = TypedDict(
    "EmailSummary",
    {
        "id": str,
        "from": str,
        "to": List[str],
        "cc": List[str],
        "bcc": List[str],
        "reply_to": List[str],
        "subject": str,
        "status": EmailStatus,
        "tags": Dict[str, str],
        "is_test": bool,
        "scheduled_at": Optional[str],
        "sent_at": Optional[str],
        "last_event_at": Optional[str],
        "created_at": str,
        "error": Optional[EmailError],
        "tracking": EmailTracking,
    },
)


class EmailRecipient(TypedDict):
    email: str
    type: Literal["to", "cc", "bcc"]
    status: str


class EmailEvent(TypedDict):
    id: str
    type: EmailEventType
    recipient: Optional[str]
    data: Optional[Dict[str, Any]]
    occurred_at: str


class EmailAttachmentInfo(TypedDict):
    filename: str
    content_type: str
    size: int


class EmailDetail(EmailSummary):
    html: Optional[str]
    text: Optional[str]
    headers: Dict[str, str]
    attachments: List[EmailAttachmentInfo]
    recipients: List[EmailRecipient]
    events: List[EmailEvent]
    """Oldest first."""


class ListEmailsParams(TypedDict, total=False):
    limit: int
    cursor: str
    status: EmailStatus
    tag: str
    from_date: str
    opened: bool
    clicked: bool


class EmailOpen(TypedDict):
    id: str
    at: str
    user_agent: Optional[str]
    machine: bool


class EmailClick(EmailOpen):
    url: str


class ListParams(TypedDict, total=False):
    """?limit=&cursor= of every list. Lists are newest first."""

    limit: int
    cursor: str


class EmailPage(TypedDict):
    data: List[EmailSummary]
    next_cursor: Optional[str]


class EmailOpenPage(TypedDict):
    data: List[EmailOpen]
    next_cursor: Optional[str]


class EmailClickPage(TypedDict):
    data: List[EmailClick]
    next_cursor: Optional[str]


class CancelEmailResponse(TypedDict):
    id: str
    status: Literal["canceled"]


class UpdateEmailParams(TypedDict, total=False):
    scheduled_at: str


class UpdateEmailResponse(TypedDict):
    id: str
    status: Literal["scheduled"]
    scheduled_at: str


# ---------- Analytics ----------

AnalyticsParams = TypedDict(
    "AnalyticsParams",
    {"from": str, "to": str, "tag": str, "group_by": Literal["day"]},
    total=False,
)


class EngagementCounts(TypedDict):
    unique: int
    total: int
    machine: int
    unique_human: int


class AnalyticsRates(TypedDict):
    delivery: Optional[float]
    bounce: Optional[float]
    complaint: Optional[float]
    open: Optional[float]
    click: Optional[float]
    open_human: Optional[float]
    click_human: Optional[float]


class AnalyticsNumbers(TypedDict):
    sent: int
    delivered: int
    bounced: int
    complained: int
    opened: EngagementCounts
    clicked: EngagementCounts
    rates: AnalyticsRates


class AnalyticsDay(AnalyticsNumbers):
    day: str


_AnalyticsResponseBase = TypedDict(
    "_AnalyticsResponseBase",
    {"from": str, "to": str, "tag": Optional[str], "totals": AnalyticsNumbers},
)


class AnalyticsResponse(_AnalyticsResponseBase, total=False):
    days: List[AnalyticsDay]
    """Only with group_by="day": every day of the range, oldest first."""


# ---------- OTP codes and magic links ----------

OtpSendParams = TypedDict(
    "OtpSendParams",
    {
        "email": str,
        "purpose": str,
        "length": int,
        "expires_in": int,
        "from": str,
        "template": str,
        "app_name": str,
    },
    total=False,
)


class _OtpSendResponseBase(TypedDict):
    id: str
    expires_at: str


class OtpSendResponse(_OtpSendResponseBase, total=False):
    test_code: str
    """Only with a test key (mx_test_...), never with a live key."""
    warnings: List[str]


class OtpVerifyParams(TypedDict, total=False):
    email: str
    purpose: str
    code: str


OtpFailureReason = Literal["expired", "invalid", "too_many_attempts", "not_found"]


class _OtpVerifyResponseBase(TypedDict):
    valid: bool


class OtpVerifyResponse(_OtpVerifyResponseBase, total=False):
    reason: OtpFailureReason


MagicLinkSendParams = TypedDict(
    "MagicLinkSendParams",
    {
        "email": str,
        "purpose": str,
        "redirect_url": str,
        "expires_in": int,
        "from": str,
        "app_name": str,
    },
    total=False,
)


class MagicLinkSendResponse(_OtpSendResponseBase, total=False):
    test_token: str
    """Only with a test key (mx_test_...), never with a live key."""
    warnings: List[str]


class MagicLinkVerifyParams(TypedDict, total=False):
    token: str
    purpose: str


MagicLinkFailureReason = Literal["expired", "invalid", "already_used", "not_found"]


class MagicLinkVerifyResponse(_OtpVerifyResponseBase, total=False):
    email: str
    purpose: str
    reason: MagicLinkFailureReason


# ---------- Email validation ----------

ValidationReason = Literal["invalid_syntax", "no_mx", "null_mx", "disposable", "role", "suppressed"]


class ValidationChecks(TypedDict):
    syntax: bool
    mx: Optional[bool]
    """None when DNS could not be checked."""
    disposable: bool
    role: bool
    suppressed: bool


class _ValidateEmailResponseBase(TypedDict):
    email: str
    valid: bool
    reasons: List[ValidationReason]
    checks: ValidationChecks


class ValidateEmailResponse(_ValidateEmailResponseBase, total=False):
    suggestion: str
    """A likely fix for a typo in the domain, e.g. gmail.com for gmial.com."""


# ---------- Domains ----------

DomainPurpose = Literal["sending", "broadcast"]
DomainStatus = Literal["pending", "verified", "failed", "temporary_failure"]


class DomainRecord(TypedDict):
    purpose: Literal["dkim", "mail_from_mx", "mail_from_spf", "dmarc"]
    type: Literal["CNAME", "MX", "TXT"]
    name: str
    value: str
    priority: Optional[int]
    required: bool
    status: Literal["pending", "found", "missing", "mismatch", "covered"]
    last_checked_at: Optional[str]


class DomainSummary(TypedDict):
    id: str
    name: str
    purpose: DomainPurpose
    status: DomainStatus
    created_at: str
    last_checked_at: Optional[str]
    verified_at: Optional[str]


class DomainDmarc(TypedDict):
    found: bool
    record: Optional[str]
    parent: Optional[str]


class DomainSes(TypedDict):
    identity_status: Optional[str]
    dkim_status: Optional[str]
    mail_from_status: Optional[str]


class Domain(DomainSummary):
    mail_from_domain: str
    dmarc: DomainDmarc
    ses: DomainSes
    records: List[DomainRecord]


class DomainPage(TypedDict):
    data: List[DomainSummary]
    next_cursor: Optional[str]


class CreateDomainParams(TypedDict, total=False):
    name: str
    purpose: DomainPurpose


class AutoDnsRecord(TypedDict):
    type: Literal["CNAME", "MX", "TXT"]
    name: str


class SkippedDnsRecord(AutoDnsRecord):
    reason: Literal["exists", "conflict", "covered"]


class AutoDnsResult(TypedDict):
    created: List[AutoDnsRecord]
    skipped: List[SkippedDnsRecord]
    domain: Domain


class DeleteDomainResponse(Deleted, total=False):
    note: str
    """Set when the Amazon SES identity could not be removed."""


# ---------- Templates ----------


class _TemplateVariableBase(TypedDict):
    name: str


class TemplateVariable(_TemplateVariableBase, total=False):
    sample: str


class TemplateSummary(TypedDict):
    id: str
    name: str
    slug: str
    """Send with template="<slug>" on emails.send."""
    description: Optional[str]
    subject: str
    version: int
    created_at: str
    updated_at: str


class Template(TemplateSummary):
    html: str
    text: Optional[str]
    use_layout: bool
    variables: List[TemplateVariable]


class TemplatePage(TypedDict):
    data: List[TemplateSummary]
    next_cursor: Optional[str]


class CreateTemplateParams(TypedDict, total=False):
    name: str
    slug: str
    description: Optional[str]
    subject: str
    html: str
    text: str
    use_layout: bool
    samples: Dict[str, str]


class UpdateTemplateParams(CreateTemplateParams, total=False):
    base_version: int
    """The version your change is based on: a newer one answers conflict."""


class RenderTemplateParams(TypedDict, total=False):
    variables: Dict[str, Any]
    subject: str


class RenderedTemplate(TypedDict):
    subject: str
    html: str
    text: str
    version: int


# ---------- Audiences and contacts ----------


class Audience(TypedDict):
    id: str
    name: str
    description: Optional[str]
    contact_count: int
    subscribed_count: int
    created_at: str
    updated_at: str


class AudiencePage(TypedDict):
    data: List[Audience]
    next_cursor: Optional[str]


class CreateAudienceParams(TypedDict, total=False):
    name: str
    description: Optional[str]


class AddAudienceContactsParams(TypedDict, total=False):
    contact_ids: List[str]
    emails: List[str]


class AddAudienceContactsResponse(TypedDict):
    added: int
    created: int


class RemoveAudienceContactResponse(TypedDict):
    audience_id: str
    contact_id: str
    removed: bool


class Contact(TypedDict):
    id: str
    email: str
    first_name: Optional[str]
    last_name: Optional[str]
    fields: Dict[str, str]
    subscribed: bool
    unsubscribed_at: Optional[str]
    created_at: str
    updated_at: str


class ContactAudience(TypedDict):
    id: str
    name: str
    subscribed: bool


class ContactDetail(Contact):
    audiences: List[ContactAudience]


class ContactPage(TypedDict):
    data: List[Contact]
    next_cursor: Optional[str]


class ListContactsParams(ListParams, total=False):
    audience_id: str
    status: Literal["all", "subscribed", "unsubscribed"]
    q: str


class ContactParams(TypedDict, total=False):
    email: str
    first_name: Optional[str]
    last_name: Optional[str]
    fields: Dict[str, str]


class CreateContactParams(ContactParams, total=False):
    audience_ids: List[str]


class UpdateContactParams(TypedDict, total=False):
    first_name: Optional[str]
    last_name: Optional[str]
    fields: Optional[Dict[str, str]]


class BulkContactsParams(TypedDict, total=False):
    contacts: List[ContactParams]
    audience_id: str
    on_duplicate: Literal["update", "skip"]


class BulkContactsResponse(TypedDict):
    created: int
    updated: int
    skipped: int


# ---------- Broadcasts ----------

BroadcastStatus = Literal["draft", "scheduled", "sending", "paused", "sent", "canceled", "failed"]


class BroadcastStats(TypedDict):
    recipients: int
    pending: int
    sent: int
    delivered: int
    bounced: int
    complained: int
    opened: int
    clicked: int
    unsubscribed: int
    failed: int


class BroadcastTracking(TypedDict):
    opens: bool
    clicks: bool


BroadcastSummary = TypedDict(
    "BroadcastSummary",
    {
        "id": str,
        "name": str,
        "status": BroadcastStatus,
        "audience_id": Optional[str],
        "template_id": Optional[str],
        "from": str,
        "reply_to": List[str],
        "subject": str,
        "tracking": BroadcastTracking,
        "recipients": int,
        "scheduled_at": Optional[str],
        "started_at": Optional[str],
        "completed_at": Optional[str],
        "error": Optional[str],
        "created_at": str,
        "updated_at": str,
    },
)


class Broadcast(BroadcastSummary):
    html: Optional[str]
    text: Optional[str]
    stats: BroadcastStats


class BroadcastPage(TypedDict):
    data: List[BroadcastSummary]
    next_cursor: Optional[str]


CreateBroadcastParams = TypedDict(
    "CreateBroadcastParams",
    {
        "name": str,
        "from": Optional[str],
        "reply_to": Optional[List[str]],
        "subject": str,
        "audience_id": Optional[str],
        "template_id": Optional[str],
        "html": Optional[str],
        "text": Optional[str],
        "tracking": TrackingSettings,
    },
    total=False,
)
"""Also the shape of an update, where None clears a field."""


class SendBroadcastParams(TypedDict, total=False):
    scheduled_at: str
    """A future time (at most 30 days ahead) schedules it."""


class SendBroadcastResponse(TypedDict):
    id: str
    status: Literal["sending", "scheduled"]
    scheduled_at: Optional[str]
    recipients: int


class CancelBroadcastResponse(TypedDict):
    id: str
    status: Literal["canceled"]
    canceled_emails: int


# ---------- Suppressions ----------

SuppressionReason = Literal["hard_bounce", "complaint", "unsubscribe", "manual"]


class Suppression(TypedDict):
    id: str
    email: str
    reason: SuppressionReason
    email_id: Optional[str]
    note: Optional[str]
    created_at: str


class SuppressionPage(TypedDict):
    data: List[Suppression]
    next_cursor: Optional[str]


class ListSuppressionsParams(ListParams, total=False):
    reason: SuppressionReason
    q: str


class AddSuppressionsParams(TypedDict, total=False):
    emails: List[str]
    note: str


class AddSuppressionsResponse(TypedDict):
    added: int
    skipped: int


# ---------- Inbound ----------


class InboundAddress(TypedDict):
    id: str
    address: str
    domain: str
    description: Optional[str]
    forward_to: Optional[str]
    forward_to_confirmed: bool
    enabled: bool
    created_at: str
    updated_at: str


class InboundAddressPage(TypedDict):
    data: List[InboundAddress]
    next_cursor: Optional[str]


class CreateInboundAddressParams(TypedDict, total=False):
    address: str
    description: Optional[str]
    forward_to: Optional[str]
    enabled: bool


InboundEmailSummary = TypedDict(
    "InboundEmailSummary",
    {
        "id": str,
        "address_id": Optional[str],
        "from": str,
        "to": List[str],
        "subject": Optional[str],
        "attachment_count": int,
        "size": int,
        "read": bool,
        "received_at": str,
    },
)


class InboundAttachment(TypedDict):
    filename: str
    content_type: str
    size: int
    url: Optional[str]


class InboundEmail(InboundEmailSummary):
    cc: List[str]
    reply_to: Optional[str]
    message_id: Optional[str]
    in_reply_to: Optional[str]
    text: Optional[str]
    html: Optional[str]
    """None when over 50 KB: download it from html_url."""
    html_url: Optional[str]
    raw_url: Optional[str]
    attachments: List[InboundAttachment]
    links_expire_at: str
    body_deleted: bool
    read_at: Optional[str]
    forwarded_at: Optional[str]


class InboundEmailPage(TypedDict):
    data: List[InboundEmailSummary]
    next_cursor: Optional[str]


class ListInboundEmailsParams(ListParams, total=False):
    address_id: str
    unread: bool
    q: str


class MarkedInboundEmailRead(TypedDict):
    id: str
    read_at: str


# ---------- Webhook endpoints ----------

WebhookEventType = Literal[
    "email.sent",
    "email.delivered",
    "email.bounced",
    "email.complained",
    "email.opened",
    "email.clicked",
    "email.received",
    "contact.unsubscribed",
]


class WebhookEndpoint(TypedDict):
    id: str
    url: str
    description: Optional[str]
    events: List[WebhookEventType]
    enabled: bool
    consecutive_failures: int
    last_success_at: Optional[str]
    last_failure_at: Optional[str]
    disabled_at: Optional[str]
    created_at: str
    updated_at: str


class CreatedWebhookEndpoint(WebhookEndpoint):
    secret: str
    """The signing secret (whsec_...), shown only in this answer."""


class WebhookEndpointPage(TypedDict):
    data: List[WebhookEndpoint]
    next_cursor: Optional[str]


class CreateWebhookEndpointParams(TypedDict, total=False):
    url: str
    events: List[WebhookEventType]
    description: Optional[str]
    enabled: bool
    """Only on update."""


class RotatedWebhookSecret(TypedDict):
    id: str
    secret: str


class WebhookTestResult(TypedDict):
    delivery_id: str
    succeeded: bool
    response_status: Optional[int]
    error: Optional[str]
    duration_ms: Optional[int]


WebhookDeliveryStatus = Literal["pending", "succeeded", "failed"]


class WebhookDelivery(TypedDict):
    id: str
    endpoint_id: str
    event_id: Optional[str]
    event_type: str
    status: WebhookDeliveryStatus
    attempts: int
    response_status: Optional[int]
    error: Optional[str]
    duration_ms: Optional[int]
    next_attempt_at: Optional[str]
    last_attempt_at: Optional[str]
    delivered_at: Optional[str]
    created_at: str


class WebhookDeliveryDetail(WebhookDelivery):
    payload: Any
    response_body: Optional[str]


class WebhookDeliveryPage(TypedDict):
    data: List[WebhookDelivery]
    next_cursor: Optional[str]


class RetriedWebhookDelivery(TypedDict):
    delivery_id: str


# ---------- Webhook events ----------


class WebhookEvent(TypedDict):
    """A verified webhook payload. Check `type` to know the shape of `data`:
    EmailWebhookData, EmailReceivedWebhookData or ContactUnsubscribedWebhookData."""

    id: str
    """The event ID. It stays the same on retries and replays: use it to drop duplicates."""
    type: WebhookEventType
    created_at: str
    data: Dict[str, Any]


EmailWebhookData = TypedDict(
    "EmailWebhookData",
    {
        "email_id": str,
        "from": str,
        "to": List[str],
        "subject": str,
        "tags": Dict[str, str],
        "recipients": List[str],
        "bounce": Dict[str, Any],
        "complaint": Dict[str, Any],
        "smtp_response": Optional[str],
        "open": Dict[str, Any],
        "click": Dict[str, Any],
        "tracking": EmailTracking,
        "test": bool,
    },
    total=False,
)
"""data of the email.* events about sent emails."""

EmailReceivedWebhookData = TypedDict(
    "EmailReceivedWebhookData",
    {
        "id": str,
        "from": str,
        "to": List[str],
        "cc": List[str],
        "subject": Optional[str],
        "text": Optional[str],
        "html": Optional[str],
        "html_url": Optional[str],
        "attachments": List[Dict[str, Any]],
        "spam_verdict": Optional[str],
        "virus_verdict": Optional[str],
        "received_at": str,
    },
)
"""data of email.received (inbound email). Links are valid for 7 days."""


class ContactUnsubscribedWebhookData(TypedDict, total=False):
    contact_id: str
    email: str
    audience_id: Optional[str]
    broadcast_id: Optional[str]
    email_id: Optional[str]
    source: Literal["page", "one_click"]
    test: bool
