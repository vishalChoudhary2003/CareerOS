"""Tests for token_store.py — encrypt/decrypt roundtrip, permissions, error cases."""

import os
import stat
import sys
import pytest
from datetime import datetime, timezone
from unittest.mock import patch
from cryptography.fernet import Fernet

from backend.communication.auth.token_store import (
    save_tokens,
    load_tokens,
    delete_tokens,
    TokenStoreError,
    TokenDecryptionError,
)
from backend.communication.models.communication import OAuthCredentials


@pytest.fixture
def master_key():
    return Fernet.generate_key().decode()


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


def test_save_and_load_roundtrip(tmp_path, master_key, sample_creds):
    """Save then load returns identical credentials."""
    with patch.dict(os.environ, {"CAREEROS_MASTER_KEY": master_key}):
        save_tokens(sample_creds, str(tmp_path))
        loaded = load_tokens(str(tmp_path))

    assert loaded is not None
    assert loaded.access_token == sample_creds.access_token
    assert loaded.refresh_token == sample_creds.refresh_token
    assert loaded.client_email == sample_creds.client_email


@pytest.mark.skipif(
    sys.platform == "win32",
    reason="NTFS does not honour POSIX chmod bits"
)
def test_token_file_permissions(tmp_path, master_key, sample_creds):
    """Token file must be chmod 600 (owner read/write only). Unix/macOS only."""
    with patch.dict(os.environ, {"CAREEROS_MASTER_KEY": master_key}):
        save_tokens(sample_creds, str(tmp_path))

    token_file = tmp_path / "tokens.enc"
    file_mode = stat.S_IMODE(os.stat(token_file).st_mode)
    assert file_mode == 0o600, f"Expected 600, got {oct(file_mode)}"


@pytest.mark.skipif(
    sys.platform != "win32",
    reason="Windows-specific security check"
)
def test_token_file_exists_and_is_not_empty_windows(
    tmp_path,
    master_key,
    sample_creds,
):
    """Windows uses NTFS ACLs instead of POSIX permissions."""
    with patch.dict(os.environ, {"CAREEROS_MASTER_KEY": master_key}):
        save_tokens(sample_creds, str(tmp_path))

    token_file = tmp_path / "tokens.enc"

    assert token_file.exists()
    assert token_file.stat().st_size > 0

def test_load_returns_none_when_no_file(tmp_path, master_key):
    """Returns None if tokens.enc does not exist — first-run case."""
    with patch.dict(os.environ, {"CAREEROS_MASTER_KEY": master_key}):
        result = load_tokens(str(tmp_path))
    assert result is None


def test_wrong_key_raises_decryption_error(tmp_path, master_key, sample_creds):
    """Loading with wrong key raises TokenDecryptionError."""
    with patch.dict(os.environ, {"CAREEROS_MASTER_KEY": master_key}):
        save_tokens(sample_creds, str(tmp_path))

    wrong_key = Fernet.generate_key().decode()
    with patch.dict(os.environ, {"CAREEROS_MASTER_KEY": wrong_key}):
        with pytest.raises(TokenDecryptionError):
            load_tokens(str(tmp_path))


def test_missing_master_key_raises(tmp_path, sample_creds):
    """Missing CAREEROS_MASTER_KEY raises TokenStoreError with instructions."""
    env = {k: v for k, v in os.environ.items() if k != "CAREEROS_MASTER_KEY"}
    with patch.dict(os.environ, env, clear=True):
        with pytest.raises(TokenStoreError, match="CAREEROS_MASTER_KEY"):
            save_tokens(sample_creds, str(tmp_path))


def test_delete_tokens(tmp_path, master_key, sample_creds):
    """delete_tokens removes the file; subsequent load returns None."""
    with patch.dict(os.environ, {"CAREEROS_MASTER_KEY": master_key}):
        save_tokens(sample_creds, str(tmp_path))
        delete_tokens(str(tmp_path))
        result = load_tokens(str(tmp_path))
    assert result is None


def test_corrupt_file_raises_decryption_error(tmp_path, master_key):
    """A corrupt tokens.enc raises TokenDecryptionError."""
    (tmp_path / "tokens.enc").write_bytes(b"not_encrypted_at_all")
    with patch.dict(os.environ, {"CAREEROS_MASTER_KEY": master_key}):
        with pytest.raises(TokenDecryptionError):
            load_tokens(str(tmp_path))
