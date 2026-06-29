"""Tests for token_refresh.py — expiry logic, refresh trigger, error handling."""

import pytest
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

from backend.communication.auth.token_refresh import refresh_if_expired, RefreshError
from backend.communication.models.communication import OAuthCredentials


def _make_creds(expiry: datetime) -> OAuthCredentials:
    return OAuthCredentials(
        access_token="old_access",
        refresh_token="refresh_xyz",
        token_expiry=expiry,
        scopes=["https://www.googleapis.com/auth/gmail.send"],
        client_id="client_123",
        client_email="test@gmail.com",
    )


def test_valid_token_not_refreshed():
    """Token with >5 min expiry is returned unchanged, was_refreshed=False."""
    future_expiry = datetime.now(timezone.utc) + timedelta(hours=1)
    creds = _make_creds(future_expiry)

    result, refreshed = refresh_if_expired(creds)

    assert not refreshed
    assert result.access_token == "old_access"


def test_expired_token_triggers_refresh():
    """Expired token triggers refresh, returns new access token."""
    past_expiry = datetime.now(timezone.utc) - timedelta(minutes=10)
    creds = _make_creds(past_expiry)

    mock_google_creds = MagicMock()
    mock_google_creds.token = "new_access_token"
    mock_google_creds.expiry = datetime.now(timezone.utc) + timedelta(hours=1)

    with patch("backend.communication.auth.token_refresh.google.oauth2.credentials.Credentials") as MockCreds:
        MockCreds.return_value = mock_google_creds

        with patch("backend.communication.auth.token_refresh.google.auth.transport.requests.Request"):
            result, refreshed = refresh_if_expired(creds)

    assert refreshed
    assert result.access_token == "new_access_token"


def test_near_expiry_triggers_refresh():
    """Token expiring in <5 min triggers refresh."""
    near_expiry = datetime.now(timezone.utc) + timedelta(minutes=3)
    creds = _make_creds(near_expiry)

    mock_google_creds = MagicMock()
    mock_google_creds.token = "refreshed_token"
    mock_google_creds.expiry = datetime.now(timezone.utc) + timedelta(hours=1)

    with patch("backend.communication.auth.token_refresh.google.oauth2.credentials.Credentials") as MockCreds:
        MockCreds.return_value = mock_google_creds

        with patch("backend.communication.auth.token_refresh.google.auth.transport.requests.Request"):
            result, refreshed = refresh_if_expired(creds)

    assert refreshed


def test_refresh_failure_raises_error():
    """Google refresh failure raises RefreshError with clear message."""
    past_expiry = datetime.now(timezone.utc) - timedelta(hours=1)
    creds = _make_creds(past_expiry)

    mock_google_creds = MagicMock()
    mock_google_creds.refresh.side_effect = Exception("Token revoked")

    with patch("backend.communication.auth.token_refresh.google.oauth2.credentials.Credentials") as MockCreds:
        MockCreds.return_value = mock_google_creds

        with patch("backend.communication.auth.token_refresh.google.auth.transport.requests.Request"):
            with pytest.raises(RefreshError, match="Token refresh failed"):
                refresh_if_expired(creds)


def test_naive_datetime_handled():
    """Naive datetime (no tzinfo) is treated as UTC without crashing."""
    naive_future = datetime.now() + timedelta(hours=2)  # no tzinfo
    creds = _make_creds(naive_future)

    result, refreshed = refresh_if_expired(creds)
    assert not refreshed
