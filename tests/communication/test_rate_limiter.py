"""
Tests for rate_limiter.py

Covers:
- Daily limit (blocks at 10)
- Hourly limit (blocks at 2)
- Daily counter resets on new day
- Hourly counter resets on new hour
- Duplicate send prevention (same recipient + subject within 60s)
- Record send appends to date-based log file
"""

import json
import pytest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from backend.communication.gmail.rate_limiter import (
    DAILY_LIMIT,
    HOURLY_LIMIT,
    check_and_increment,
    check_duplicate,
    record_send,
    get_status,
    RateLimitExceeded,
    DuplicateSendError,
)
from backend.communication.models.communication import RateLimitState, SendRecord


def _write_state(storage_dir, **kwargs):
    """Helper: write a rate_state.json with given fields."""
    now = datetime.now(timezone.utc)
    defaults = {
        "date": now.strftime("%Y-%m-%d"),
        "hour": now.hour,
        "daily_count": 0,
        "hourly_count": 0,
    }
    defaults.update(kwargs)
    state_path = Path(storage_dir) / "rate_state.json"
    state_path.write_text(json.dumps(defaults))


def _make_record(to, subject, seconds_ago=0):
    sent_at = datetime.now(timezone.utc) - timedelta(seconds=seconds_ago)
    return SendRecord(
        message_id="msg_test",
        to=to,
        subject=subject,
        sent_at=sent_at,
        approved_by="human",
    )


# ---------------------------------------------------------------------------
# Daily limit
# ---------------------------------------------------------------------------

def test_daily_limit_blocks_at_10(tmp_path):
    """At daily_count=10, check_and_increment raises RateLimitExceeded."""
    _write_state(str(tmp_path), daily_count=DAILY_LIMIT, hourly_count=0)
    with pytest.raises(RateLimitExceeded, match="Daily send limit reached"):
        check_and_increment(str(tmp_path))


def test_daily_counter_increments(tmp_path):
    """Successful check increments daily_count by 1."""
    _write_state(str(tmp_path), daily_count=0, hourly_count=0)
    check_and_increment(str(tmp_path))
    state = json.loads((tmp_path / "rate_state.json").read_text())
    assert state["daily_count"] == 1


# ---------------------------------------------------------------------------
# Hourly limit
# ---------------------------------------------------------------------------

def test_hourly_limit_blocks_at_2(tmp_path):
    """At hourly_count=2, check_and_increment raises RateLimitExceeded."""
    _write_state(str(tmp_path), daily_count=0, hourly_count=HOURLY_LIMIT)
    with pytest.raises(RateLimitExceeded, match="Hourly send limit reached"):
        check_and_increment(str(tmp_path))


def test_hourly_counter_increments(tmp_path):
    """Successful check increments hourly_count by 1."""
    _write_state(str(tmp_path), daily_count=0, hourly_count=0)
    check_and_increment(str(tmp_path))
    state = json.loads((tmp_path / "rate_state.json").read_text())
    assert state["hourly_count"] == 1


# ---------------------------------------------------------------------------
# Reset behaviour
# ---------------------------------------------------------------------------

def test_new_day_resets_daily_count(tmp_path):
    """State from yesterday resets daily_count to 0 on load."""
    yesterday = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%d")
    _write_state(str(tmp_path), date=yesterday, daily_count=9, hourly_count=1)

    # Should not raise despite yesterday's count=9
    check_and_increment(str(tmp_path))
    state = json.loads((tmp_path / "rate_state.json").read_text())
    assert state["daily_count"] == 1  # reset to 0, then incremented


def test_new_hour_resets_hourly_count(tmp_path):
    """State from last hour resets hourly_count to 0."""
    now = datetime.now(timezone.utc)
    last_hour = (now.hour - 1) % 24
    _write_state(str(tmp_path), hour=last_hour, daily_count=3, hourly_count=2)

    # Should not raise despite last hour's hourly_count=2
    check_and_increment(str(tmp_path))
    state = json.loads((tmp_path / "rate_state.json").read_text())
    assert state["hourly_count"] == 1


# ---------------------------------------------------------------------------
# Duplicate send prevention
# ---------------------------------------------------------------------------

def test_duplicate_blocked_within_60s(tmp_path):
    """Same recipient + subject within 60s raises DuplicateSendError."""
    record = _make_record("hr@company.com", "Internship Application", seconds_ago=30)
    record_send(str(tmp_path), record)

    with pytest.raises(DuplicateSendError, match="Duplicate send detected"):
        check_duplicate(str(tmp_path), "hr@company.com", "Internship Application")


def test_duplicate_allowed_after_60s(tmp_path):
    """Same recipient + subject after 60s passes through."""
    record = _make_record("hr@company.com", "Internship Application", seconds_ago=61)
    record_send(str(tmp_path), record)

    # Should not raise
    check_duplicate(str(tmp_path), "hr@company.com", "Internship Application")


def test_different_recipient_not_duplicate(tmp_path):
    """Different recipient with same subject is NOT a duplicate."""
    record = _make_record("hr@company.com", "Internship Application", seconds_ago=5)
    record_send(str(tmp_path), record)

    # Should not raise
    check_duplicate(str(tmp_path), "jobs@other.com", "Internship Application")


def test_duplicate_check_case_insensitive(tmp_path):
    """Email comparison is case-insensitive."""
    record = _make_record("HR@Company.COM", "Internship", seconds_ago=10)
    record_send(str(tmp_path), record)

    with pytest.raises(DuplicateSendError):
        check_duplicate(str(tmp_path), "hr@company.com", "Internship")


# ---------------------------------------------------------------------------
# Date-based log path (CTO C5)
# ---------------------------------------------------------------------------

def test_record_send_creates_date_based_log(tmp_path):
    """record_send writes to storage/logs/YYYY/MM/DD.json."""
    now = datetime.now(timezone.utc)
    record = _make_record("a@b.com", "Subject")
    record_send(str(tmp_path), record)

    expected_path = (
        tmp_path / "logs" / str(now.year)
        / f"{now.month:02d}" / f"{now.day:02d}.json"
    )
    assert expected_path.exists()


def test_record_send_appends_multiple(tmp_path):
    """Multiple records accumulate in the same day's log."""
    for i in range(3):
        record = _make_record(f"user{i}@test.com", f"Subject {i}", seconds_ago=120 * i)
        record_send(str(tmp_path), record)

    now = datetime.now(timezone.utc)
    log_path = (
        tmp_path / "logs" / str(now.year)
        / f"{now.month:02d}" / f"{now.day:02d}.json"
    )
    data = json.loads(log_path.read_text())
    assert len(data["records"]) == 3


# ---------------------------------------------------------------------------
# Status
# ---------------------------------------------------------------------------

def test_get_status_returns_correct_fields(tmp_path):
    """get_status returns all expected keys with correct values."""
    _write_state(str(tmp_path), daily_count=3, hourly_count=1)
    status = get_status(str(tmp_path))

    assert status["daily_sent"] == 3
    assert status["daily_remaining"] == DAILY_LIMIT - 3
    assert status["hourly_sent"] == 1
    assert status["hourly_remaining"] == HOURLY_LIMIT - 1
