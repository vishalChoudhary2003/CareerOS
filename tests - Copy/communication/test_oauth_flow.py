"""Tests for oauth_flow.py — all mocked, zero network calls."""

import pytest
from unittest.mock import MagicMock, patch
from pathlib import Path

from backend.communication.auth.oauth_flow import run_oauth_flow, OAuthError


class FakeGoogleCreds:
    token = "fake_access_token"
    refresh_token = "fake_refresh_token"
    expiry = __import__("datetime").datetime(2026, 12, 31, 0, 0, 0)
    scopes = {"https://www.googleapis.com/auth/gmail.send"}
    client_id = "fake_client_id"


def test_run_oauth_flow_missing_secrets(tmp_path):
    """Raises OAuthError if client_secrets.json does not exist."""
    with pytest.raises(OAuthError, match="client_secrets.json not found"):
        run_oauth_flow(str(tmp_path / "missing.json"))


def test_run_oauth_flow_success(tmp_path):
    """Returns OAuthCredentials when Google flow succeeds."""
    secrets = tmp_path / "client_secrets.json"
    secrets.write_text("{}")  # content doesn't matter — flow is mocked

    fake_creds = FakeGoogleCreds()

    with patch("backend.communication.auth.oauth_flow.InstalledAppFlow") as MockFlow:
        mock_flow_instance = MagicMock()
        mock_flow_instance.run_local_server.return_value = fake_creds
        MockFlow.from_client_secrets_file.return_value = mock_flow_instance

        with patch("backend.communication.auth.oauth_flow._extract_email", return_value="test@gmail.com"):
            result = run_oauth_flow(str(secrets))

    assert result.access_token == "fake_access_token"
    assert result.refresh_token == "fake_refresh_token"
    assert result.client_id == "fake_client_id"
    assert result.client_email == "test@gmail.com"


def test_run_oauth_flow_raises_on_google_error(tmp_path):
    """Wraps Google exceptions in OAuthError."""
    secrets = tmp_path / "client_secrets.json"
    secrets.write_text("{}")

    with patch("backend.communication.auth.oauth_flow.InstalledAppFlow") as MockFlow:
        MockFlow.from_client_secrets_file.side_effect = Exception("Google denied")

        with pytest.raises(OAuthError, match="OAuth flow failed"):
            run_oauth_flow(str(secrets))
