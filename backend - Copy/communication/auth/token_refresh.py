"""
CareerOS — Token Refresh (Sprint 3.1)

Checks token expiry. Auto-refreshes within 5-minute buffer.
Caller must re-save updated credentials after refresh.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

import google.auth.transport.requests
import google.oauth2.credentials

from ..models.communication import OAuthCredentials

logger = logging.getLogger(__name__)

REFRESH_BUFFER_MINUTES = 5


class RefreshError(Exception):
    pass


def refresh_if_expired(creds: OAuthCredentials) -> tuple[OAuthCredentials, bool]:
    """
    Check token expiry. Refresh if expired or within REFRESH_BUFFER_MINUTES.

    Args:
        creds: Current OAuthCredentials.

    Returns:
        Tuple of (OAuthCredentials, was_refreshed: bool).
        Caller must re-save if was_refreshed is True.

    Raises:
        RefreshError: If refresh_token is revoked or Google rejects refresh.
    """
    now = datetime.now(timezone.utc)
    expiry = creds.token_expiry

    # Make expiry timezone-aware if naive
    if expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)

    time_until_expiry = expiry - now

    if time_until_expiry > timedelta(minutes=REFRESH_BUFFER_MINUTES):
        logger.debug("Token still valid. No refresh needed.")
        return creds, False

    logger.info(f"Token expires in {time_until_expiry}. Refreshing...")

    google_creds = google.oauth2.credentials.Credentials(
        token=creds.access_token,
        refresh_token=creds.refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=creds.client_id,
        client_secret=None,   # Not needed for refresh with refresh_token
    )

    try:
        request = google.auth.transport.requests.Request()
        google_creds.refresh(request)
    except Exception as exc:
        raise RefreshError(
            f"Token refresh failed: {exc}\n"
            "Your session may have been revoked. Run: careeros communication login"
        ) from exc

    updated = creds.model_copy(update={
        "access_token": google_creds.token,
        "token_expiry": google_creds.expiry,
    })

    logger.info("Token refreshed successfully.")
    return updated, True
