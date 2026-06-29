"""
CareerOS — Approval Prompt (Sprint 3.1)

Human must explicitly approve every email before send.
Default is NO. 'y' or 'yes' required to proceed.
AI can never call this on behalf of the user.
"""

from __future__ import annotations

from ..models.communication import EmailMessage


def prompt_for_approval(msg: EmailMessage) -> bool:
    """
    Display full email preview. Require explicit human approval.

    Args:
        msg: EmailMessage to preview.

    Returns:
        True only if user types 'y' or 'yes' (case-insensitive).
        False for everything else including empty input (default NO).
    """
    _print_preview(msg)

    try:
        answer = input("\nSend this email? [y/N]: ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print("\nAborted.")
        return False

    approved = answer in ("y", "yes")

    if approved:
        print("Approved. Sending...")
    else:
        print("Not approved. Email was NOT sent.")

    return approved


def _print_preview(msg: EmailMessage) -> None:
    """Print a clean, readable email preview to stdout."""
    separator = "─" * 60
    print(f"\n{separator}")
    print("  EMAIL PREVIEW")
    print(separator)
    print(f"  To      : {msg.to}")
    print(f"  From    : {msg.from_email or '(your Gmail)'}")
    print(f"  Subject : {msg.subject}")
    print(separator)
    print()
    print(msg.plain_text)
    print()
    if msg.html_body:
        print("  [HTML body also attached]")
    if msg.metadata:
        meta = msg.metadata
        print(separator)
        print("  Metadata")
        if meta.company:
            print(f"  Company : {meta.company}")
        if meta.job_id:
            print(f"  Job ID  : {meta.job_id}")
        if meta.resume_version:
            print(f"  Resume  : {meta.resume_version}")
    print(separator)
