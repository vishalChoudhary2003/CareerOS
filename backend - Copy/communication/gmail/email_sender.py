"""
CareerOS — Email Sender (Sprint 3.1)

Builds RFC 2822 MIME messages and sends via Gmail API.
Does NOT check rate limits — caller's responsibility.
Does NOT check approval — caller's responsibility.

CTO C4 applied: EmailMessage uses plain_text + html_body (not `body`).
"""

from __future__ import annotations

import base64
import logging
from datetime import datetime, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from ..models.communication import EmailMessage, SendRecord

logger = logging.getLogger(__name__)


class GmailSendError(Exception):
    pass


def build_mime_message(msg: EmailMessage) -> dict:
    """
    Convert EmailMessage to base64-encoded RFC 2822 MIME dict
    ready for Gmail API messages.send().

    Sends multipart/alternative if html_body is provided,
    plain text only if not.

    Args:
        msg: EmailMessage with plain_text (and optionally html_body).

    Returns:
        dict with 'raw' key containing base64url-encoded MIME string.
    """
    from_addr = msg.from_email or "me"

    if msg.html_body:
        mime = MIMEMultipart("alternative")
        mime["To"] = msg.to
        mime["From"] = from_addr
        mime["Subject"] = msg.subject
        mime.attach(MIMEText(msg.plain_text, "plain"))
        mime.attach(MIMEText(msg.html_body, "html"))
    else:
        mime = MIMEText(msg.plain_text, "plain")
        mime["To"] = msg.to
        mime["From"] = from_addr
        mime["Subject"] = msg.subject

    raw = base64.urlsafe_b64encode(mime.as_bytes()).decode()
    return {"raw": raw}


def send_email(service, msg: EmailMessage) -> SendRecord:
    """
    Send email via Gmail API.

    Args:
        service: Authenticated Gmail API service (from gmail_client.get_gmail_service).
        msg: EmailMessage to send.

    Returns:
        SendRecord with Gmail message_id and timestamp.

    Raises:
        GmailSendError: On any API error.
    """
    try:
        body = build_mime_message(msg)
        result = service.users().messages().send(userId="me", body=body).execute()

        record = SendRecord(
            message_id=result["id"],
            to=msg.to,
            subject=msg.subject,
            sent_at=datetime.now(timezone.utc),
            approved_by="human",
        )

        logger.info(f"Email sent. Gmail ID: {record.message_id} | To: {msg.to}")
        return record

    except Exception as exc:
        raise GmailSendError(f"Gmail API send failed: {exc}") from exc
