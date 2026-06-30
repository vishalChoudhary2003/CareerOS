"""
CareerOS — Token Store (Sprint 3.1)

Encrypts/decrypts OAuth tokens using Fernet symmetric encryption.

CTO Change 2 applied:
  Key source = CAREEROS_MASTER_KEY from .env
  NOT machine-local secret (which was unreliable cross-platform).

Key setup (one-time, developer):
    python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
    → paste result into .env as CAREEROS_MASTER_KEY=...
"""

from __future__ import annotations

import json
import logging
import os
import stat
import sys
from pathlib import Path
from typing import Optional

from cryptography.fernet import Fernet, InvalidToken
from dotenv import load_dotenv

from ..models.communication import OAuthCredentials

load_dotenv()

logger = logging.getLogger(__name__)

TOKEN_FILENAME = "tokens.enc"


class TokenStoreError(Exception):
    pass


class TokenDecryptionError(TokenStoreError):
    pass


def _get_fernet() -> Fernet:
    """
    Load CAREEROS_MASTER_KEY from environment.
    Raises TokenStoreError with clear instructions if missing.
    """
    key = os.environ.get("CAREEROS_MASTER_KEY")
    if not key:
        raise TokenStoreError(
            "CAREEROS_MASTER_KEY not set in environment.\n"
            "Generate one:\n"
            "  python -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\"\n"
            "Add to .env:\n"
            "  CAREEROS_MASTER_KEY=<paste key here>"
        )
    return Fernet(key.encode())


def save_tokens(creds: OAuthCredentials, storage_dir: str) -> None:
    """
    Encrypt and write OAuthCredentials to tokens.enc.
    Sets file permissions to 600 on Unix/macOS.
    Windows uses NTFS ACLs instead of POSIX permission bits.

    Args:
        creds: OAuthCredentials to persist.
        storage_dir: Directory to write tokens.enc into.
    """
    fernet = _get_fernet()

    storage_path = Path(storage_dir)
    storage_path.mkdir(parents=True, exist_ok=True)

    token_path = storage_path / TOKEN_FILENAME

    payload = creds.model_dump_json().encode()
    encrypted = fernet.encrypt(payload)

    token_path.write_bytes(encrypted)

    # Apply POSIX permissions only on Unix-like systems.
    # Windows NTFS ignores chmod permission bits.
    if sys.platform != "win32":
        token_path.chmod(stat.S_IRUSR | stat.S_IWUSR)

    logger.info(f"Tokens saved to {token_path}")


def load_tokens(storage_dir: str) -> Optional[OAuthCredentials]:
    """
    Read and decrypt tokens.enc.

    Returns:
        OAuthCredentials if file exists and decrypts cleanly.
        None if file does not exist (first-run case).

    Raises:
        TokenDecryptionError: If file is corrupt or key is wrong.
    """
    token_path = Path(storage_dir) / TOKEN_FILENAME

    if not token_path.exists():
        logger.info("No token file found — first run, login required.")
        return None

    fernet = _get_fernet()

    try:
        encrypted = token_path.read_bytes()
        decrypted = fernet.decrypt(encrypted)
        creds = OAuthCredentials.model_validate_json(decrypted)
        logger.info("Tokens loaded and decrypted successfully.")
        return creds
    except InvalidToken as exc:
        raise TokenDecryptionError(
            "Token decryption failed. Possible causes:\n"
            "  • CAREEROS_MASTER_KEY changed since last login\n"
            "  • tokens.enc file is corrupt\n"
            "Run: careeros communication login"
        ) from exc
    except Exception as exc:
        raise TokenDecryptionError(f"Unexpected token load error: {exc}") from exc


def delete_tokens(storage_dir: str) -> None:
    """Remove stored tokens. Used for logout."""
    token_path = Path(storage_dir) / TOKEN_FILENAME
    if token_path.exists():
        token_path.unlink()
        logger.info("Tokens deleted (logout complete).")
    else:
        logger.info("No tokens to delete.")