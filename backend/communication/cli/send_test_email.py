"""
CareerOS — Send Test Email (Sprint 3.1)

Full end-to-end smoke test:
  1. Check duplicate send
  2. Check rate limits (daily + hourly)
  3. Show preview
  4. Human approval gate
  5. Send via Gmail API
  6. Record in date-based log

This is the only send path in Sprint 3.1.
"""

from __future__ import annotations

import sys

from ..auth.token_store import load_tokens
from ..gmail.email_sender import GmailSendError, send_email
from ..gmail.gmail_client import GmailClientError, get_gmail_service
from ..gmail.rate_limiter import (
    DuplicateSendError,
    RateLimitExceeded,
    check_and_increment,
    check_duplicate,
    record_send,
)
from ..cli.approval_prompt import prompt_for_approval
from ..models.communication import EmailMessage, OAuthCredentials


def run_send_test(creds: OAuthCredentials, storage_dir: str) -> None:
    """
    Interactive send-test flow. Prompts for recipient + subject + body.
    Runs all guards before sending.
    """
    print("\nEnter test email details (Ctrl+C to cancel):\n")

    try:
        to = input("  To (email address): ").strip()
        subject = input("  Subject           : ").strip()
        print("  Body (type, then press Enter twice to finish):")
        lines = []
        while True:
            line = input("    ")
            if line == "" and lines and lines[-1] == "":
                break
            lines.append(line)
        body = "\n".join(lines).strip()
    except (EOFError, KeyboardInterrupt):
        print("\nCancelled.")
        return

    if not to or not subject or not body:
        print("Error: to, subject, and body are all required.")
        return

    msg = EmailMessage(
        to=to,
        subject=subject,
        plain_text=body,
        from_email=creds.client_email,
    )

    # Guard 1: duplicate send prevention
    try:
        check_duplicate(storage_dir, to, subject)
    except DuplicateSendError as e:
        print(f"\nDuplicate send blocked: {e}")
        return

    # Guard 2: rate limits (daily + hourly)
    try:
        check_and_increment(storage_dir)
    except RateLimitExceeded as e:
        print(f"\nRate limit: {e}")
        return

    # Guard 3: human approval
    approved = prompt_for_approval(msg)
    if not approved:
        # Roll back the counter increment since we're not sending
        _rollback_counter(storage_dir)
        return

    # Send
    try:
        service = get_gmail_service(creds)
        record = send_email(service, msg)
    except (GmailClientError, GmailSendError) as e:
        print(f"\nSend failed: {e}")
        _rollback_counter(storage_dir)
        return

    # Record in log
    record_send(storage_dir, record)

    print(f"\nEmail sent successfully.")
    print(f"  Gmail Message ID : {record.message_id}")
    print(f"  Sent at          : {record.sent_at}")


def _rollback_counter(storage_dir: str) -> None:
    """
    Roll back the rate limit increment if send was cancelled or failed.
    Reads state, decrements, re-saves.
    """
    import json
    from pathlib import Path
    from ..models.communication import RateLimitState

    state_path = Path(storage_dir) / "rate_state.json"
    if not state_path.exists():
        return

    try:
        raw = json.loads(state_path.read_text())
        state = RateLimitState(**raw)
        state = state.model_copy(update={
            "daily_count": max(0, state.daily_count - 1),
            "hourly_count": max(0, state.hourly_count - 1),
        })
        state_path.write_text(state.model_dump_json(indent=2))
    except Exception:
        pass  # Best-effort rollback, don't crash on cleanup
