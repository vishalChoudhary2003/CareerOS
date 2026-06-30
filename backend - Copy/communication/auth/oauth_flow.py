"""
CareerOS — OAuth Flow (Sprint 3.1)

Runs Google OAuth 2.0 InstalledAppFlow.
Opens browser for consent, blocks until code returned via redirect.
Scope: gmail.send only — principle of least privilege.
"""

from __future__ import annotations

import logging
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

from ..models.communication import OAuthCredentials

logger = logging.getLogger(__name__)

SCOPES = ["https://www.googleapis.com/auth/gmail.send"]


class OAuthError(Exception):
    pass


def run_oauth_flow(client_secrets_path: str) -> OAuthCredentials:
    """
    Opens browser for Google consent screen.
    Blocks until auth code is returned via localhost redirect.

    Args:
        client_secrets_path: Path to client_secrets.json from Google Cloud Console.

    Returns:
        OAuthCredentials populated with access + refresh tokens.

    Raises:
        OAuthError: If secrets file is missing or user denies consent.
    """
    secrets_path = Path(client_secrets_path)
    if not secrets_path.exists():
        raise OAuthError(
            f"client_secrets.json not found at: {client_secrets_path}\n"
            "Download it from Google Cloud Console → APIs & Services → Credentials."
        )

    logger.info("Starting OAuth flow. Browser will open for Google consent...")

    try:
        flow = InstalledAppFlow.from_client_secrets_file(
            str(secrets_path),
            scopes=SCOPES,
        )
        # run_local_server opens browser and handles redirect automatically
        google_creds = flow.run_local_server(port=0, prompt="consent")
    except Exception as exc:
        raise OAuthError(f"OAuth flow failed: {exc}") from exc

    logger.info("OAuth flow complete. Token received.")

    return OAuthCredentials(
        access_token=google_creds.token,
        refresh_token=google_creds.refresh_token,
        token_expiry=google_creds.expiry,
        scopes=list(google_creds.scopes),
        client_id=google_creds.client_id,
        client_email=_extract_email(google_creds),
    )


def _extract_email(google_creds) -> str:
    """Extract authenticated Gmail address from the token info."""
    try:
        import google.auth.transport.requests
        import requests as req_lib

        request = google.auth.transport.requests.Request()
        google_creds.refresh(request)

        import urllib.request
        import json

        url = f"https://www.googleapis.com/oauth2/v1/userinfo?access_token={google_creds.token}"
        with urllib.request.urlopen(url) as response:
            info = json.loads(response.read())
            return info.get("email", "unknown@gmail.com")
    except Exception:
        logger.warning("Could not extract email from token — using placeholder.")
        return "authenticated_user@gmail.com"
