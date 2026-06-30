"""Tests for email_sender.py — MIME construction, send flow, error handling."""

import base64
import email
import email.header
import pytest
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

from backend.communication.gmail.email_sender import (
    build_mime_message,
    send_email,
    GmailSendError,
)
from backend.communication.models.communication import EmailMessage


def _make_msg(html_body=None):
    return EmailMessage(
        to="recruiter@company.com",
        subject="Internship Application — Vishal",
        plain_text="Dear Recruiter,\n\nI am interested in the role.\n\nBest,\nVishal",
        html_body=html_body,
        from_email="vishal@gmail.com",
    )


def test_build_mime_plain_text_only():
    """Plain-text-only email: MIME type is text/plain."""
    msg = _make_msg()
    result = build_mime_message(msg)

    raw_bytes = base64.urlsafe_b64decode(result["raw"])
    parsed = email.message_from_bytes(raw_bytes)

    assert parsed["To"] == "recruiter@company.com"
    # Decode RFC 2822 encoded subject (non-ASCII chars like — are encoded in MIME)
    decoded_subject = email.header.decode_header(parsed["Subject"])
    subject_str = "".join(
        part.decode(enc or "utf-8") if isinstance(part, bytes) else part
        for part, enc in decoded_subject
    )
    assert subject_str == "Internship Application — Vishal"
    assert not parsed.is_multipart()
    assert parsed.get_content_type() == "text/plain"


def test_build_mime_with_html():
    """HTML body provided: MIME type is multipart/alternative."""
    msg = _make_msg(html_body="<p>Dear Recruiter,</p>")
    result = build_mime_message(msg)

    raw_bytes = base64.urlsafe_b64decode(result["raw"])
    parsed = email.message_from_bytes(raw_bytes)

    assert parsed.is_multipart()
    content_types = [part.get_content_type() for part in parsed.walk()]
    assert "text/plain" in content_types
    assert "text/html" in content_types


def test_build_mime_base64_encoded():
    """Output contains 'raw' key with valid base64url content."""
    msg = _make_msg()
    result = build_mime_message(msg)
    assert "raw" in result
    # Should not raise
    decoded = base64.urlsafe_b64decode(result["raw"])
    assert len(decoded) > 0


def test_send_email_returns_record():
    """send_email returns SendRecord with Gmail message ID."""
    mock_service = MagicMock()
    mock_service.users().messages().send().execute.return_value = {"id": "msg_abc123"}

    msg = _make_msg()
    record = send_email(mock_service, msg)

    assert record.message_id == "msg_abc123"
    assert record.to == "recruiter@company.com"
    assert record.approved_by == "human"


def test_send_email_raises_on_api_failure():
    """Gmail API failure raises GmailSendError."""
    mock_service = MagicMock()
    mock_service.users().messages().send().execute.side_effect = Exception("API quota exceeded")

    with pytest.raises(GmailSendError, match="Gmail API send failed"):
        send_email(mock_service, _make_msg())


def test_approved_by_is_always_human():
    """approved_by field is always 'human' — never anything else."""
    mock_service = MagicMock()
    mock_service.users().messages().send().execute.return_value = {"id": "x"}

    record = send_email(mock_service, _make_msg())
    assert record.approved_by == "human"
