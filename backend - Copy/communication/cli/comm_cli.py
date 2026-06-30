"""
CareerOS — Communication CLI (Sprint 3.1)

CTO change applied: CLI namespace is `communication` (not `comm`).

Commands:
    careeros communication login       Run OAuth flow, save encrypted tokens
    careeros communication send-test   Send a test email (human approval required)
    careeros communication status      Show token state + daily/hourly send counts
    careeros communication logout      Delete stored tokens
"""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Path setup — allow running as `python -m backend.communication.cli.comm_cli`
# ---------------------------------------------------------------------------
sys.path.insert(0, str(Path(__file__).resolve().parents[4]))

from backend.communication.auth.oauth_flow import OAuthError, run_oauth_flow
from backend.communication.auth.token_refresh import RefreshError, refresh_if_expired
from backend.communication.auth.token_store import (
    TokenDecryptionError,
    delete_tokens,
    load_tokens,
    save_tokens,
)
from backend.communication.cli.approval_prompt import prompt_for_approval
from backend.communication.cli.send_test_email import run_send_test
from backend.communication.gmail.rate_limiter import get_status

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

STORAGE_DIR = str(Path(__file__).resolve().parents[4] / "backend" / "communication" / "storage")
CLIENT_SECRETS = str(Path(__file__).resolve().parents[4] / "client_secrets.json")


def cmd_login() -> None:
    print("\nCareerOS Communication — Login")
    print("Opening Google consent screen in your browser...")

    try:
        creds = run_oauth_flow(CLIENT_SECRETS)
        save_tokens(creds, STORAGE_DIR)
        print(f"\nLogin successful. Authenticated as: {creds.client_email}")
        print("Tokens saved securely.")
    except OAuthError as e:
        print(f"\nLogin failed: {e}")
        sys.exit(1)


def cmd_status() -> None:
    print("\nCareerOS Communication — Status")
    print("─" * 40)

    try:
        creds = load_tokens(STORAGE_DIR)
    except TokenDecryptionError as e:
        print(f"Token error: {e}")
        sys.exit(1)

    if creds is None:
        print("Not logged in. Run: careeros communication login")
        return

    print(f"Logged in as : {creds.client_email}")
    print(f"Token expiry : {creds.token_expiry}")

    status = get_status(STORAGE_DIR)
    print(f"\nSend limits ({status['date']}):")
    print(f"  Daily  : {status['daily_sent']}/{status['daily_sent'] + status['daily_remaining']} used")
    print(f"  Hourly : {status['hourly_sent']}/{status['hourly_sent'] + status['hourly_remaining']} used (this hour)")


def cmd_send_test() -> None:
    print("\nCareerOS Communication — Send Test Email")

    try:
        creds = load_tokens(STORAGE_DIR)
    except TokenDecryptionError as e:
        print(f"Token error: {e}")
        sys.exit(1)

    if creds is None:
        print("Not logged in. Run: careeros communication login")
        sys.exit(1)

    try:
        creds, refreshed = refresh_if_expired(creds)
        if refreshed:
            save_tokens(creds, STORAGE_DIR)
    except RefreshError as e:
        print(f"Token refresh failed: {e}")
        sys.exit(1)

    run_send_test(creds, STORAGE_DIR)


def cmd_logout() -> None:
    delete_tokens(STORAGE_DIR)
    print("Logged out. Tokens deleted.")


def main() -> None:
    commands = {
        "login": cmd_login,
        "status": cmd_status,
        "send-test": cmd_send_test,
        "logout": cmd_logout,
    }

    args = sys.argv[1:]

    if not args or args[0] not in commands:
        print("CareerOS Communication Engine — Sprint 3.1")
        print("\nUsage: careeros communication <command>")
        print("\nCommands:")
        for name in commands:
            print(f"  {name}")
        sys.exit(0)

    commands[args[0]]()


if __name__ == "__main__":
    main()
