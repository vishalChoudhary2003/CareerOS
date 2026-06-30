"""Tests for gmail_client.py — mocked, no real Gmail calls."""

import pytest
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

from backend.communication.gmail.gmail_client import get_gmail_service, GmailClientError
from backend.communication.models.communication import OAuthCredentials


@pytest.fixture
def sample_creds():
    return OAuthCredentials(
        access_token="access_abc",
        refresh_token="refresh_xyz",
        token_expiry=datetime(2026, 12, 31, tzinfo=timezone.utc),
        scopes=["https://www.googleapis.com/auth/gmail.send"],
        client_id="client_123",
        client_email="test@gmail.com",
    )


def test_get_gmail_service_returns_service(sample_creds):
    """Returns a service object when build succeeds."""
    mock_service = MagicMock()

    with patch("backend.communication.gmail.gmail_client.build", return_value=mock_service):
        result = get_gmail_service(sample_creds)

    assert result is mock_service


def test_get_gmail_service_raises_on_failure(sample_creds):
    """Wraps build failures in GmailClientError."""
    with patch("backend.communication.gmail.gmail_client.build", side_effect=Exception("API not enabled")):
        with pytest.raises(GmailClientError, match="Failed to build Gmail service"):
            get_gmail_service(sample_creds)
