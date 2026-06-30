"""Tests for approval_prompt.py — approval logic, preview output, default NO."""

import pytest
from unittest.mock import patch
from io import StringIO

from backend.communication.cli.approval_prompt import prompt_for_approval, _print_preview
from backend.communication.models.communication import EmailMessage, EmailMetadata


def _make_msg():
    return EmailMessage(
        to="hr@company.com",
        subject="Internship Application",
        plain_text="Dear HR,\n\nI would like to apply.\n\nBest, Vishal",
        from_email="vishal@gmail.com",
    )


def test_y_returns_true(capsys):
    """Typing 'y' approves the send."""
    with patch("builtins.input", return_value="y"):
        result = prompt_for_approval(_make_msg())
    assert result is True


def test_yes_returns_true(capsys):
    """Typing 'yes' also approves."""
    with patch("builtins.input", return_value="yes"):
        result = prompt_for_approval(_make_msg())
    assert result is True


def test_Y_returns_true(capsys):
    """'Y' (uppercase) approves."""
    with patch("builtins.input", return_value="Y"):
        result = prompt_for_approval(_make_msg())
    assert result is True


def test_empty_returns_false(capsys):
    """Empty input (just Enter) returns False — default is NO."""
    with patch("builtins.input", return_value=""):
        result = prompt_for_approval(_make_msg())
    assert result is False


def test_n_returns_false(capsys):
    """'n' returns False."""
    with patch("builtins.input", return_value="n"):
        result = prompt_for_approval(_make_msg())
    assert result is False


def test_random_string_returns_false(capsys):
    """Any non-y string returns False."""
    with patch("builtins.input", return_value="maybe"):
        result = prompt_for_approval(_make_msg())
    assert result is False


def test_keyboard_interrupt_returns_false(capsys):
    """Ctrl+C (KeyboardInterrupt) returns False safely."""
    with patch("builtins.input", side_effect=KeyboardInterrupt):
        result = prompt_for_approval(_make_msg())
    assert result is False


def test_preview_shows_recipient(capsys):
    """Preview output contains the recipient email."""
    _print_preview(_make_msg())
    captured = capsys.readouterr()
    assert "hr@company.com" in captured.out


def test_preview_shows_subject(capsys):
    """Preview output contains the subject."""
    _print_preview(_make_msg())
    captured = capsys.readouterr()
    assert "Internship Application" in captured.out


def test_preview_shows_body(capsys):
    """Preview output contains the email body."""
    _print_preview(_make_msg())
    captured = capsys.readouterr()
    assert "I would like to apply" in captured.out


def test_preview_shows_metadata_when_present(capsys):
    """Metadata fields are shown in preview if provided."""
    msg = _make_msg()
    msg.metadata = EmailMetadata(company="TechCorp", job_id="JOB_001")
    _print_preview(msg)
    captured = capsys.readouterr()
    assert "TechCorp" in captured.out
    assert "JOB_001" in captured.out
