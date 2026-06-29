"""
CareerOS — Gmail Client (Sprint 3.1)

Returns an authenticated Gmail API service object.
Required scope: https://www.googleapis.com/auth/gmail.send
"""

from __future__ import annotations

import logging

import google.oauth2.credentials
from googleapiclient.discovery import build

from ..models.communication import OAuthCredentials

logger = logging.getLogger(__name__)


class GmailClientError(Exception):
    pass


def get_gmail_service(creds: OAuthCredentials):
    """
    Build and return an authenticated Gmail API service.

    Args:
        creds: Valid OAuthCredentials (not expired).

    Returns:
        googleapiclient Resource object for Gmail v1.

    Raises:
        GmailClientError: If service cannot be built.
    """
    try:
        google_creds = google.oauth2.credentials.Credentials(
            token=creds.access_token,
            refresh_token=creds.refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=creds.client_id,
        )

        service = build("gmail", "v1", credentials=google_creds, cache_discovery=False)
        logger.info("Gmail service authenticated successfully.")
        return service

    except Exception as exc:
        raise GmailClientError(f"Failed to build Gmail service: {exc}") from exc
